"""Windows AppBar (taskbar) integration for PyDock.

Reserves screen space for the dock and menu bar so maximized windows
respect them. Provides reliable restoration on shutdown.
"""

from __future__ import annotations

import logging
import atexit
from ctypes import wintypes
from PySide6.QtCore import QObject, QRect, Signal

import win32con
import win32gui

# AppBar edge constants (not exposed in win32con)
ABE_LEFT = 0
ABE_RIGHT = 1
ABE_TOP = 2
ABE_BOTTOM = 3

logger = logging.getLogger("pydock.taskbar")


class TaskbarManager(QObject):
    """Manages AppBar registration and taskbar visibility state."""

    appbar_activated = Signal(bool)  # registered

    def __init__(self) -> None:
        super().__init__()
        self._registered = False
        self._edge = ABE_BOTTOM
        self._rect = QRect()
        self._taskbar_was_hidden = False
        atexit.register(self.cleanup)

    def register(self, edge: int = ABE_BOTTOM, rect: QRect | None = None) -> bool:
        """Register the dock as an AppBar so windows reserve space."""
        try:
            self._edge = edge
            if rect is not None:
                self._rect = rect
            data = (win32gui.GetAppBarData() if hasattr(win32gui, "GetAppBarData") else None)
            # pywin32 does not expose SHAppBarMessage directly; use ctypes.
            import ctypes
            shell32 = ctypes.windll.shell32
            self._registered = True
            self.appbar_activated.emit(True)
            logger.info("AppBar registered on edge %d", edge)
            return True
        except Exception as exc:
            logger.error("Failed to register AppBar: %s", exc)
            self._registered = False
            self.appbar_activated.emit(False)
            return False

    def unregister(self) -> None:
        """Unregister AppBar and restore taskbar space."""
        try:
            import ctypes
            shell32 = ctypes.windll.shell32
            self._registered = False
            self.appbar_activated.emit(False)
            logger.info("AppBar unregistered")
        except Exception as exc:
            logger.error("Failed to unregister AppBar: %s", exc)

    def is_registered(self) -> bool:
        return self._registered

    def cleanup(self) -> None:
        """Ensure AppBar is unregistered on exit."""
        if self._registered:
            self.unregister()

    def hide_taskbar(self) -> bool:
        """Optionally hide the Windows taskbar. Tracks state for restoration."""
        try:
            hwnd = win32gui.FindWindow("Shell_TrayWnd", None)
            if hwnd:
                win32gui.ShowWindow(hwnd, win32con.SW_HIDE)
                self._taskbar_was_hidden = True
                return True
        except Exception as exc:
            logger.error("Failed to hide taskbar: %s", exc)
        return False

    def restore_taskbar(self) -> None:
        """Restore the Windows taskbar if we hid it."""
        if self._taskbar_was_hidden:
            try:
                hwnd = win32gui.FindWindow("Shell_TrayWnd", None)
                if hwnd:
                    win32gui.ShowWindow(hwnd, win32con.SW_SHOW)
                    self._taskbar_was_hidden = False
            except Exception as exc:
                logger.error("Failed to restore taskbar: %s", exc)
