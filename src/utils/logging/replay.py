"""
Replay system (Gemini-ready, optimized)
"""

import streamlit as st
from datetime import datetime
from typing import Dict, Any, Optional

from src.utils.logging.logger import get_logger


class ReplaySystem:

    def __init__(self):
        self.logger = get_logger()

    def start_replay(self, session_id: str) -> bool:
        try:
            session = self.logger.load_session(session_id)
            if not session:
                return False

            # 🔥 Store replay session
            st.session_state.replay_mode = True
            st.session_state.replay_session = session
            st.session_state.replay_session_id = session_id

            # 🔥 Show model (Gemini awareness)
            st.session_state.replay_model = session.model or "gemini-2.5-flash"

            # Backup old data
            for key in ["frontend_messages", "terminal_messages", "event_history"]:
                st.session_state[f"backup_{key}"] = st.session_state.get(key, []).copy()

            st.session_state.backup_active_agent = st.session_state.get("active_agent")
            st.session_state.backup_completed_agents = st.session_state.get("completed_agents", []).copy()

            # 🔥 Clear current UI
            st.session_state.frontend_messages = []
            st.session_state.terminal_messages = []
            st.session_state.event_history = []
            st.session_state.active_agent = None
            st.session_state.completed_agents = []

            return True

        except Exception as e:
            print(f"Replay start error: {e}")
            return False

    def stop_replay(self):
        st.session_state.replay_mode = False
        st.session_state.replay_completed = True

        # Clean replay data
        for key in [
            "replay_session",
            "replay_session_id",
            "replay_model"
        ]:
            if key in st.session_state:
                del st.session_state[key]

        # Remove backups (we don't restore intentionally)
        for key in list(st.session_state.keys()):
            if key.startswith("backup_"):
                del st.session_state[key]

    def is_replay_mode(self) -> bool:
        return st.session_state.get("replay_mode", False)

    async def execute_replay(self, chat_area, agents_container, chat_ui):
        session = st.session_state.get("replay_session")

        if not session or not session.events:
            return

        with st.status("🔄 Replaying session...", expanded=True) as status:

            replay_messages = []
            terminal_messages = []
            agents_involved = []

            for event in session.events:
                msg = self._convert_to_frontend_message(event)

                if msg:
                    replay_messages.append(msg)

                    if msg.get("type") == "tool":
                        terminal_messages.append(msg)

                    if event.agent_name and event.agent_name not in agents_involved:
                        agents_involved.append(event.agent_name)

            # 🔥 Apply messages
            st.session_state.frontend_messages = replay_messages
            st.session_state.terminal_messages = terminal_messages

            # 🔥 Agent state
            if agents_involved:
                st.session_state.completed_agents = agents_involved[:-1]
                st.session_state.active_agent = agents_involved[-1].lower()

            # 🔥 Show model info (Gemini)
            model_used = st.session_state.get("replay_model", "gemini-2.5-flash")

            status.update(
                label=f"✅ Replay Complete ({model_used}) | {len(replay_messages)} messages",
                state="complete"
            )

    def _convert_to_frontend_message(self, event) -> Optional[Dict[str, Any]]:
        timestamp = datetime.now().isoformat()

        if event.event_type.value == "user_input":
            return {
                "type": "user",
                "content": event.content,
                "timestamp": timestamp
            }

        elif event.event_type.value == "agent_response":
            msg = {
                "type": "ai",
                "agent_id": (event.agent_name or "agent").lower(),
                "display_name": event.agent_name or "Agent",
                "avatar": self._get_agent_avatar(event.agent_name),
                "content": event.content,
                "timestamp": timestamp,
                "id": f"replay_agent_{timestamp}"
            }

            if getattr(event, "tool_calls", None):
                msg["tool_calls"] = event.tool_calls

            return msg

        elif event.event_type.value == "tool_command":
            return {
                "type": "tool",
                "tool_display_name": event.tool_name or "Tool",
                "content": f"$ {event.content}",
                "timestamp": timestamp
            }

        elif event.event_type.value == "tool_output":
            return {
                "type": "tool",
                "tool_display_name": event.tool_name or "Output",
                "content": event.content,
                "timestamp": timestamp
            }

        return None

    def _get_agent_avatar(self, agent_name: str) -> str:
        if not agent_name:
            return "🤖"

        mapping = {
            "planner": "🧠",
            "recon": "🔍",
            "initial": "🔑",
            "summary": "📋",
        }

        name = agent_name.lower()
        for key, avatar in mapping.items():
            if key in name:
                return avatar

        return "🤖"


# 🔥 Global instance
_replay_system: Optional[ReplaySystem] = None


def get_replay_system() -> ReplaySystem:
    global _replay_system
    if _replay_system is None:
        _replay_system = ReplaySystem()
    return _replay_system