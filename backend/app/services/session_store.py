from __future__ import annotations

from datetime import datetime, timezone
from threading import Lock
from uuid import uuid4


class InMemorySessionStore:
    """Simple in-memory session store for sprint MVP."""

    def __init__(self, max_messages: int = 20) -> None:
        self._max_messages = max_messages
        self._sessions: dict[str, list[dict]] = {}
        self._lock = Lock()

    def resolve_session_id(self, session_id: str | None = None) -> str:
        if session_id and session_id.strip():
            return session_id.strip()
        return str(uuid4())

    def get_history(self, session_id: str) -> list[dict]:
        with self._lock:
            return list(self._sessions.get(session_id, []))

    def append_user_message(
        self,
        session_id: str,
        query: str,
        role: str,
        language: str,
    ) -> None:
        self._append_message(
            session_id,
            {
                "role": "user",
                "query": query,
                "user_role": role,
                "language": language,
                "created_at": datetime.now(timezone.utc).isoformat(),
            },
        )

    def append_assistant_message(
        self,
        session_id: str,
        payload: dict,
    ) -> None:
        self._append_message(
            session_id,
            {
                "role": "assistant",
                "payload": payload,
                "created_at": datetime.now(timezone.utc).isoformat(),
            },
        )

    def clear_history(self, session_id: str) -> bool:
        with self._lock:
            existed = session_id in self._sessions
            self._sessions.pop(session_id, None)
            return existed

    def _append_message(self, session_id: str, message: dict) -> None:
        with self._lock:
            messages = self._sessions.setdefault(session_id, [])
            messages.append(message)
            if len(messages) > self._max_messages:
                self._sessions[session_id] = messages[-self._max_messages :]


session_store = InMemorySessionStore()

