"""Genie minimize/restore animation for PyDock.

Animation state machine coordinating capture, mesh-based distortion, and
restoration of windows into dock icons. GPU rendering delegated to genie_gpu.py.
"""

from __future__ import annotations

import logging
import threading
import time
from enum import Enum
from typing import Optional

from PySide6.QtCore import QObject, QTimer, QPoint, Signal
from PySide6.QtGui import QPixmap

from .config import ConfigManager
from .genie_gpu import GenieGpuRenderer

logger = logging.getLogger("pydock.genie")


class GenieState(Enum):
    IDLE = "idle"
    MINIMIZING = "minimizing"
    RESTORING = "restoring"
    CANCELLED = "cancelled"


class GenieAnimation:
    """Per-window genie animation state."""

    def __init__(self, hwnd: int, target_rect, pixmap: QPixmap) -> None:
        self.hwnd = hwnd
        self.target_rect = target_rect  # dock icon rect
        self.pixmap = pixmap  # captured window content
        self.progress = 0.0  # 0 -> 1
        self.state = GenieState.IDLE
        self.start_time = 0.0


class GenieManager(QObject):
    """Coordinates genie minimize/restore animations."""

    animation_finished = Signal(int, str)  # hwnd, outcome ("minimized"|"restored")

    def __init__(self, config: ConfigManager) -> None:
        super().__init__()
        self.config = config
        self._enabled = config.get("animations.genie_enabled", True)
        self._renderer: Optional[GenieGpuRenderer] = GenieGpuRenderer(config)
        self._active: dict[int, GenieAnimation] = {}
        self._timer = QTimer(self)
        self._timer.setInterval(16)
        self._timer.timeout.connect(self._tick)
        self._timer.start()

    def is_enabled(self) -> bool:
        return self._enabled and self._renderer is not None and self._renderer.available()

    def minimize_window(self, hwnd: int, target_rect, pixmap: QPixmap) -> None:
        """Start genie minimize animation."""
        if not self.is_enabled():
            self.animation_finished.emit(hwnd, "minimized")
            return
        anim = GenieAnimation(hwnd, target_rect, pixmap)
        anim.state = GenieState.MINIMIZING
        anim.start_time = time.time()
        self._active[hwnd] = anim

    def restore_window(self, hwnd: int, source_rect, pixmap: QPixmap) -> None:
        """Start genie restore animation."""
        if not self.is_enabled():
            self.animation_finished.emit(hwnd, "restored")
            return
        anim = GenieAnimation(hwnd, source_rect, pixmap)
        anim.state = GenieState.RESTORING
        anim.start_time = time.time()
        self._active[hwnd] = anim

    def cancel(self, hwnd: int) -> None:
        if hwnd in self._active:
            self._active[hwnd].state = GenieState.CANCELLED

    def _tick(self) -> None:
        now = time.time()
        finished = []
        for hwnd, anim in list(self._active.items()):
            elapsed = now - anim.start_time
            duration = 0.6  # seconds
            progress = min(1.0, elapsed / duration)
            if anim.state == GenieState.CANCELLED:
                progress = 1.0
            anim.progress = progress
            if progress >= 1.0:
                outcome = "minimized" if anim.state == GenieState.MINIMIZING else "restored"
                finished.append((hwnd, outcome))
        for hwnd, outcome in finished:
            anim = self._active.pop(hwnd, None)
            self.animation_finished.emit(hwnd, outcome)
