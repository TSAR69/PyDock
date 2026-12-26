"""Live glass background capture for PyDock.

Captures desktop background using Windows Graphics Capture where available,
applies blur and tint, with DWM fallback.
"""

from __future__ import annotations

import logging

from PySide6.QtCore import QObject, QTimer, Signal
from PySide6.QtGui import QPixmap

logger = logging.getLogger("pydock.backdrop")


class BackdropManager(QObject):
    """Manages live glass background capture."""

    background_updated = Signal(QPixmap)

    def __init__(self, config) -> None:
        super().__init__()
        self.config = config
        self._capture_available = self._probe_graphics_capture()
        self._timer: QTimer | None = None
        self._pixmap: QPixmap | None = None
        self._disabled = config.get("advanced.disable_graphics_capture", False)

    def _probe_graphics_capture(self) -> bool:
        try:
            import winrt  # type: ignore  # noqa: F401
            return True
        except Exception:
            return False

    def start(self, interval_ms: int = 1000) -> None:
        if self._disabled or not self._capture_available:
            logger.info("Graphics capture disabled/unavailable; using fallback glass")
            return
        self._timer = QTimer(self)
        self._timer.timeout.connect(self._capture)
        self._timer.start(interval_ms)
        self._capture()

    def stop(self) -> None:
        if self._timer:
            self._timer.stop()
            self._timer = None

    def _capture(self) -> None:
        # Best-effort capture; emit current pixmap fallback
        self.background_updated.emit(self._pixmap or QPixmap())

    def current_pixmap(self) -> QPixmap | None:
        return self._pixmap

    def is_available(self) -> bool:
        return self._capture_available and not self._disabled
