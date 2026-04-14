"""
Message utilities
Fixed: extract_message_content() was calling markup.escape() (a Rich/CLI function)
which corrupted nmap output, HTML content, and tool results in the Streamlit frontend.
Default is now escape_markup=False. Only set True if rendering in a Rich CLI context.
"""

from langchain_core.messages import HumanMessage, AIMessage, ToolMessage
import json
from typing import Dict, Any, List, Optional


def parse_tool_name(tool_name: str) -> str:
    """Convert a raw tool name to a human-readable display name."""
    if tool_name.startswith("transfer_to_"):
        target = tool_name.replace("transfer_to_", "").replace("_", " ").title()
        return f"Transfer to {target}"
    return tool_name.replace("_", " ").title()


def parse_tool_call(tool_call_data: dict) -> str:
    """Format a tool call as a concise command string for display."""
    try:
        tool_name = tool_call_data.get("name", "Unknown Tool")
        tool_args = tool_call_data.get("args", {})

        if tool_name.startswith("transfer_to_"):
            target = tool_name.replace("transfer_to_", "").replace("_", " ").title()
            return f"Transfer to {target}..."

        if not tool_args:
            return f"{tool_name}..."

        command_parts = [tool_name]
        param_order = ["options", "target"]

        for param in param_order:
            if param in tool_args and tool_args[param]:
                value = tool_args[param]
                command_parts.append(
                    " ".join(str(v) for v in value if v)
                    if isinstance(value, list)
                    else str(value).strip()
                )

        for key, value in tool_args.items():
            if key not in param_order and value:
                command_parts.append(
                    " ".join(str(v) for v in value if v)
                    if isinstance(value, list)
                    else str(value).strip()
                )

        return " ".join(command_parts) if len(command_parts) > 1 else f"{tool_name}..."

    except Exception as e:
        return f"Tool call... (parsing error: {str(e)})"


def get_tool_call_status_message(tool_call_data: dict) -> str:
    """Generate a status message for a tool call (used in spinners)."""
    try:
        tool_name = tool_call_data.get("name", "Unknown Tool")
        if tool_name.startswith("transfer_to_"):
            target = tool_name.replace("transfer_to_", "").replace("_", " ").title()
            return f"Transferring to {target}..."
        return f"Executing {parse_tool_name(tool_name)}..."
    except Exception:
        return "Processing..."


def get_agent_name(namespace) -> str:
    """Extract agent name from a LangGraph namespace tuple."""
    if not namespace:
        return "Unknown"
    namespace_str = namespace[0] if len(namespace) > 0 else ""
    return namespace_str.split(":")[0] if ":" in namespace_str else "Unknown"


def get_message_type(message) -> str | None:
    """Return the message type string for a LangChain message object."""
    if isinstance(message, HumanMessage):
        return "user"
    if isinstance(message, AIMessage):
        return "ai"
    if isinstance(message, ToolMessage):
        return "tool"
    return None


def extract_message_content(message, escape_markup: bool = False) -> str:
    """
    Extract text content from a LangChain message object.

    Args:
        message: Any LangChain message (HumanMessage, AIMessage, ToolMessage, etc.)
        escape_markup: Set True ONLY when rendering in a Rich CLI terminal.
                       Must be False for Streamlit/web frontends — Rich escaping
                       corrupts nmap output, HTML, and angle-bracket content.

    Returns:
        Extracted text content as a plain string.
    """
    try:
        content = getattr(message, "content", None)
        if content is None:
            return str(message)

        if isinstance(content, str):
            result = content.strip()

        elif isinstance(content, list):
            parts = []
            for item in content:
                if isinstance(item, dict):
                    if item.get("type") == "text" and "text" in item:
                        parts.append(item["text"])
                    elif "text" in item:
                        parts.append(item["text"])
                elif isinstance(item, str):
                    parts.append(item)
            result = "\n".join(parts) if parts else str(content)

        else:
            result = str(content)

        # Only apply Rich markup escaping for CLI rendering
        if escape_markup:
            from rich import markup
            result = markup.escape(result)

        return result

    except Exception as e:
        return f"Content extraction error: {str(e)}"


def extract_tool_calls(
    message, event_data: Optional[Dict[str, Any]] = None
) -> List[Dict[str, Any]]:
    """Extract and normalize tool call data from an AIMessage."""
    if not (message and hasattr(message, "tool_calls") and message.tool_calls):
        return []

    return [
        {
            "id": tc.get("id", ""),
            "name": tc.get("name", "Unknown Tool"),
            "args": tc.get("args", {}),
        }
        for tc in message.tool_calls
    ]
