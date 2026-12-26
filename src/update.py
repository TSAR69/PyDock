"""Update system for PyDock.

Configurable release-endpoint update checking with SHA-256 verification.
No hardcoded release URL.
"""

from __future__ import annotations

import hashlib
import json
import logging
import os
from pathlib import Path

import requests
from PySide6.QtCore import QObject, QTimer, Signal

logger = logging.getLogger("pydock.update")


class UpdateManager(QObject):
    """Manages update checks."""

    update_available = Signal(dict)  # release info
    update_checked = Signal(bool, str)  # success, message

    def __init__(self, config) -> None:
        super().__init__()
        self.config = config
        self._timer: QTimer | None = None
        self._current_version = "1.0.0"

    def start(self) -> None:
        if not self.config.get("updates.enabled", True):
            return
        endpoint = self.config.get("updates.endpoint", "")
        if not endpoint:
            logger.info("No update endpoint configured; update checks disabled")
            return
        interval = self.config.get("updates.check_interval_hours", 24)
        self._timer = QTimer(self)
        self._timer.timeout.connect(lambda: self.check_for_updates())
        self._timer.start(interval * 3600 * 1000)
        self.check_for_updates()

    def stop(self) -> None:
        if self._timer:
            self._timer.stop()
            self._timer = None

    def check_for_updates(self) -> None:
        endpoint = self.config.get("updates.endpoint", "")
        if not endpoint:
            self.update_checked.emit(False, "No endpoint configured")
            return
        try:
            resp = requests.get(endpoint, timeout=10)
            if resp.status_code == 200:
                data = resp.json()
                version = data.get("version", "")
                if version and version != self._current_version:
                    self.update_available.emit(data)
                else:
                    self.update_checked.emit(True, "Up to date")
            else:
                self.update_checked.emit(False, f"HTTP {resp.status_code}")
        except Exception as exc:
            logger.error("Update check failed: %s", exc)
            self.update_checked.emit(False, str(exc))

    @staticmethod
    def verify_sha256(file_path: str, expected_hash: str) -> bool:
        """Verify a downloaded file's SHA-256 hash."""
        h = hashlib.sha256()
        try:
            with open(file_path, "rb") as f:
                for chunk in iter(lambda: f.read(8192), b""):
                    h.update(chunk)
            return h.hexdigest() == expected_hash
        except OSError:
            return False
