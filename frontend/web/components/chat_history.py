"""
Chat History UI Component
"""

import streamlit as st
import json
from datetime import datetime
from typing import Dict, Any, List, Optional, Callable
from frontend.web.utils.constants import ICON, ICON_TEXT
import time


class ChatHistoryComponent:

    def __init__(self):
        pass

    def render_page_header(self):
        st.logo(ICON_TEXT, icon_image=ICON, size="large")
        st.title("📊 :red[Session Logs]")

    def render_back_button(self, callback: Callable = None) -> bool:
        col1, col2 = st.columns([1, 4])
        with col1:
            if st.button("← Back", use_container_width=True):
                if callback:
                    callback()
                return True
        return False

    def render_empty_state(self):
        st.info("📭 No chat sessions found")
        st.markdown("Start a new conversation to see your chat history here.")
        return False

    def render_sessions_header(self, session_count: int, total_count: int = None):
        st.subheader("📋 Recent Sessions")
        if total_count and total_count > session_count:
            st.caption(f"Showing {session_count} of {total_count} sessions")
        else:
            st.caption(f"Showing {session_count} recent sessions")

    def render_filter_options(self) -> Dict[str, str]:
        with st.expander("🔍 Filter & Sort", expanded=False):
            col1, col2 = st.columns(2)
            with col1:
                date_filter = st.selectbox(
                    "Filter by Date",
                    options=["All", "Today", "Last 7 days", "Last 30 days"],
                    index=0
                )
            with col2:
                sort_option = st.selectbox(
                    "Sort by",
                    options=["Newest First", "Oldest First", "Most Events"],
                    index=0
                )
        return {"date_filter": date_filter, "sort_option": sort_option}

    def format_session_time(self, session_time: str) -> str:
        try:
            dt = datetime.fromisoformat(session_time.replace('Z', '+00:00'))
            return dt.strftime("%Y-%m-%d %H:%M:%S")
        except:
            return session_time[:19] if len(session_time) > 19 else session_time

    def render_session_card(
        self,
        session: Dict[str, Any],
        index: int,
        callbacks: Optional[Dict[str, Callable]] = None
    ) -> Optional[str]:
        if callbacks is None:
            callbacks = {}

        session_id = session.get('session_id', 'Unknown')

        with st.container(border=True):
            col_info, col_open, col_export, col_delete = st.columns([5, 1, 1, 1])

            with col_info:
                time_str = self.format_session_time(session.get('start_time', ''))
                model_info = session.get('model', 'unknown')
                event_count = session.get('event_count', 0)
                preview_text = session.get('preview', 'No user input found')
                if len(preview_text) > 120:
                    preview_text = preview_text[:120] + "..."
                st.markdown(f"**🕒 {time_str}**")
                st.caption(f"Model: `{model_info}` · Events: {event_count} · ID: `{session_id[:16]}...`")
                st.markdown(f"_{preview_text}_")

            with col_open:
                if st.button("📂 Open", key=f"open_{index}", use_container_width=True, type="primary"):
                    st.session_state.viewing_session_id = session_id
                    st.rerun()

            with col_export:
                export_filename = f"session_{session_id[:8]}_{datetime.now().strftime('%Y%m%d')}.json"
                if "get_export_data" in callbacks:
                    export_data = callbacks["get_export_data"](session_id)
                    if export_data:
                        st.download_button(
                            label="💾 Export",
                            data=export_data,
                            file_name=export_filename,
                            mime="application/json",
                            key=f"export_{index}",
                            use_container_width=True
                        )

            with col_delete:
                if st.session_state.get(f"confirm_delete_{index}"):
                    if st.button("✅ Confirm", key=f"do_delete_{index}",
                                 use_container_width=True, type="primary"):
                        if "on_delete" in callbacks:
                            callbacks["on_delete"](session_id)
                        st.session_state[f"confirm_delete_{index}"] = False
                        st.rerun()
                else:
                    if st.button("🗑️ Delete", key=f"del_{index}", use_container_width=True):
                        st.session_state[f"confirm_delete_{index}"] = True
                        st.rerun()

        return None

    def render_session_details(self, session: Dict[str, Any]):
        session_id = session.get('session_id', 'Unknown')
        with st.expander(f"Session Details - {session_id[:16]}...", expanded=True):
            col1, col2 = st.columns(2)
            with col1:
                st.markdown("**Session Info:**")
                st.json({
                    "Session ID": session_id,
                    "Start Time": session.get('start_time', 'Unknown'),
                    "Event Count": session.get('event_count', 0),
                    "Model": session.get('model', 'Unknown')
                })
            with col2:
                st.markdown("**Preview:**")
                st.text_area("Content", value=session.get('preview', ''), height=100, disabled=True)

    def render_sessions_list(
        self,
        sessions: List[Dict[str, Any]],
        callbacks: Optional[Dict[str, Callable]] = None
    ):
        filter_options = self.render_filter_options()
        st.divider()
        for i, session in enumerate(sessions):
            self.render_session_card(session, i, callbacks)

    def render_complete_history_page(
        self,
        sessions: List[Dict[str, Any]] = None,
        callbacks: Optional[Dict[str, Callable]] = None
    ):
        self.hide_sidebar()
        self.render_page_header()

        has_sessions = bool(sessions)

        # ── Top nav — Delete All only shown when sessions exist ───────────────
        if has_sessions:
            col1, col2, col3, _ = st.columns([1, 1, 1, 4])
        else:
            col1, col2, _ = st.columns([1, 1, 6])

        with col1:
            if st.button("← Back", use_container_width=True):
                if callbacks and "on_back" in callbacks:
                    callbacks["on_back"]()
        with col2:
            if st.button("✨ New Chat", use_container_width=True):
                if callbacks and "on_new_chat" in callbacks:
                    callbacks["on_new_chat"]()
        if has_sessions:
            with col3:
                if st.button("🗑️ Delete All", use_container_width=True):
                    st.session_state.confirm_delete_all = True

        # Delete all confirmation dialog
        if has_sessions and st.session_state.get("confirm_delete_all"):
            st.warning("⚠️ Delete ALL sessions? This cannot be undone.")
            dc1, dc2 = st.columns(2)
            with dc1:
                if st.button("Yes, delete all", type="primary", use_container_width=True):
                    if callbacks and "on_delete_all" in callbacks:
                        callbacks["on_delete_all"]()
                    st.session_state.confirm_delete_all = False
                    st.rerun()
            with dc2:
                if st.button("Cancel", use_container_width=True):
                    st.session_state.confirm_delete_all = False
                    st.rerun()

        st.divider()

        if not has_sessions:
            self.render_empty_state()
            return

        self.render_sessions_header(len(sessions))
        self.render_sessions_list(sessions, callbacks)

    def hide_sidebar(self):
        st.markdown("""
        <style>
            [data-testid="stSidebarNav"] { display: none; }
            section[data-testid="stSidebar"] { display: none !important; }
            .main .block-container { padding-left: 1rem; padding-right: 1rem; max-width: none; }
        </style>
        """, unsafe_allow_html=True)

    def show_loading_state(self, message: str = "Loading sessions..."):
        with st.spinner(message):
            time.sleep(0.1)

    def show_error_state(self, error_msg: str):
        st.error(f"Error loading sessions: {error_msg}")
        if st.button("🔄 Retry", use_container_width=True):
            return True
        return False