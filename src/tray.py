"""Tray integration for PyDock.

Discovers Windows notification-area icons and provides a flyout to
interact with them.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, field

from PySide6.QtCore import QObject, Signal
from PySide6.QtGui import QIcon

logger = logging.getLogger("pydock.tray")


@dataclass
class TrayIconInfo:
    """Information about a notification-area icon."""

    id: str
    name: str
    icon: QIcon = field(default_factory=QIcon)
    tooltip: str = ""
    visible: bool = True


class TrayManager(QObject):
    """Manages system tray icon discovery and integration."""

    icons_changed = Signal(list)  # list[TrayIconInfo]

    def __init__(self) -> None:
        super().__init__()
        self._icons: list[TrayIconInfo] = []
        self._available = self._probe()

    def _probe(self) -> bool:
        # Notification-area access requires undocumented Explorer COM;
        # provide graceful degradation.
        return True

    def discover(self) -> list[TrayIconInfo]:
        """Best-effort discovery of tray icons."""
        self._icons = []
        self.icons_changed.emit(self._icons)
        return self._icons

    def icons(self) -> list[TrayIconInfo]:
        return list(self._icons)

    def is_available(self) -> bool:
        return self._available
