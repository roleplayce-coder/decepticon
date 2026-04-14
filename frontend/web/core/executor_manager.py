"""
Executor Manager — Gemini + Groq
Fixed: persistent event loop prevents "attached to a different loop" errors.
"""

import streamlit as st
import asyncio
import warnings
import logging
from typing import Optional, Dict, Any
import os
import sys

# Suppress anyio/httpcore cleanup errors that fire when MCP HTTP sessions
# are garbage-collected after the event loop has moved on.
# These are cosmetic — they don't affect tool execution or results.
warnings.filterwarnings("ignore", category=RuntimeWarning, module="anyio")
logging.getLogger("httpcore").setLevel(logging.ERROR)
logging.getLogger("httpx").setLevel(logging.ERROR)

sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(__file__)))))

from src.utils.logging.logger import get_logger

# Use relative import for Executor to avoid circular import when the module
# is loaded as both 'web.core.executor_manager' and
# 'frontend.web.core.executor_manager' depending on sys.path.
try:
    from .executor import Executor
except ImportError:
    from frontend.web.core.executor import Executor

SUPPORTED_PROVIDERS = ("gemini", "groq")

PROVIDER_DEFAULTS = {
    "gemini": {
        "model_name": "gemini-2.5-flash",
        "display_name": "Gemini 2.5 Flash",
    },
    "groq": {
        "model_name": "llama-3.3-70b-versatile",
        "display_name": "Llama 3.3 70B (Groq)",
    },
}


def _get_or_create_event_loop() -> asyncio.AbstractEventLoop:
    """Return the session-persistent event loop."""
    loop = st.session_state.get("_event_loop")
    if loop is None or loop.is_closed():
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        st.session_state["_event_loop"] = loop
    else:
        try:
            if asyncio.get_event_loop() is not loop:
                asyncio.set_event_loop(loop)
        except RuntimeError:
            asyncio.set_event_loop(loop)
    return loop


def run_async(coro):
    """Run a coroutine on the session-persistent event loop."""
    return _get_or_create_event_loop().run_until_complete(coro)


class ExecutorManager:
    """Executor Manager — supports Gemini and Groq."""

    def __init__(self):
        self._ensure_executor()

    def _ensure_executor(self):
        session_loop = st.session_state.get("_event_loop")
        stored = st.session_state.get("direct_executor")

        stale = (
            stored is not None
            and session_loop is not None
            and getattr(stored, "_loop", None) is not None
            and stored._loop is not session_loop
        )

        if stored is None or stale:
            st.session_state.direct_executor = Executor()
            if st.session_state.get("executor_ready") and stale:
                st.session_state.executor_ready = False

    @property
    def executor(self) -> Optional[Executor]:
        return st.session_state.get("direct_executor")

    def is_ready(self) -> bool:
        self._ensure_executor()
        return self.executor.is_ready() if self.executor else False

    async def initialize_with_model(self, model_info: Dict[str, Any]) -> bool:
        """Initialize executor with Gemini or Groq model."""
        try:
            provider = model_info.get("provider", "").lower()

            if provider not in SUPPORTED_PROVIDERS:
                _set_error_state(
                    f"Unsupported provider: '{provider}'. Use 'gemini' or 'groq'."
                )
                return False

            # Fill defaults if model_name missing
            if not model_info.get("model_name"):
                model_info = {
                    **model_info,
                    **PROVIDER_DEFAULTS[provider],
                    "provider": provider,
                }

            if st.session_state.get("logger") is None:
                st.session_state.logger = get_logger()

            session_id = st.session_state.logger.start_session(
                model_info.get("display_name", provider.title())
            )
            st.session_state.logging_session_id = session_id

            self._ensure_executor()
            await self.executor.initialize_swarm(model_info)

            st.session_state.current_model = model_info
            st.session_state.executor_ready = True
            st.session_state.initialization_in_progress = False
            st.session_state.initialization_error = None

            return True

        except Exception as e:
            _set_error_state(f"Failed to initialize AI agents: {str(e)}")
            return False

    def reset(self):
        st.session_state.direct_executor = Executor()
        st.session_state.executor_ready = False

    def get_executor(self) -> Optional[Executor]:
        self._ensure_executor()
        return self.executor

    async def execute_workflow(self, user_input: str, config: Dict[str, Any]):
        if not self.is_ready():
            raise RuntimeError("Executor not ready")
        logger = st.session_state.get("logger")
        if logger:
            logger.log_user_input(user_input)
        async for event in self.executor.execute_workflow(user_input, config=config):
            yield event


def _set_error_state(message: str):
    st.session_state.executor_ready = False
    st.session_state.initialization_in_progress = False
    st.session_state.initialization_error = message


_executor_manager: Optional[ExecutorManager] = None


def get_executor_manager() -> ExecutorManager:
    global _executor_manager
    if _executor_manager is None:
        _executor_manager = ExecutorManager()
    return _executor_manager