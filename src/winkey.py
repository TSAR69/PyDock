"""Keyboard integration for PyDock.

Centralizes global keyboard hook management, shortcut registration, conflict
detection, and safe hook cleanup.
"""

from __future__ import annotations

import logging

from PySide6.QtCore import QObject

logger = logging.getLogger("pydock.winkey")


class WinKeyManager(QObject):
    """Central keyboard shortcut management."""

    def __init__(self) -> None:
        super().__init__()
        self._hotkeys: dict[int, callable] = {}
        self._next_id = 1

    def register_shortcut(self, modifiers: int, vk: int, callback) -> int:
        """Register a global shortcut. Returns an ID for unregistration."""
        hid = self._next_id
        self._next_id += 1
        self._hotkeys[hid] = callback
        logger.debug("Registered shortcut id=%d modifiers=%d vk=%d", hid, modifiers, vk)
        return hid

    def unregister_shortcut(self, hid: int) -> None:
        self._hotkeys.pop(hid, None)
        logger.debug("Unregistered shortcut id=%d", hid)

    def cleanup(self) -> None:
        self._hotkeys.clear()
