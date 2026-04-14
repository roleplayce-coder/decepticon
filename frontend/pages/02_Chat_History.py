"""
Chat History Page — lists all past sessions and lets you open any one.
"""

import streamlit as st
import os
import sys

sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(__file__))))

from frontend.web.components.chat_history import ChatHistoryComponent
from frontend.web.core.history_manager import get_history_manager
from frontend.web.core.app_state import get_app_state_manager
from frontend.web.utils.constants import ICON, ICON_TEXT

history_manager = get_history_manager()
app_state = get_app_state_manager()
chat_history = ChatHistoryComponent()


def main():
    current_theme = "dark" if st.session_state.get("dark_mode", True) else "light"
    st.logo(ICON_TEXT, icon_image=ICON, size="large")

    # ── If a session is open, show its viewer ────────────────────────────────
    if st.session_state.get("viewing_session_id"):
        _display_session_viewer()
        return

    # ── Otherwise show the session list ──────────────────────────────────────
    _display_session_list()


def _display_session_list():
    chat_history.hide_sidebar()
    chat_history.render_page_header()

    # Load sessions FIRST so we know whether to show Delete All
    with st.spinner("Loading sessions..."):
        result = history_manager.load_sessions(limit=50)

    if not result["success"]:
        col1, col2, _ = st.columns([1, 1, 5])
        with col1:
            if st.button("← Back", use_container_width=True):
                st.switch_page("pages/01_Chat.py")
        with col2:
            if st.button("✨ New Chat", use_container_width=True):
                app_state.create_new_conversation()
                st.switch_page("pages/01_Chat.py")
        st.divider()
        retry = chat_history.show_error_state(result["error"])
        if retry:
            st.rerun()
        return

    sessions = result["sessions"]
    has_sessions = bool(sessions)

    # Show Delete All only when sessions exist
    if has_sessions:
        col1, col2, col3, col4 = st.columns([1, 1, 1, 4])
    else:
        col1, col2, col3 = st.columns([1, 1, 6])

    with col1:
        if st.button("← Back", use_container_width=True):
            st.switch_page("pages/01_Chat.py")
    with col2:
        if st.button("✨ New Chat", use_container_width=True):
            app_state.create_new_conversation()
            st.switch_page("pages/01_Chat.py")
    if has_sessions:
        with col3:
            if st.button("🗑️ Delete All", use_container_width=True):
                st.session_state.confirm_delete_all = True

    # Confirm delete all dialog
    if has_sessions and st.session_state.get("confirm_delete_all"):
        st.warning("⚠️ Delete ALL sessions? This cannot be undone.")
        c1, c2 = st.columns(2)
        with c1:
            if st.button("Yes, delete all", type="primary", use_container_width=True):
                count = history_manager.logger.delete_all_sessions()
                st.session_state.confirm_delete_all = False
                st.success(f"Deleted {count} sessions.")
                st.rerun()
        with c2:
            if st.button("Cancel", use_container_width=True):
                st.session_state.confirm_delete_all = False
                st.rerun()

    st.divider()

    if not sessions:
        chat_history.render_empty_state()
        return

    chat_history.render_sessions_header(len(sessions))

    # Filter options
    filter_opts = chat_history.render_filter_options()
    filtered = history_manager.filter_sessions(
        sessions,
        date_filter=filter_opts["date_filter"],
        sort_option=filter_opts["sort_option"],
    )

    st.divider()

    # Render each session card with all buttons on one line
    for i, session in enumerate(filtered):
        session_id = session.get("session_id", "")

        with st.container():
            col_info, col_open, col_export, col_del = st.columns([5, 1, 1, 1])

            with col_info:
                time_str = session.get("formatted_time") or session.get("start_time", "")[:19]
                model = session.get("model", "unknown")
                event_count = session.get("event_count", 0)
                preview = session.get("preview") or "No messages"
                st.markdown(f"**🕐 {time_str}**")
                st.caption(f"Model: `{model}` · Events: {event_count} · ID: `{session_id[:16]}...`")
                st.markdown(f"_{preview[:120]}{'...' if len(preview) > 120 else ''}_")

            with col_open:
                if st.button("Open", key=f"open_{i}", use_container_width=True, type="primary"):
                    st.session_state.viewing_session_id = session_id
                    st.rerun()

            with col_export:
                export_data = history_manager.prepare_export_data(session_id)
                if export_data:
                    st.download_button(
                        "Export",
                        data=export_data,
                        file_name=f"session_{session_id[:8]}.json",
                        mime="application/json",
                        key=f"export_{i}",
                        use_container_width=True,
                    )

            with col_del:
                if st.session_state.get(f"confirm_delete_{i}"):
                    dc1, dc2 = st.columns(2)
                    with dc1:
                        if st.button("✓", key=f"do_delete_{i}", type="primary", use_container_width=True, help="Confirm delete"):
                            if history_manager.logger:
                                history_manager.logger.delete_session(session_id)
                            st.session_state[f"confirm_delete_{i}"] = False
                            st.rerun()
                    with dc2:
                        if st.button("✗", key=f"cancel_delete_{i}", use_container_width=True, help="Cancel delete"):
                            st.session_state[f"confirm_delete_{i}"] = False
                            st.rerun()
                else:
                    if st.button("🗑️", key=f"del_{i}", use_container_width=True, help="Delete this session"):
                        st.session_state[f"confirm_delete_{i}"] = True
                        st.rerun()

            st.divider()


def _display_session_viewer():
    """Show full chat messages from a selected session."""
    chat_history.hide_sidebar()
    session_id = st.session_state.viewing_session_id

    st.logo(ICON_TEXT, icon_image=ICON, size="large")
    st.title("📋 :red[Session Viewer]")

    col1, col2, col3 = st.columns([1, 1, 5])
    with col1:
        if st.button("← History List", use_container_width=True):
            st.session_state.viewing_session_id = None
            st.rerun()
    with col2:
        if st.button("Load into Chat", use_container_width=True, type="primary"):
            _load_session_into_chat(session_id)
            st.switch_page("pages/01_Chat.py")

    st.divider()

    # Load session data
    session_data = None
    if history_manager.logger:
        session_data = history_manager.logger.load_session(session_id)

    if not session_data:
        st.error("Session not found.")
        return

    start_time = session_data.get("start_time", "")[:19]
    model = session_data.get("model", "unknown")
    events = session_data.get("events", [])

    st.markdown(f"**Session:** `{session_id[:16]}...`")
    st.caption(f"Started: {start_time} · Model: {model} · {len(events)} events")
    st.divider()

    # Render events as chat bubbles
    for event in events:
        event_type = event.get("event_type", "")
        content = event.get("content", "")
        agent_name = event.get("agent_name", "")
        tool_name = event.get("tool_name", "")

        if event_type == "user_input":
            with st.chat_message("user"):
                st.markdown(content)

        elif event_type == "agent_response":
            with st.chat_message("assistant", avatar="🤖"):
                st.markdown(f"**{agent_name or 'Agent'}**")
                st.markdown(content)

        elif event_type == "tool_output":
            with st.chat_message("tool", avatar="🔧"):
                st.markdown(f"**{tool_name or 'Tool'}**")
                if len(content) > 3000:
                    st.code(content[:3000] + "\n[truncated...]")
                else:
                    st.code(content)

    # Export button at bottom
    st.divider()
    export_data = history_manager.prepare_export_data(session_id)
    if export_data:
        st.download_button(
            "⬇️ Export as JSON",
            data=export_data,
            file_name=f"session_{session_id[:8]}.json",
            mime="application/json",
        )


def _load_session_into_chat(session_id: str):
    """Convert session events into structured_messages and load into chat."""
    if not history_manager.logger:
        return

    session_data = history_manager.logger.load_session(session_id)
    if not session_data:
        return

    events = session_data.get("events", [])
    structured = []

    for i, event in enumerate(events):
        event_type = event.get("event_type", "")
        content = event.get("content", "")
        agent_name = event.get("agent_name", "")
        tool_name = event.get("tool_name", "")

        if event_type == "user_input":
            structured.append({
                "type": "user",
                "content": content,
                "id": f"hist_user_{i}",
            })
        elif event_type == "agent_response":
            structured.append({
                "type": "ai",
                "agent_id": agent_name.lower().replace(" ", "_") if agent_name else "agent",
                "display_name": agent_name or "Agent",
                "avatar": "🤖",
                "content": content,
                "id": f"hist_ai_{i}",
            })
        elif event_type == "tool_output":
            structured.append({
                "type": "tool",
                "tool_name": tool_name,
                "tool_display_name": tool_name or "Tool",
                "content": content,
                "id": f"hist_tool_{i}",
            })

    st.session_state.structured_messages = structured
    st.session_state.viewing_session_id = None
    app_state.save_messages()


if __name__ == "__main__":
    main()