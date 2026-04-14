"""
애플리케이션 상태 관리 모듈
- 세션 상태 초기화 및 관리
- 모델 선택 영속성 (새로고침 후에도 유지)
"""

import streamlit as st
import time
import hashlib
import uuid
import json
import os
import sys
from datetime import datetime
from typing import Dict, Any, Optional

sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(__file__)))))

from src.utils.memory import create_thread_config, create_memory_namespace
from src.utils.logging.logger import get_logger

# File to persist model selection across refreshes
MODEL_PERSIST_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "data", ".last_model.json")
MESSAGES_PERSIST_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "data", ".last_messages.json")


def _save_model_to_disk(model_info: dict):
    try:
        os.makedirs(os.path.dirname(MODEL_PERSIST_FILE), exist_ok=True)
        with open(MODEL_PERSIST_FILE, "w") as f:
            json.dump(model_info, f)
    except Exception:
        pass


def _load_model_from_disk() -> Optional[dict]:
    try:
        if os.path.exists(MODEL_PERSIST_FILE):
            with open(MODEL_PERSIST_FILE, "r") as f:
                return json.load(f)
    except Exception:
        pass
    return None


def _save_messages_to_disk(messages: list):
    try:
        os.makedirs(os.path.dirname(MESSAGES_PERSIST_FILE), exist_ok=True)
        with open(MESSAGES_PERSIST_FILE, "w", encoding="utf-8") as f:
            json.dump(messages, f, ensure_ascii=False)
    except Exception:
        pass


def _load_messages_from_disk() -> list:
    try:
        if os.path.exists(MESSAGES_PERSIST_FILE):
            with open(MESSAGES_PERSIST_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
    except Exception:
        pass
    return []


class AppStateManager:
    
    def __init__(self):
        self.logger = None
        self._initialize_session_state()
        self._initialize_user_session()
        self._initialize_logging()

    def _initialize_session_state(self):
        """Session state initialization — safe to call multiple times."""

        # Restore model and messages from disk if not in session state
        persisted_model = None
        if "current_model" not in st.session_state or st.session_state.get("current_model") is None:
            persisted_model = _load_model_from_disk()

        # Only restore messages if a model was also persisted (same session context)
        # This prevents stale messages from showing on a fresh app launch
        persisted_messages = []
        if ("structured_messages" not in st.session_state or not st.session_state.get("structured_messages")) and persisted_model:
            persisted_messages = _load_messages_from_disk()

        defaults = {
            "executor_ready": False,
            "direct_executor": None,
            "messages": [],
            "structured_messages": persisted_messages,
            "terminal_messages": [],
            "event_history": [],
            "current_model": persisted_model,  # restored from disk if available
            "models_by_provider": {},
            "models_cache_timestamp": 0,
            "workflow_running": False,
            "initialization_in_progress": False,
            "initialization_error": None,
            "active_agent": None,
            "completed_agents": [],
            "current_step": 0,
            "agent_status_placeholders": {},
            "terminal_placeholder": None,
            "terminal_history": [],
            "keep_initial_ui": True,
            "show_controls": False,
            "session_start_time": time.time(),
            "debug_mode": os.getenv("DEBUG_MODE", "false").lower() == "true",
            "replay_mode": False,
            "replay_session_id": None,
            "replay_completed": False,
            "logging_session_id": None,
            "persistent_notification": None,
        }

        for key, default_value in defaults.items():
            if key not in st.session_state:
                st.session_state[key] = default_value

    def _initialize_user_session(self):
        if "user_id" not in st.session_state:
            browser_info = f"{st.session_state.get('_session_id', '')}{datetime.now().strftime('%Y%m%d')}"
            user_hash = hashlib.md5(browser_info.encode()).hexdigest()[:8]
            st.session_state.user_id = f"user_{user_hash}"

        if "thread_config" not in st.session_state:
            st.session_state.thread_config = create_thread_config(
                user_id=st.session_state.user_id,
                conversation_id=None
            )

        if "memory_namespace" not in st.session_state:
            st.session_state.memory_namespace = create_memory_namespace(
                user_id=st.session_state.user_id,
                namespace_type="memories"
            )

    def _initialize_logging(self):
        if "logger" not in st.session_state:
            st.session_state.logger = get_logger()
            self.logger = st.session_state.logger

    def save_model_selection(self, model_info: dict):
        """Call this when user selects a model — persists across refresh."""
        st.session_state.current_model = model_info
        _save_model_to_disk(model_info)

    def save_messages(self):
        """Save current structured_messages to disk — call after each workflow completes."""
        messages = st.session_state.get("structured_messages", [])
        _save_messages_to_disk(messages)

    def reset_session(self, keep_model: bool = True):
        if hasattr(st.session_state, 'logger') and st.session_state.logger and st.session_state.logger.current_session:
            st.session_state.logger.end_session()

        reset_keys = [
            "executor_ready", "messages", "structured_messages", "terminal_messages",
            "workflow_running", "active_agent", "completed_agents", "current_step",
            "agent_status_placeholders", "terminal_placeholder", "event_history",
            "initialization_in_progress", "initialization_error", "terminal_history",
            "keep_initial_ui", "show_controls", "persistent_notification",
            "replay_mode", "replay_session_id", "replay_completed",
        ]

        if not keep_model:
            reset_keys.extend(["current_model", "models_by_provider", "models_cache_timestamp"])

        # Clear persisted messages on new chat
        _save_messages_to_disk([])
        st.session_state.session_start_time = time.time()

        for key in reset_keys:
            if key in st.session_state:
                if key in ["agent_status_placeholders"]:
                    st.session_state[key] = {}
                elif key in ["messages", "structured_messages", "terminal_messages",
                             "completed_agents", "event_history", "terminal_history"]:
                    st.session_state[key] = []
                elif key in ["current_step"]:
                    st.session_state[key] = 0
                elif key in ["keep_initial_ui"]:
                    st.session_state[key] = True
                elif key in ["persistent_notification"]:
                    st.session_state[key] = None
                else:
                    st.session_state[key] = False if key not in ["current_model", "terminal_placeholder", "direct_executor"] else None

        if "direct_executor" in st.session_state:
            st.session_state.direct_executor = None

    def create_new_conversation(self):
        new_conversation_id = str(uuid.uuid4())
        st.session_state.thread_config = create_thread_config(
            user_id=st.session_state.user_id,
            conversation_id=new_conversation_id
        )
        self.reset_session(keep_model=True)
        return new_conversation_id

    def get_env_config(self) -> Dict[str, Any]:
        return {
            "debug_mode": os.getenv("DEBUG_MODE", "false").lower() == "true",
            "theme": os.getenv("THEME", "dark"),
            "docker_container": os.getenv("DOCKER_CONTAINER", "decepticon-kali"),
            "chat_height": int(os.getenv("CHAT_HEIGHT", "700"))
        }

    def set_debug_mode(self, mode: bool):
        st.session_state.debug_mode = mode

    def get_session_stats(self) -> Dict[str, Any]:
        session_start_time = getattr(st.session_state, 'session_start_time', time.time())
        return {
            "messages_count": len(getattr(st.session_state, 'structured_messages', [])),
            "events_count": len(getattr(st.session_state, 'event_history', [])),
            "steps_count": getattr(st.session_state, 'current_step', 0),
            "elapsed_time": int(time.time() - session_start_time),
            "active_agent": getattr(st.session_state, 'active_agent', None),
            "completed_agents_count": len(getattr(st.session_state, 'completed_agents', [])),
        }

    def get_debug_info(self) -> Dict[str, Any]:
        debug_info = {
            "user_id": st.session_state.get("user_id", "Not set"),
            "thread_id": st.session_state.get("thread_config", {}).get("configurable", {}).get("thread_id", "Not set"),
            "executor_ready": getattr(st.session_state, 'executor_ready', False),
            "workflow_running": getattr(st.session_state, 'workflow_running', False),
        }
        if hasattr(st.session_state, 'logger') and st.session_state.logger and st.session_state.logger.current_session:
            current_session = st.session_state.logger.current_session
            debug_info["logging"] = {
                "session_id": current_session.session_id,
                "events_count": len(current_session.events),
            }
        return debug_info

    def is_ready(self) -> bool:
        return (
            st.session_state.executor_ready and
            st.session_state.current_model is not None and
            not st.session_state.initialization_in_progress
        )


_app_state_manager = None

def get_app_state_manager() -> AppStateManager:
    global _app_state_manager
    if _app_state_manager is None:
        _app_state_manager = AppStateManager()
    return _app_state_manager