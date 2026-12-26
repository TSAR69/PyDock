"""Spotlight - global search interface for PyDock.

Alt+Space shortcut. Application search, system actions, incremental results.
"""

from __future__ import annotations

import logging

from PySide6.QtCore import Qt
from PySide6.QtGui import QFont
from PySide6.QtWidgets import QVBoxLayout, QLabel, QLineEdit, QListWidget, QListWidgetItem, QWidget

from .apps import AppDiscovery

logger = logging.getLogger("pydock.spotlight")


class SpotlightWindow(QWidget):
    """Global search window."""

    def __init__(self, app_discovery: AppDiscovery, parent=None) -> None:
        super().__init__(parent)
        self.app_discovery = app_discovery
        self.setWindowFlags(Qt.WindowType.FramelessWindowHint | Qt.WindowType.Tool | Qt.WindowType.WindowStaysOnTopHint)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self._build_ui()

    def _build_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        self._search = QLineEdit()
        self._search.setPlaceholderText("Search...")
        self._search.setFixedHeight(44)
        self._search.setStyleSheet("background: rgba(255,255,255,0.9); color: #000000; border-radius: 22px; padding: 0 24px; font-size: 18px;")
        self._search.textChanged.connect(self._filter)
        layout.addWidget(self._search)

        self._results = QListWidget()
        self._results.setStyleSheet("background: rgba(30,30,35,0.9); color: #FFFFFF; border: none; outline: none;")
        self._results.itemActivated.connect(self._activate)
        layout.addWidget(self._results, stretch=1)

        self._filter("")

    def _filter(self, text: str) -> None:
        self._results.clear()
        text = text.lower()
        apps = self.app_discovery.apps()
        for app in apps:
            if not text or text in app.name.lower():
                item = QListWidgetItem(app.name)
                item.setData(Qt.ItemDataRole.UserRole, app)
                self._results.addItem(item)
        if self._results.count() > 0:
            self._results.setCurrentRow(0)

    def _activate(self, item: QListWidgetItem) -> None:
        app = item.data(Qt.ItemDataRole.UserRole)
        if app:
            self.app_discovery.launch(app)
        self.close()

    def show_spotlight(self) -> None:
        self.show()
        self.raise_()
        self.activateWindow()
        self._search.setFocus()


class SpotlightManager:
    """Manages the spotlight search."""

    def __init__(self, app_discovery: AppDiscovery) -> None:
        self.app_discovery = app_discovery
        self._window: SpotlightWindow | None = None

    def open(self) -> None:
        if self._window is None:
            self._window = SpotlightWindow(self.app_discovery)
        self._window.show_spotlight()

    def close(self) -> None:
        if self._window:
            self._window.close()
