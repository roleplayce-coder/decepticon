"""
Sidebar UI Component — Gemini + Groq
"""

import streamlit as st
from typing import Dict, Any, List, Optional, Callable
from frontend.web.utils.constants import (
    AGENTS_INFO,
    CSS_CLASS_AGENT_STATUS,
    CSS_CLASS_STATUS_ACTIVE,
    CSS_CLASS_STATUS_COMPLETED,
)
from src.utils.agents import AgentManager

PROVIDER_DISPLAY = {
    "gemini": {"label": "Google Gemini", "icon": "🔵", "color": "#4a9eff"},
    "groq":   {"label": "Groq (Llama)",  "icon": "🟠", "color": "#ff6b2b"},
}


class SidebarComponent:

    def __init__(self):
        pass

    def _get_provider_info(self, provider: str) -> Dict[str, str]:
        return PROVIDER_DISPLAY.get(
            provider, {"label": provider.title(), "icon": "🤖", "color": "#888"}
        )

    def render_agent_status(
        self,
        container,
        active_agent: Optional[str] = None,
        completed_agents: Optional[List[str]] = None,
    ):
        if completed_agents is None:
            completed_agents = []

        if "agent_status_placeholders" not in st.session_state:
            st.session_state.agent_status_placeholders = {}

        is_initial_ui = st.session_state.get("keep_initial_ui", True)
        workflow_running = st.session_state.get("workflow_running", False)

        # Workflow just finished if:
        # - not currently running
        # - not initial UI (at least one task ran)
        # - active_agent is None OR active_agent is already in completed_agents
        #   (second case handles the bug where finally block didnt clear active_agent)
        workflow_just_finished = (
            not workflow_running
            and not is_initial_ui
            and len(completed_agents) > 0
            and (
                active_agent is None
                or active_agent in completed_agents
            )
        )

        for agent in AGENTS_INFO:
            agent_id = agent["id"]
            agent_name = agent["name"]
            agent_icon = agent["icon"]

            if agent_id not in st.session_state.agent_status_placeholders:
                st.session_state.agent_status_placeholders[agent_id] = container.empty()

            status_class = ""
            if not is_initial_ui:
                if workflow_just_finished:
                    # Workflow done — all completed agents get green, rest get nothing
                    if agent_id in completed_agents:
                        status_class = CSS_CLASS_STATUS_COMPLETED
                elif agent_id == active_agent:
                    status_class = CSS_CLASS_STATUS_ACTIVE
                elif agent_id in completed_agents:
                    status_class = CSS_CLASS_STATUS_COMPLETED

            st.session_state.agent_status_placeholders[agent_id].html(
                f"<div class='{CSS_CLASS_AGENT_STATUS} {status_class}'>"
                f"<div>{agent_icon} {agent_name}</div>"
                f"</div>"
            )

    def render_model_info(self, model_info: Optional[Dict[str, Any]] = None):
        if model_info:
            provider = model_info.get("provider", "gemini")
            model_name = model_info.get("display_name", model_info.get("model_name", "Unknown"))
            model_id = model_info.get("model_name", "")
        else:
            provider = "gemini"
            model_name = "Not selected"
            model_id = ""

        pinfo = self._get_provider_info(provider)

        is_dark = st.session_state.get("dark_mode", True)
        bg_color      = "#1a1a1a" if is_dark else "#f8f9fa"
        border_color  = "#333333" if is_dark else "#e9ecef"
        text_color    = "#ffffff" if is_dark else "#212529"
        subtitle_color = "#888888" if is_dark else "#6c757d"

        st.markdown(f"""
        <div style="
            background: {bg_color};
            border: 1px solid {border_color};
            border-radius: 8px;
            padding: 12px 16px;
            margin: 8px 0;
            display: flex;
            align-items: center;
            gap: 12px;
        ">
            <div style="color: {pinfo['color']}; font-size: 18px;">{pinfo['icon']}</div>
            <div style="flex: 1; min-width: 0;">
                <div style="
                    color: {text_color};
                    font-weight: 600;
                    font-size: 14px;
                    white-space: nowrap;
                    overflow: hidden;
                    text-overflow: ellipsis;
                ">{model_name}</div>
                <div style="color: {subtitle_color}; font-size: 12px; margin-top: 2px;">
                    {pinfo['label']}
                </div>
                <div style="
                    color: {subtitle_color};
                    font-size: 10px;
                    margin-top: 2px;
                    font-family: monospace;
                    opacity: 0.6;
                ">{model_id}</div>
            </div>
            <div style="
                width: 8px; height: 8px;
                background: #10b981;
                border-radius: 50%;
                flex-shrink: 0;
            "></div>
        </div>
        """, unsafe_allow_html=True)

    def render_navigation_buttons(self, callbacks: Optional[Dict[str, Callable]] = None):
        if callbacks is None:
            callbacks = {}

        if st.button("ℹ️ Model Info", use_container_width=True):
            if "on_model_info" in callbacks:
                callbacks["on_model_info"]()
            else:
                model = st.session_state.get("current_model", {})
                provider = model.get("provider", "gemini")
                name = model.get("display_name", "Unknown")
                pinfo = self._get_provider_info(provider)
                st.info(f"Using {pinfo['icon']} {name} ({pinfo['label']})")

        if st.button("✨ New Chat", use_container_width=True):
            if "on_new_chat" in callbacks:
                callbacks["on_new_chat"]()

        if st.button("📋 Chat History", use_container_width=True):
            if "on_chat_history" in callbacks:
                callbacks["on_chat_history"]()

    def render_settings_section(self, callbacks: Optional[Dict[str, Callable]] = None):
        if callbacks is None:
            callbacks = {}

        st.markdown("### ⚙️ Settings")

        if "on_theme_toggle" in callbacks:
            theme_manager = st.session_state.get("theme_manager")
            if theme_manager:
                theme_manager.create_theme_toggle(st)

        current_debug = st.session_state.get("debug_mode", False)
        debug_mode = st.checkbox("🐞 Debug Mode", value=current_debug)
        if debug_mode != current_debug:
            if "on_debug_mode_change" in callbacks:
                callbacks["on_debug_mode_change"](debug_mode)

    def render_session_stats(self, stats: Dict[str, Any]):
        with st.expander("📊 Session Stats", expanded=False):
            col1, col2 = st.columns(2)
            with col1:
                st.metric("Messages", stats.get("messages_count", 0))
                st.metric("Events", stats.get("events_count", 0))
            with col2:
                st.metric("Steps", stats.get("steps_count", 0))
                st.metric("Time", f"{stats.get('elapsed_time', 0)}s")

    def render_debug_info(self, debug_info: Dict[str, Any]):
        if not st.session_state.get("debug_mode"):
            return

        model = st.session_state.get("current_model", {})
        provider = model.get("provider", "gemini")
        pinfo = self._get_provider_info(provider)

        with st.expander("🔍 Debug Info", expanded=False):
            st.markdown("**Session Info:**")
            thread_id = debug_info.get("thread_id", "Not set")
            st.json({
                "user_id": debug_info.get("user_id", "Not set"),
                "thread_id": (thread_id[:8] + "...") if len(thread_id) > 8 else thread_id,
                "provider": pinfo["label"],
                "model": model.get("model_name", "Not set"),
            })
            if "logging" in debug_info:
                st.markdown("**Logging Info:**")
                st.json(debug_info["logging"])

    def render_complete_sidebar(
        self,
        model_info: Optional[Dict[str, Any]] = None,
        active_agent: Optional[str] = None,
        completed_agents: Optional[List[str]] = None,
        session_stats: Optional[Dict[str, Any]] = None,
        debug_info: Optional[Dict[str, Any]] = None,
        callbacks: Optional[Dict[str, Callable]] = None,
    ):
        with st.sidebar:
            agents_container = st.container()
            self.render_agent_status(agents_container, active_agent, completed_agents)
            st.divider()
            self.render_model_info(model_info)
            st.divider()
            self.render_navigation_buttons(callbacks)
            st.divider()
            self.render_settings_section(callbacks)
            if session_stats:
                self.render_session_stats(session_stats)
            if debug_info:
                self.render_debug_info(debug_info)

    def hide_sidebar(self):
        st.markdown("""
        <style>
            [data-testid="stSidebarNav"] { display: none; }
            section[data-testid="stSidebar"] { display: none !important; }
            .main .block-container { padding-left: 1rem; padding-right: 1rem; max-width: none; }
        </style>
        """, unsafe_allow_html=True)

    def show_back_button(self, callback: Callable = None, text: str = "← Back") -> bool:
        if st.button(text, use_container_width=True):
            if callback:
                callback()
            return True
        return False