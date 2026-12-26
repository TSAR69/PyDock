"""Claude OAuth integration for PyDock.

Optional OAuth flow for Claude-related features. Local-only token handling.
"""

from __future__ import annotations

import logging
from typing import Optional

from PySide6.QtCore import QObject, Signal

logger = logging.getLogger("pydock.claude_oauth")


class ClaudeOAuth(QObject):
    """Handles Claude OAuth (optional)."""

    auth_completed = Signal(str)  # token
    auth_failed = Signal(str)  # error

    def __init__(self, config) -> None:
        super().__init__()
        self.config = config
        self._token: Optional[str] = None

    def start_auth(self) -> None:
        logger.info("Claude OAuth start (stub - configure client credentials)")
        self.auth_failed.emit("OAuth not configured")

    def set_token(self, token: str) -> None:
        self._token = token

    def token(self) -> Optional[str]:
        return self._token

    def cleanup(self) -> None:
        self._token = None
