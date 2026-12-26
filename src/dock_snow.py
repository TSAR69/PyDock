"""Dock snow integration."""

from __future__ import annotations

import logging

from PySide6.QtCore import QTimer
from PySide6.QtGui import QPainter

from .snow import SnowEffect

logger = logging.getLogger("pydock.dock_snow")


class DockSnow:
    """Manages snow effect on the dock window."""

    def __init__(self, dock_window, enabled: bool = True) -> None:
        self.dock_window = dock_window
        self._snow: SnowEffect | None = None
        self._timer: QTimer | None = None
        if enabled:
            self.start()

    def start(self) -> None:
        self._snow = SnowEffect(self.dock_window.width(), self.dock_window.height())
        self._timer = QTimer(self.dock_window)
        self._timer.timeout.connect(self._tick)
        self._timer.start(30)

    def _tick(self) -> None:
        if self._snow:
            self._snow.update()
            self.dock_window.update()

    def paint(self, painter: QPainter) -> None:
        if self._snow:
            self._snow.paint(painter)

    def cleanup(self) -> None:
        if self._timer:
            self._timer.stop()
            self._timer = None
        if self._snow:
            self._snow.cleanup()
            self._snow = None
