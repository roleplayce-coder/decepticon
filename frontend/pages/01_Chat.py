"""
Main Chat Page — Gemini + Groq
All async calls routed through run_async() from executor_manager.
"""

import streamlit as st
import os
import sys
import traceback

import nest_asyncio
nest_asyncio.apply()

sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(__file__))))

from frontend.web.components.chat_messages import ChatMessagesComponent
from frontend.web.components.sidebar import SidebarComponent
from frontend.web.core.app_state import get_app_state_manager
from frontend.web.core.executor_manager import get_executor_manager, run_async
from frontend.web.core.workflow_handler import get_workflow_handler
from frontend.web.core.terminal_processor import get_terminal_processor
from frontend.web.core.message_interceptor import classify_and_respond
from frontend.web.utils.validation import check_provider_ready
from frontend.web.utils.constants import ICON, ICON_TEXT

app_state = get_app_state_manager()
executor_manager = get_executor_manager()
workflow_handler = get_workflow_handler()
terminal_processor = get_terminal_processor()

chat_messages = ChatMessagesComponent()
sidebar = SidebarComponent()


def get_history_page_path() -> str:
    current_dir = os.path.dirname(os.path.abspath(__file__))
    candidates = [
        os.path.join(current_dir, "pages", "02_Chat_History.py"),
        os.path.join(current_dir, "web", "pages", "02_Chat_History.py"),
    ]
    for path in candidates:
        if os.path.exists(path):
            return "pages/02_Chat_History.py" if "pages" in path else path
    return "pages/02_Chat_History.py"


def navigate_to_history():
    try:
        st.switch_page(get_history_page_path())
    except Exception as e:
        st.error(f"Cannot navigate to history page: {e}")


def _get_current_provider() -> str:
    return st.session_state.get("current_model", {}).get("provider", "gemini")


def _provider_label() -> str:
    model = st.session_state.get("current_model", {})
    return model.get("display_name", _get_current_provider().title())


def _build_conversation_history() -> list:
    history = []
    for msg in st.session_state.get("structured_messages", []):
        msg_type = msg.get("type", "")
        content = str(msg.get("content", ""))
        if msg_type == "user":
            history.append({"role": "user", "content": content})
        elif msg_type == "ai":
            history.append({"role": "assistant", "content": content[:1500]})
        elif msg_type == "tool":
            tool_name = msg.get("tool_display_name", "tool")
            history.append({
                "role": "assistant",
                "content": f"[{tool_name} output]: {content[:600]}"
            })
    return history


def _show_persistent_notification():
    """Display stored error/warning from previous run — survives st.rerun()."""
    notification = st.session_state.get("persistent_notification")
    if not notification:
        return

    msg = notification.get("message", "")
    kind = notification.get("kind", "error")  # "error" | "warning" | "info"

    col1, col2 = st.columns([10, 1])
    with col1:
        if kind == "warning":
            st.warning(msg)
        elif kind == "info":
            st.info(msg)
        else:
            st.error(msg)
    with col2:
        if st.button("✕", key="dismiss_notification"):
            st.session_state.persistent_notification = None
            st.rerun()


def main():
    try:
        app_state._initialize_session_state()
        app_state._initialize_user_session()
        app_state._initialize_logging()
    except Exception as e:
        st.error(f"App state initialization error: {e}")
        st.code(traceback.format_exc())
        return

    provider = _get_current_provider()
    if not check_provider_ready(provider):
        st.error(
            f"API key for '{provider}' is not configured. "
            "Please go back to model selection and set up your API key."
        )
        if st.button("← Back to Model Selection"):
            st.switch_page("streamlit_app.py")
        return

    if not st.session_state.get("current_model"):
        st.warning("No model selected. Please go back to model selection.")
        if st.button("← Back to Model Selection"):
            st.switch_page("streamlit_app.py")
        return

    if not st.session_state.get("executor_ready", False):
        st.warning("AI agents not initialized. Please wait...")
        with st.spinner("Initializing AI agents..."):
            current_model = st.session_state.get("current_model")
            if current_model:
                try:
                    success = run_async(executor_manager.initialize_with_model(current_model))
                    if success:
                        st.session_state.executor_ready = True
                        st.rerun()
                    else:
                        st.error(st.session_state.get("initialization_error", "Initialization failed."))
                        if st.button("← Back to Model Selection"):
                            st.switch_page("streamlit_app.py")
                except Exception as e:
                    st.error(f"Failed to initialize: {e}")
                    if st.button("← Back to Model Selection"):
                        st.switch_page("streamlit_app.py")
        return

    st.logo(ICON_TEXT, icon_image=ICON, size="large", link="http://localhost:8501/")
    st.title(":red[Decepticon]")

    # ── Show any persistent notification from previous workflow run ──────────
    _show_persistent_notification()

    _setup_sidebar()
    _display_main_interface()


def _setup_sidebar():
    callbacks = {
        "on_model_info": lambda: st.info(f"Using {_provider_label()}"),
        "on_chat_history": navigate_to_history,
        "on_new_chat": _create_new_chat,
        "on_debug_mode_change": app_state.set_debug_mode,
    }
    try:
        current_model = st.session_state.get("current_model")
        active_agent = st.session_state.get("active_agent")
        completed_agents = st.session_state.get("completed_agents", [])
        session_stats = app_state.get_session_stats()
        debug_info = app_state.get_debug_info()
    except Exception as e:
        st.error(f"Sidebar data load error: {e}")
        current_model = active_agent = None
        completed_agents = []
        session_stats = {
            "messages_count": 0, "events_count": 0, "steps_count": 0,
            "elapsed_time": 0, "active_agent": None, "completed_agents_count": 0,
        }
        debug_info = {
            "user_id": "Error", "thread_id": "Error",
            "executor_ready": False, "workflow_running": False,
        }

    sidebar.render_complete_sidebar(
        model_info=current_model,
        active_agent=active_agent,
        completed_agents=completed_agents,
        session_stats=session_stats,
        debug_info=debug_info,
        callbacks=callbacks,
    )


def _display_main_interface():
    if "terminal_visible" not in st.session_state:
        st.session_state.terminal_visible = True

    terminal_processor.initialize_terminal_state()

    chat_height = app_state.get_env_config().get("chat_height", 700)
    chat_container = st.container(height=chat_height, border=False)

    with chat_container:
        messages_area = st.container()
        if not st.session_state.get("workflow_running", False):
            structured_messages = st.session_state.get("structured_messages", [])
            chat_messages.display_messages(structured_messages, messages_area)

    _handle_user_input(messages_area)


def _handle_user_input(messages_area):
    user_input = st.chat_input("Type your red team request here...")

    if not user_input or st.session_state.get("workflow_running", False):
        return

    # Clear any previous notification when user sends a new message
    st.session_state.persistent_notification = None

    # ── LLM-based interceptor ─────────────────────────────────────────────────
    current_model = st.session_state.get("current_model", {})
    conversation_history = _build_conversation_history()

    classification = classify_and_respond(
        user_input,
        current_model,
        conversation_history,
    )

    if classification["is_casual"]:
        reply = classification["reply"]
        user_msg = workflow_handler.message_processor._create_user_message(user_input)
        with messages_area:
            chat_messages.display_user_message(user_msg)
        reply_msg = {
            "type": "ai",
            "agent_id": "decepticon",
            "display_name": "Decepticon",
            "avatar": "🤖",
            "content": reply,
            "id": f"casual_{hash(user_input)}",
        }
        st.session_state.structured_messages.append(user_msg)
        st.session_state.structured_messages.append(reply_msg)
        with messages_area:
            chat_messages.display_agent_message(reply_msg)
        app_state.save_messages()  # persist casual reply too
        return
    # ── End interceptor ───────────────────────────────────────────────────────

    async def execute_workflow():
        validation = workflow_handler.validate_execution_state()
        if not validation["can_execute"]:
            # Store as persistent so it survives rerun
            st.session_state.persistent_notification = {
                "kind": "error",
                "message": validation.get("error_message", "Cannot execute workflow"),
            }
            return

        user_message = workflow_handler.prepare_user_input(user_input)
        with messages_area:
            chat_messages.display_user_message(user_message)

        ui_callbacks = {
            "on_message_ready": lambda msg: _display_message_callback(msg, messages_area),
            "on_terminal_message": lambda tool_name, content: None,
            "on_workflow_complete": lambda: None,
            "on_error": lambda err: _store_workflow_error(err),
        }

        result = await workflow_handler.execute_workflow_logic(
            user_input, ui_callbacks
        )

        if not result["success"] and result.get("error_message"):
            st.session_state.persistent_notification = {
                "kind": "error",
                "message": result["error_message"],
            }

    run_async(execute_workflow())

    # Persist messages to disk so they survive page refresh
    app_state.save_messages()
    st.rerun()


def _store_workflow_error(err: str):
    """Store error in session state so it persists across st.rerun()."""
    import re
    err_str = str(err)

    if "429" in err_str or "rate_limit_exceeded" in err_str or "tokens per day" in err_str:
        wait_match = re.search(r"try again in ([0-9]+m[0-9.]+s)", err_str)
        wait_time = wait_match.group(1) if wait_match else "a few minutes"
        st.session_state.persistent_notification = {
            "kind": "warning",
            "message": (
                f"⏳ **Groq daily token limit reached.**\n\n"
                f"- ⏱ Wait **{wait_time}** for the limit to reset\n"
                f"- 🔵 Switch to **Gemini** (Back to Model Selection)\n"
                f"- 🔑 Add Groq API keys from separate accounts in `.env`"
            ),
        }
    elif "400" in err_str or "tool_use_failed" in err_str:
        st.session_state.persistent_notification = {
            "kind": "warning",
            "message": (
                "⚠️ **The agent encountered a tool call error.**\n\n"
                "This usually happens when a follow-up question confused the swarm. "
                "Please start a **New Chat** and try again."
            ),
        }
    else:
        st.session_state.persistent_notification = {
            "kind": "error",
            "message": f"Workflow error: {err_str}",
        }


def _display_message_callback(message, messages_area):
    with messages_area:
        msg_type = message.get("type", "")
        if msg_type == "ai":
            chat_messages.display_agent_message(message, streaming=True)
        elif msg_type == "tool":
            chat_messages.display_tool_message(message)


def _create_new_chat():
    try:
        app_state.create_new_conversation()
        executor_manager.reset()
        st.session_state.persistent_notification = None

        current_model = st.session_state.get("current_model") or {
            "model_name": "gemini-2.5-flash",
            "display_name": "Gemini 2.5 Flash",
            "provider": "gemini",
        }

        run_async(executor_manager.initialize_with_model(current_model))
        terminal_processor.clear_terminal_state()
        st.success("✨ New chat session started!")
        st.rerun()

    except Exception as e:
        st.error(f"Failed to create new chat: {e}")
        st.code(traceback.format_exc())


if __name__ == "__main__":
    main()