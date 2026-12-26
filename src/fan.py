"""Window fan and previews for PyDock.

Fan-style window preview for applications with multiple windows.
"""

from __future__ import annotations

import logging

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QVBoxLayout, QLabel, QWidget

from .shell import get_windows_for_app

logger = logging.getLogger("pydock.fan")


class FanWindow(QWidget):
    """Fan-style window preview overlay."""

    def __init__(self, app_name: str, windows: list, parent=None) -> None:
        super().__init__(parent)
        self.app_name = app_name
        self.windows = windows
        self.setWindowFlags(Qt.WindowType.FramelessWindowHint | Qt.WindowType.Tool | Qt.WindowType.WindowStaysOnTopHint)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self._build_ui()

    def _build_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 16, 16, 16)
        title = QLabel(f"{self.app_name} Windows")
        f = title.font()
        f.setBold(True)
        f.setPointSizeF(14)
        title.setFont(f)
        title.setStyleSheet("color: #FFFFFF;")
        layout.addWidget(title)
        for w in self.windows:
            lb = QLabel(w.title or f"Window {w.hwnd}")
            lb.setStyleSheet("color: #FFFFFF; padding: 6px;")
            layout.addWidget(lb)
        layout.addStretch()


class FanManager:
    """Manages window fan previews."""

    def __init__(self) -> None:
        self._window: FanWindow | None = None

    def show_fan(self, app_name: str, windows: list) -> None:
        if self._window:
            self._window.close()
        self._window = FanWindow(app_name, windows)
        self._window.show()

    def hide_fan(self) -> None:
        if self._window:
            self._window.close()
            self._window = None
