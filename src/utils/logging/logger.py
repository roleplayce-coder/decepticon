"""
Minimal Logger (Gemini-ready)
Fixed: added list_sessions() and load_session() methods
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
class Event:
    event_type: EventType
    timestamp: str
    content: str
    agent_name: Optional[str] = None
    tool_name: Optional[str] = None
    tool_calls: Optional[List[Dict[str, Any]]] = None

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
        if self.tool_calls:
            data["tool_calls"] = self.tool_calls
        return data


@dataclass
class Session:
    session_id: str
    start_time: str
    events: List[Event]
    model: Optional[str] = "gemini-2.5-flash"

    def to_dict(self) -> Dict[str, Any]:
        return {
            "session_id": self.session_id,
            "start_time": self.start_time,
            "model": self.model,
            "events": [e.to_dict() for e in self.events]
        }


class Logger:

    def __init__(self, base_path: str = "logs"):
        self.base_path = Path(base_path)
        self.base_path.mkdir(exist_ok=True)
        self.current_session: Optional[Session] = None

    def _get_session_file_path(self, session_id: str) -> Path:
        date_path = datetime.now().strftime("%Y/%m/%d")
        folder = self.base_path / date_path
        folder.mkdir(parents=True, exist_ok=True)
        return folder / f"session_{session_id}.json"

    def start_session(self, model_info: str = "gemini-2.5-flash") -> str:
        session_id = str(uuid.uuid4())
        self.current_session = Session(
            session_id=session_id,
            start_time=datetime.now().isoformat(),
            events=[],
            model=model_info
        )
        print(f"🚀 Session started with model: {model_info}")
        return session_id

    def log_user_input(self, content: str):
        if self.current_session:
            self.current_session.events.append(Event(
                EventType.USER_INPUT,
                datetime.now().isoformat(),
                content
            ))

    def log_agent_response(self, agent_name: str, content: str, tool_calls=None):
        if self.current_session:
            self.current_session.events.append(Event(
                EventType.AGENT_RESPONSE,
                datetime.now().isoformat(),
                content,
                agent_name=agent_name,
                tool_calls=tool_calls
            ))

    def log_tool_command(self, tool_name: str, command: str):
        if self.current_session:
            self.current_session.events.append(Event(
                EventType.TOOL_COMMAND,
                datetime.now().isoformat(),
                command,
                tool_name=tool_name
            ))

    def log_tool_output(self, tool_name: str, output: str):
        if self.current_session:
            self.current_session.events.append(Event(
                EventType.TOOL_OUTPUT,
                datetime.now().isoformat(),
                output,
                tool_name=tool_name
            ))

    def save_session(self):
        if not self.current_session:
            return False
        if not self.current_session.events:
            return False
        try:
            file_path = self._get_session_file_path(self.current_session.session_id)
            with open(file_path, "w", encoding="utf-8") as f:
                json.dump(self.current_session.to_dict(), f, indent=2, ensure_ascii=False)
            print(f"✅ Session saved: {file_path}")
            return True
        except Exception as e:
            print(f"❌ Save failed: {e}")
            return False

    def end_session(self):
        if not self.current_session:
            return None
        session_id = self.current_session.session_id
        self.save_session()
        self.current_session = None
        print(f"🛑 Session ended: {session_id}")
        return session_id

    def list_sessions(self, limit: int = 20) -> List[Dict[str, Any]]:
        """
        List all saved sessions from the logs folder.
        Returns a list of session summary dicts sorted newest first.
        """
        sessions = []
        try:
            # Walk all session JSON files under logs/
            for session_file in sorted(
                self.base_path.rglob("session_*.json"),
                key=lambda f: f.stat().st_mtime,
                reverse=True
            )[:limit]:
                try:
                    with open(session_file, "r", encoding="utf-8") as f:
                        data = json.load(f)

                    events = data.get("events", [])

                    # Get first user input as preview
                    preview = ""
                    for event in events:
                        if event.get("event_type") == "user_input":
                            preview = event.get("content", "")[:100]
                            break

                    sessions.append({
                        "session_id": data.get("session_id", ""),
                        "start_time": data.get("start_time", ""),
                        "model": data.get("model", "unknown"),
                        "event_count": len(events),
                        "preview": preview,
                        "file_path": str(session_file),
                    })
                except Exception:
                    continue  # Skip corrupted files

        except Exception as e:
            print(f"❌ list_sessions error: {e}")

        return sessions

    def load_session(self, session_id: str) -> Optional[Dict[str, Any]]:
        """
        Load a specific session by ID from the logs folder.
        Returns the raw session dict or None if not found.
        """
        try:
            for session_file in self.base_path.rglob(f"session_{session_id}.json"):
                with open(session_file, "r", encoding="utf-8") as f:
                    return json.load(f)
        except Exception as e:
            print(f"❌ load_session error: {e}")
        return None


    def delete_session(self, session_id: str) -> bool:
        """Delete a session file by ID."""
        try:
            for session_file in self.base_path.rglob(f"session_{session_id}.json"):
                session_file.unlink()
                print(f"🗑️ Session deleted: {session_file}")
                return True
        except Exception as e:
            print(f"❌ delete_session error: {e}")
        return False

    def delete_all_sessions(self) -> int:
        """Delete all session files and empty folders. Returns count deleted."""
        count = 0
        try:
            for session_file in list(self.base_path.rglob("session_*.json")):
                session_file.unlink()
                count += 1
            # Remove empty subdirectories
            for folder in sorted(self.base_path.rglob("*"), reverse=True):
                if folder.is_dir() and folder != self.base_path:
                    try:
                        folder.rmdir()  # only removes if empty
                    except OSError:
                        pass
        except Exception as e:
            print(f"❌ delete_all_sessions error: {e}")
        return count


# Global instance
_logger: Optional[Logger] = None


def get_logger() -> Logger:
    global _logger
    if _logger is None:
        _logger = Logger()
    return _logger