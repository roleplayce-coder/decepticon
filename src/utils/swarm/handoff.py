"""
Swarm handoff tools.
Fixed: Added explicit task_description: str parameter to handoff tool function.
Without this, Groq rejects any argument passed to the tool since the schema
declared no parameters. Gemini was lenient about this; Groq is not.
"""

import re

from langchain_core.messages import ToolMessage
from langchain_core.tools import BaseTool, InjectedToolCallId, tool
from langgraph.graph.state import CompiledStateGraph
from langgraph.prebuilt import InjectedState, ToolNode
from langgraph.types import Command
from typing_extensions import Annotated

WHITESPACE_RE = re.compile(r"\s+")
METADATA_KEY_HANDOFF_DESTINATION = "__handoff_destination"


def _normalize_agent_name(agent_name: str) -> str:
    """Normalize agent name for use in tool name."""
    return WHITESPACE_RE.sub("_", agent_name.strip()).lower()


def create_handoff_tool(
    *, agent_name: str, name: str | None = None, description: str | None = None
) -> BaseTool:
    """Create a tool that transfers control to the requested agent.

    Args:
        agent_name: Name of the agent node in the multi-agent graph.
        name: Optional tool name override.
        description: Optional tool description override.
    """
    if name is None:
        name = f"transfer_to_{_normalize_agent_name(agent_name)}"

    if description is None:
        description = f"Transfer control to agent '{agent_name}'"

    @tool(name, description=description)
    def handoff_to_agent(
        task_description: str,
        state: Annotated[dict, InjectedState],
        tool_call_id: Annotated[str, InjectedToolCallId],
    ):
        """Transfer to another agent with a task description.

        Args:
            task_description: Plain string describing the task for the target agent.
                              Include all relevant context: targets, findings, objectives.
        """
        tool_message = ToolMessage(
            content=f"Successfully transferred to {agent_name}",
            name=name,
            tool_call_id=tool_call_id,
        )
        return Command(
            goto=agent_name,
            graph=Command.PARENT,
            update={
                "messages": state["messages"] + [tool_message],
                "active_agent": agent_name,
            },
        )

    handoff_to_agent.metadata = {METADATA_KEY_HANDOFF_DESTINATION: agent_name}
    return handoff_to_agent


def get_handoff_destinations(
    agent: CompiledStateGraph, tool_node_name: str = "tools"
) -> list[str]:
    """Get list of handoff destinations from an agent's tools."""
    nodes = agent.get_graph().nodes
    if tool_node_name not in nodes:
        return []

    tool_node = nodes[tool_node_name].data
    if not isinstance(tool_node, ToolNode):
        return []

    return [
        t.metadata[METADATA_KEY_HANDOFF_DESTINATION]
        for t in tool_node.tools_by_name.values()
        if t.metadata and METADATA_KEY_HANDOFF_DESTINATION in t.metadata
    ]