"""Tray flyout for PyDock."""

from __future__ import annotations

import logging

from PySide6.QtWidgets import QVBoxLayout, QLabel, QWidget

from .config import ConfigManager
from .flyout import Flyout
from .tray import TrayManager

logger = logging.getLogger("pydock.fly_tray")


class FlyTray(Flyout):
    """System tray icons flyout."""

    def __init__(self, config: ConfigManager, tray: TrayManager, trigger_pos, parent=None) -> None:
        super().__init__(config, trigger_pos, parent)
        self.tray = tray
        self._width = 300
        self._height = 400
        self._build_ui()
        tray.icons_changed.connect(self._on_icons)

    def _build_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 16, 16, 16)
        layout.setSpacing(8)

        title = QLabel("System Tray")
        f = title.font()
        f.setPointSizeF(16)
        f.setBold(True)
        title.setFont(f)
        title.setStyleSheet("color: #FFFFFF;")
        layout.addWidget(title)

        self._list = QWidget()
        self._list_layout = QVBoxLayout(self._list)
        self._list_layout.setSpacing(6)
        layout.addWidget(self._list, stretch=1)

    def _on_icons(self, icons) -> None:
        while self._list_layout.count():
            child = self._list_layout.takeAt(0)
            if child.widget():
                child.widget().deleteLater()
        if not icons:
            lb = QLabel("No tray icons")
            lb.setStyleSheet("color: #AAAAAA;")
            self._list_layout.addWidget(lb)
        for icon in icons:
            lb = QLabel(icon.name)
            lb.setStyleSheet("color: #FFFFFF;")
            self._list_layout.addWidget(lb)
