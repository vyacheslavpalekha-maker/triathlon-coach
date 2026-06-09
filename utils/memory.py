"""Per-user conversation memory."""

from dataclasses import dataclass, field
from typing import Any


@dataclass
class UserSession:
    history: list[dict[str, Any]] = field(default_factory=list)
    mode: str | None = None
    voice: str | None = None
    profile_notes: str = ""
    last_image_bytes: bytes | None = None
    last_image_mime: str = "image/jpeg"

    def add_message(self, role: str, content: str) -> None:
        self.history.append({"role": role, "content": content})

    def set_last_image(self, image_bytes: bytes, mime_type: str = "image/jpeg") -> None:
        self.last_image_bytes = image_bytes
        self.last_image_mime = mime_type

    def get_messages(self, max_messages: int) -> list[dict[str, Any]]:
        return self.history[-max_messages:]

    def clear(self) -> None:
        self.history.clear()
        self.profile_notes = ""
        self.last_image_bytes = None
        self.last_image_mime = "image/jpeg"


class SessionManager:
    def __init__(self) -> None:
        self._sessions: dict[int, UserSession] = {}

    def get(self, user_id: int) -> UserSession:
        if user_id not in self._sessions:
            self._sessions[user_id] = UserSession()
        return self._sessions[user_id]

    def reset(self, user_id: int) -> None:
        if user_id in self._sessions:
            self._sessions[user_id].clear()
