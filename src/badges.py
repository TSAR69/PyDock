"""Notification badge support for PyDock.

Associates notification information with applications and displays red
unread badges on dock icons. Read-only access to Windows notification sources.
"""

from __future__ import annotations

import logging
import threading
from typing import Optional

from PySide6.QtCore import QObject, Signal

logger = logging.getLogger("pydock.badges")


class BadgeManager(QObject):
    """Manages notification badges for docked applications."""

    badge_changed = Signal(str, int)  # app_id, count

    def __init__(self) -> None:
        super().__init__()
        self._badges: dict[str, int] = {}
        self._lock = threading.Lock()
        self._manual_badges: dict[str, int] = {}

    def set_badge(self, app_id: str, count: int) -> None:
        """Set the badge count for an application (manual/configurable)."""
        count = max(0, int(count))
        with self._lock:
            self._manual_badges[app_id] = count
        self.badge_changed.emit(app_id, count)
        logger.debug("Badge set for %s: %d", app_id, count)

    def clear_badge(self, app_id: str) -> None:
        """Clear the badge for an application."""
        self.set_badge(app_id, 0)

    def get_badge(self, app_id: str) -> int:
        """Get the current badge count for an application."""
        with self._lock:
            return self._manual_badges.get(app_id, 0)

    def clear_all(self) -> None:
        with self._lock:
            self._manual_badges.clear()

    def all_badges(self) -> dict[str, int]:
        with self._lock:
            return dict(self._manual_badges)
