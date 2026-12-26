"""Display management for PyDock.

Detects connected displays, their dimensions, scaling, primary monitor,
positions, and orientation. Handles monitor connection/disconnection.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass
from typing import Callable

from PySide6.QtCore import QObject, QPoint, QRect, QSize, Signal
from PySide6.QtGui import QGuiApplication

logger = logging.getLogger("pydock.display")


@dataclass
class MonitorInfo:
    """Information about a single display monitor."""

    name: str
    geometry: QRect  # Full screen geometry in virtual desktop coords
    available_geometry: QRect  # Excluding taskbar etc.
    scale: float  # Device pixel ratio
    primary: bool
    orientation: str  # "landscape" or "portrait"
    dpi: int


class DisplayManager(QObject):
    """Manages multi-monitor information and display change events."""

    monitors_changed = Signal(list)  # list[MonitorInfo]
    primary_changed = Signal(MonitorInfo)

    def __init__(self) -> None:
        super().__init__()
        self._monitors: list[MonitorInfo] = []
        self._app = QGuiApplication.instance()
        if self._app is None:
            # Will be set later when QApplication exists.
            self._app = None
        self._refresh()

    def _screen_to_monitor(self, screen) -> MonitorInfo:
        geo = screen.geometry()
        avail = screen.availableGeometry()
        dpi = screen.physicalDotsPerInch()
        scale = screen.devicePixelRatio()
        orientation = "landscape" if geo.width() >= geo.height() else "portrait"
        return MonitorInfo(
            name=screen.name() or f"Display {len(self._monitors) + 1}",
            geometry=geo,
            available_geometry=avail,
            scale=scale,
            primary=screen.primaryOrientation() == screen.primaryOrientation() and screen == QGuiApplication.primaryScreen(),
            orientation=orientation,
            dpi=int(dpi),
        )

    def _refresh(self) -> None:
        if self._app is None:
            return
        screens = self._app.screens()
        monitors = [self._screen_to_monitor(s) for s in screens]
        self._monitors = monitors
        logger.info("Detected %d monitor(s)", len(monitors))

    def monitors(self) -> list[MonitorInfo]:
        return list(self._monitors)

    def primary(self) -> MonitorInfo | None:
        for m in self._monitors:
            if m.primary:
                return m
        return self._monitors[0] if self._monitors else None

    def monitor_at(self, index: int) -> MonitorInfo | None:
        if 0 <= index < len(self._monitors):
            return self._monitors[index]
        return None

    def available_geometry(self, monitor_index: int = 0) -> QRect:
        mon = self.monitor_at(monitor_index)
        if mon is None:
            return QRect()
        return mon.available_geometry

    def scale_for_monitor(self, monitor_index: int = 0) -> float:
        mon = self.monitor_at(monitor_index)
        return mon.scale if mon else 1.0

    def dpi_for_monitor(self, monitor_index: int = 0) -> int:
        mon = self.monitor_at(monitor_index)
        return mon.dpi if mon else 96

    def on_screen_added(self, screen) -> None:
        self._refresh()
        self.monitors_changed.emit(self._monitors)

    def on_screen_removed(self, screen) -> None:
        self._refresh()
        self.monitors_changed.emit(self._monitors)

    def bind_to_app(self, app) -> None:
        """Connect to QGuiApplication screen signals."""
        self._app = app
        app.screenAdded.connect(lambda s: self.on_screen_added(s))
        app.screenRemoved.connect(lambda s: self.on_screen_removed(s))
        self._refresh()
        self.monitors_changed.emit(self._monitors)
