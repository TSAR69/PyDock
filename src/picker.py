"""Window picker for PyDock.

Window-selection interface with thumbnails and application identities.
"""

from __future__ import annotations

import logging

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QVBoxLayout, QLabel, QWidget

from .shell import get_all_windows

logger = logging.getLogger("pydock.picker")


class PickerWindow(QWidget):
    """Window selection overlay."""

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setWindowFlags(Qt.WindowType.FramelessWindowHint | Qt.WindowType.Tool | Qt.WindowType.WindowStaysOnTopHint)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self._build_ui()

    def _build_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 16, 16, 16)
        title = QLabel("Select Window")
        f = title.font()
        f.setBold(True)
        f.setPointSizeF(14)
        title.setFont(f)
        title.setStyleSheet("color: #FFFFFF;")
        layout.addWidget(title)
        for w in get_all_windows():
            lb = QLabel(f"{w.title or w.executable_name} ({w.executable_name})")
            lb.setStyleSheet("color: #FFFFFF; padding: 4px;")
            layout.addWidget(lb)
        layout.addStretch()


class PickerManager:
    """Manages the window picker."""

    def __init__(self) -> None:
        self._window: PickerWindow | None = None

    def show_picker(self) -> None:
        if self._window:
            self._window.close()
        self._window = PickerWindow()
        self._window.show()

    def hide_picker(self) -> None:
        if self._window:
            self._window.close()
            self._window = None
