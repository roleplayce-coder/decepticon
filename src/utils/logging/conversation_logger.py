"""
Minimal conversation logger (Gemini-ready)
"""

import json
import uuid
from datetime import datetime
from pathlib import Path
from typing import Dict, Any, List, Optional
from dataclasses import dataclass
from enum import Enum


class EventType(Enum):
    USER_INPUT = "user_input"
    AGENT_RESPONSE = "agent_response"
    TOOL_COMMAND = "tool_command"
    TOOL_OUTPUT = "tool_output"


@dataclass
class ConversationEvent:
    event_type: EventType
    timestamp: str
    content: str
    agent_name: Optional[str] = None
    tool_name: Optional[str] = None
    event_id: str = None

    def __post_init__(self):
        if self.event_id is None:
            self.event_id = str(uuid.uuid4())

    def to_dict(self) -> Dict[str, Any]:
        data = {
            "event_type": self.event_type.value,
            "timestamp": self.timestamp,
            "content": self.content
        }
        if self.agent_name:
            data["agent_name"] = self.agent_name
        if self.tool_name:
            data["tool_name"] = self.tool_name
        return data


@dataclass
class ConversationSession:
    session_id: str
    start_time: str
    events: List[ConversationEvent]
    model_info: Optional[str] = None  # 🔥 Added (Gemini info)

    def add_event(self, event: ConversationEvent):
        self.events.append(event)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "session_id": self.session_id,
            "start_time": self.start_time,
            "model_info": self.model_info,
            "events": [e.to_dict() for e in self.events]
        }


class ConversationLogger:

    def __init__(self, base_path: str = "logs"):
        self.base_path = Path(base_path)
        self.base_path.mkdir(exist_ok=True)
        self.current_session: Optional[ConversationSession] = None

    def _get_session_file_path(self, session_id: str) -> Path:
        date_str = datetime.now().strftime("%Y/%m/%d")
        path = self.base_path / date_str
        path.mkdir(parents=True, exist_ok=True)
        return path / f"session_{session_id}.json"

    def start_session(self, model_name: str = "gemini-2.5-flash") -> str:
        session_id = str(uuid.uuid4())

        self.current_session = ConversationSession(
            session_id=session_id,
            start_time=datetime.now().isoformat(),
            events=[],
            model_info=model_name  # 🔥 store Gemini model
        )
        return session_id

    def log_event(self, event_type: EventType, content: str = "",
                  agent_name: str = None, tool_name: str = None):

        if not self.current_session:
            return None

        event = ConversationEvent(
            event_type=event_type,
            timestamp=datetime.now().isoformat(),
            content=content,
            agent_name=agent_name,
            tool_name=tool_name
        )

        self.current_session.add_event(event)
        return event.event_id

    def log_user_input(self, content: str):
        return self.log_event(EventType.USER_INPUT, content)

    def log_agent_response(self, agent_name: str, content: str):
        return self.log_event(EventType.AGENT_RESPONSE, content, agent_name=agent_name)

    def log_tool_command(self, tool_name: str, command: str):
        return self.log_event(EventType.TOOL_COMMAND, command, tool_name=tool_name)

    def log_tool_output(self, tool_name: str, output: str):
        return self.log_event(EventType.TOOL_OUTPUT, output, tool_name=tool_name)

    def save_session(self):
        if not self.current_session:
            return False

        try:
            file_path = self._get_session_file_path(self.current_session.session_id)
            with open(file_path, "w", encoding="utf-8") as f:
                json.dump(self.current_session.to_dict(), f, indent=2, ensure_ascii=False)
            return True
        except Exception as e:
            print(f"Save error: {e}")
            return False

    def end_session(self):
        if not self.current_session:
            return None

        session_id = self.current_session.session_id
        self.save_session()
        self.current_session = None
        return session_id


# 🔥 Global instance
_logger: Optional[ConversationLogger] = None


def get_conversation_logger() -> ConversationLogger:
    global _logger
    if _logger is None:
        _logger = ConversationLogger()
    return _logger