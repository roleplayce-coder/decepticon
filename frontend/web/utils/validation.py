"""
Validation Logic — Gemini + Groq
"""

import streamlit as st
import os
from typing import Dict, Any, Optional
from dotenv import load_dotenv
from frontend.web.utils.constants import (
    SESSION_KEY_CURRENT_MODEL,
    SESSION_KEY_EXECUTOR_READY,
)

load_dotenv()

# ── Provider API key checks ───────────────────────────────────────────────────

def check_gemini_ready() -> bool:
    """Check if Gemini API key is configured."""
    api_key = os.getenv("GOOGLE_API_KEY", "").strip()
    return bool(api_key) and api_key.startswith("AIza")


def check_groq_ready() -> bool:
    """Check if any Groq API key is configured.
    
    Accepts the generic GROQ_API_KEY OR any of the per-agent
    numbered keys (GROQ_API_KEY_1 through _4).
    """
    api_key = (
        os.getenv("GROQ_API_KEY")
        or os.getenv("GROQ_API_KEY_1")
        or os.getenv("GROQ_API_KEY_2")
        or os.getenv("GROQ_API_KEY_3")
        or os.getenv("GROQ_API_KEY_4")
        or ""
    ).strip()
    return bool(api_key) and api_key.startswith("gsk_")


def check_provider_ready(provider: str) -> bool:
    """Check if the given provider's API key is configured."""
    if provider == "gemini":
        return check_gemini_ready()
    if provider == "groq":
        return check_groq_ready()
    return False


def get_available_providers() -> list[str]:
    """Return list of providers whose API keys are configured."""
    available = []
    if check_gemini_ready():
        available.append("gemini")
    if check_groq_ready():
        available.append("groq")
    return available


# ── Session / model validation ────────────────────────────────────────────────

def check_model_required() -> bool:
    return bool(st.session_state.get(SESSION_KEY_CURRENT_MODEL))


def validate_session_state() -> Dict[str, Any]:
    result = {"valid": True, "errors": [], "warnings": []}
    for key in [SESSION_KEY_EXECUTOR_READY, SESSION_KEY_CURRENT_MODEL]:
        if key not in st.session_state:
            result["errors"].append(f"Missing session state: {key}")
            result["valid"] = False
    if not st.session_state.get(SESSION_KEY_EXECUTOR_READY, False):
        result["warnings"].append("Executor not ready")
    return result


def validate_user_input(user_input: str) -> Dict[str, Any]:
    result = {"valid": True, "errors": [], "cleaned_input": ""}
    if not user_input:
        result["errors"].append("Empty input")
        result["valid"] = False
        return result
    cleaned = user_input.strip()
    if not cleaned:
        result["errors"].append("Input contains only whitespace")
        result["valid"] = False
        return result
    if len(cleaned) > 5000:
        result["errors"].append("Input too long (max 5000 characters)")
        result["valid"] = False
        return result
    result["cleaned_input"] = cleaned
    return result


def validate_model_info(model_info: Dict[str, Any]) -> Dict[str, Any]:
    """Validate model info for Gemini or Groq."""
    result = {"valid": True, "errors": []}

    if not isinstance(model_info, dict):
        result["errors"].append("Model info must be a dictionary")
        result["valid"] = False
        return result

    for field in ["model_name", "provider", "display_name"]:
        if field not in model_info or not model_info[field]:
            result["errors"].append(f"Missing or empty required field: {field}")
            result["valid"] = False

    provider = model_info.get("provider", "").lower()
    if provider not in ("gemini", "groq"):
        result["errors"].append(
            f"Unsupported provider: '{provider}'. Must be 'gemini' or 'groq'."
        )
        result["valid"] = False
    elif not check_provider_ready(provider):
        result["errors"].append(
            f"API key for '{provider}' is not configured or invalid."
        )
        result["valid"] = False

    return result


def validate_workflow_execution_state() -> Dict[str, Any]:
    result = {"can_execute": True, "errors": []}

    if not st.session_state.get(SESSION_KEY_EXECUTOR_READY, False):
        result["errors"].append("Executor not ready")
        result["can_execute"] = False

    if st.session_state.get("workflow_running", False):
        result["errors"].append("Another workflow is already running")
        result["can_execute"] = False

    if not st.session_state.get(SESSION_KEY_CURRENT_MODEL):
        result["errors"].append("No model selected")
        result["can_execute"] = False

    # Check the active provider's key
    current_model = st.session_state.get(SESSION_KEY_CURRENT_MODEL, {})
    provider = current_model.get("provider", "gemini")
    if not check_provider_ready(provider):
        result["errors"].append(f"{provider.title()} API key not configured")
        result["can_execute"] = False

    return result


# ── Unchanged helpers ─────────────────────────────────────────────────────────

def validate_message_format(message: Dict[str, Any]) -> Dict[str, Any]:
    result = {"valid": True, "errors": []}
    if not isinstance(message, dict):
        result["errors"].append("Message must be a dictionary")
        result["valid"] = False
        return result
    for field in ["type", "content", "id"]:
        if field not in message:
            result["errors"].append(f"Missing required field: {field}")
            result["valid"] = False
    if message.get("type") not in ("user", "ai", "tool"):
        result["errors"].append(f"Invalid message type: {message.get('type')}")
        result["valid"] = False
    return result


def validate_terminal_entry(entry: Dict[str, Any]) -> Dict[str, Any]:
    result = {"valid": True, "errors": []}
    if not isinstance(entry, dict):
        result["errors"].append("Terminal entry must be a dictionary")
        result["valid"] = False
        return result
    for field in ["type", "content", "timestamp"]:
        if field not in entry:
            result["errors"].append(f"Missing required field: {field}")
            result["valid"] = False
    if entry.get("type") not in ("command", "output"):
        result["errors"].append(f"Invalid terminal entry type: {entry.get('type')}")
        result["valid"] = False
    return result


def validate_file_path(file_path: str, required_extension: Optional[str] = None) -> Dict[str, Any]:
    result = {"valid": True, "errors": []}
    if not file_path:
        result["errors"].append("Empty file path")
        result["valid"] = False
        return result
    if required_extension and not file_path.endswith(required_extension):
        result["errors"].append(f"File must have {required_extension} extension")
        result["valid"] = False
    if ".." in file_path:
        result["errors"].append("Path traversal detected")
        result["valid"] = False
    return result


def is_safe_html_content(content: str) -> bool:
    dangerous = ["<script", "<iframe", "<object", "<embed", "<link", "<meta"]
    lower = content.lower()
    return not any(tag in lower for tag in dangerous)