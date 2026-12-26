"""Hang detection for PyDock.

Monitors UI responsiveness, background worker failures, and stuck native
operations. Records diagnostics without automatic restart.
"""

from __future__ import annotations

import logging
import threading
import time
from collections import deque

from PySide6.QtCore import QObject, QTimer

logger = logging.getLogger("pydock.hang")


class HangDetector(QObject):
    """Application health monitoring."""

    def __init__(self, config) -> None:
        super().__init__()
        self.config = config
        self._last_ui_tick = time.time()
        self._ui_freeze_threshold_ms = 5000
        self._diagnostics: deque = deque(maxlen=100)
        self._timer: QTimer | None = None
        self._worker_failures: list[str] = []

    def start(self, interval_ms: int = 1000) -> None:
        self._timer = QTimer(self)
        self._timer.timeout.connect(self._check_ui)
        self._timer.start(interval_ms)

    def stop(self) -> None:
        if self._timer:
            self._timer.stop()
            self._timer = None

    def mark_ui_tick(self) -> None:
        self._last_ui_tick = time.time()

    def record_worker_failure(self, worker: str, error: str) -> None:
        msg = f"{time.strftime('%H:%M:%S')} worker={worker} error={error}"
        self._worker_failures.append(msg)
        if len(self._worker_failures) > 50:
            self._worker_failures.pop(0)
        logger.warning("Worker failure: %s", msg)

    def _check_ui(self) -> None:
        elapsed = (time.time() - self._last_ui_tick) * 1000
        if elapsed > self._ui_freeze_threshold_ms:
            msg = f"UI freeze detected: {elapsed:.0f}ms since last tick"
            self._diagnostics.append(msg)
            logger.warning(msg)

    def diagnostics(self) -> list[str]:
        return list(self._diagnostics)
