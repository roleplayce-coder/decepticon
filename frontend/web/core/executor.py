"""
Direct Executor — Gemini + Groq
Removed Gemini-only provider validation. Supports any provider
configured in config_manager (gemini, groq).
"""

import uuid
from datetime import datetime
from typing import Optional, Dict, Any, AsyncGenerator, Tuple

from langchain_core.messages import HumanMessage, AIMessage, ToolMessage
from langchain_core.runnables import RunnableConfig

from src.graphs.swarm import create_dynamic_swarm
from src.utils.llm.config_manager import (
    update_llm_config,
    get_current_llm_config,
    get_current_llm,
)
from src.utils.message import (
    extract_message_content,
    get_message_type,
    get_agent_name,
    parse_tool_name,
)

SUPPORTED_PROVIDERS = ("gemini", "groq")


class Executor:
    """Direct Executor — supports Gemini and Groq."""

    def __init__(self):
        self._initialized = False
        self._swarm = None
        self._config: Optional[RunnableConfig] = None
        self._thread_id: Optional[str] = None
        self._current_model: Optional[Dict[str, Any]] = None
        self._current_llm = None
        self._processed_message_ids: set = set()

    # ── Properties ────────────────────────────────────────────────────────────

    @property
    def swarm(self):
        return self._swarm

    @property
    def thread_id(self):
        return self._thread_id

    @property
    def current_model(self):
        return self._current_model

    # ── Initialization ────────────────────────────────────────────────────────

    async def initialize_swarm(
        self,
        model_info: Optional[Dict[str, Any]] = None,
        thread_config: Optional[Dict[str, Any]] = None,
    ) -> str:
        """Initialize the agent swarm with any supported provider.

        Args:
            model_info: Dict with keys: model_name, provider, display_name
            thread_config: Optional LangGraph thread config

        Returns:
            str: Thread ID
        """
        try:
            self._initialized = False
            self._swarm = None

            # Validate provider if model_info supplied
            if model_info:
                provider = model_info.get("provider", "").lower()
                if provider not in SUPPORTED_PROVIDERS:
                    raise ValueError(
                        f"Unsupported provider: '{provider}'. "
                        f"Must be one of: {SUPPORTED_PROVIDERS}"
                    )

            # Thread config
            if thread_config and isinstance(thread_config, dict) and "configurable" in thread_config:
                self._config = RunnableConfig(configurable=thread_config["configurable"])
                self._thread_id = thread_config["configurable"]["thread_id"]
            else:
                self._thread_id = str(uuid.uuid4())
                self._config = RunnableConfig(configurable={"thread_id": self._thread_id})

            # Apply model config
            if model_info:
                self._current_model = model_info
                update_llm_config(
                    model_name=model_info["model_name"],
                    provider=model_info["provider"],
                    display_name=model_info["display_name"],
                    temperature=0.0,
                )
            else:
                # Default to Gemini if nothing provided
                default = {
                    "model_name": "gemini-2.5-flash",
                    "display_name": "Gemini 2.5 Flash",
                    "provider": "gemini",
                }
                self._current_model = default
                update_llm_config(**default, temperature=0.0)

            self._current_llm = get_current_llm()
            self._swarm = await create_dynamic_swarm()
            self._initialized = True

            return self._thread_id

        except Exception as e:
            self._initialized = False
            self._swarm = None
            raise Exception(f"Swarm initialization failed: {str(e)}")

    # ── Workflow execution ────────────────────────────────────────────────────

    async def execute_workflow(
        self,
        user_input: str,
        config: Optional[RunnableConfig] = None,
    ) -> AsyncGenerator[Dict[str, Any], None]:
        """Stream workflow events to the frontend."""
        if not self.is_ready():
            raise Exception("Executor not ready — swarm not initialized")

        execution_config = config if config is not None else self._config
        self._processed_message_ids = set()
        inputs = {"messages": [HumanMessage(content=user_input)]}

        try:
            step_count = 0

            async for stream_item in self._swarm.astream(
                inputs,
                stream_mode="updates",
                config=execution_config,
                subgraphs=True,
            ):
                if not isinstance(stream_item, tuple) or len(stream_item) != 2:
                    continue

                namespace, output = stream_item
                step_count += 1

                if not isinstance(output, dict):
                    continue

                for node, value in output.items():
                    agent_name = get_agent_name(namespace)

                    if not (isinstance(value, dict) and value.get("messages")):
                        continue

                    messages = value["messages"]
                    if not isinstance(messages, list) or not messages:
                        continue

                    latest_message = messages[-1]
                    should_display, message_type = self._should_display_message(
                        latest_message, agent_name, step_count
                    )

                    if not should_display:
                        continue

                    event_data = {
                        "type": "message",
                        "message_type": message_type,
                        "agent_name": agent_name,
                        "namespace": namespace,
                        "content": extract_message_content(latest_message),
                        "raw_message": latest_message,
                        "step_count": step_count,
                        "timestamp": datetime.now().isoformat(),
                    }

                    if message_type == "tool":
                        tool_name = getattr(latest_message, "name", "Unknown Tool")
                        event_data["tool_name"] = tool_name
                        event_data["tool_display_name"] = parse_tool_name(tool_name)

                    yield event_data

            yield {
                "type": "workflow_complete",
                "step_count": step_count,
                "timestamp": datetime.now().isoformat(),
            }

        except Exception as e:
            yield {
                "type": "error",
                "error": str(e),
                "timestamp": datetime.now().isoformat(),
            }

    # ── Message deduplication ─────────────────────────────────────────────────

    def _should_display_message(
        self, message, agent_name: str, step_count: int
    ) -> Tuple[bool, Optional[str]]:
        message_id = getattr(message, "id", None)
        if not message_id:
            content = extract_message_content(message)
            message_id = f"{agent_name}_{hash(str(content))}"

        if message_id in self._processed_message_ids:
            return False, None

        self._processed_message_ids.add(message_id)

        if isinstance(message, HumanMessage):
            return True, "user"
        if isinstance(message, AIMessage):
            return True, "ai"
        if isinstance(message, ToolMessage):
            return True, "tool"

        return False, None

    # ── Model info ────────────────────────────────────────────────────────────

    def get_current_model_info(self) -> Dict[str, str]:
        if self._current_model:
            return self._current_model
        try:
            cfg = get_current_llm_config()
            return {
                "display_name": cfg.display_name,
                "provider": cfg.provider,
                "model_name": cfg.model_name,
            }
        except Exception:
            return {
                "display_name": "Unknown",
                "provider": "unknown",
                "model_name": "unknown",
            }

    async def change_model(self, model_info: Dict[str, Any]) -> bool:
        """Switch to a different model and rebuild the swarm."""
        provider = model_info.get("provider", "").lower()
        if provider not in SUPPORTED_PROVIDERS:
            raise ValueError(
                f"Unsupported provider: '{provider}'. Must be one of: {SUPPORTED_PROVIDERS}"
            )

        self._current_model = model_info
        update_llm_config(
            model_name=model_info["model_name"],
            provider=provider,
            display_name=model_info["display_name"],
            temperature=0.0,
        )
        self._current_llm = get_current_llm()
        self._swarm = await create_dynamic_swarm()
        return True

    # ── State ─────────────────────────────────────────────────────────────────

    def is_ready(self) -> bool:
        return (
            self._initialized
            and self._swarm is not None
            and hasattr(self._swarm, "astream")
        )

    def reset_session(self) -> None:
        self._thread_id = None
        self._config = None
        self._processed_message_ids = set()
        self._initialized = False

    def get_state_dict(self) -> Dict[str, Any]:
        return {
            "initialized": self._initialized,
            "thread_id": self._thread_id,
            "current_model": self._current_model,
            "has_swarm": self._swarm is not None,
        }