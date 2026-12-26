"""Launchpad - full-screen application launcher for PyDock."""

from __future__ import annotations

import logging

from PySide6.QtCore import Qt
from PySide6.QtGui import QFont
from PySide6.QtWidgets import QVBoxLayout, QLabel, QLineEdit, QScrollArea, QWidget, QGridLayout

from .apps import AppDiscovery

logger = logging.getLogger("pydock.launchpad")


class LaunchpadWindow(QWidget):
    """Full-screen application launcher."""

    def __init__(self, app_discovery: AppDiscovery, parent=None) -> None:
        super().__init__(parent)
        self.app_discovery = app_discovery
        self.setWindowFlags(Qt.WindowType.FramelessWindowHint | Qt.WindowType.Tool | Qt.WindowType.WindowStaysOnTopHint)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self._build_ui()
        self._populate()

    def _build_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        self._search = QLineEdit()
        self._search.setPlaceholderText("Search applications...")
        self._search.setFixedHeight(40)
        self._search.setStyleSheet("background: rgba(255,255,255,0.9); color: #000000; border-radius: 20px; padding: 0 20px; font-size: 16px;")
        self._search.textChanged.connect(self._filter)
        layout.addWidget(self._search)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setStyleSheet("background: transparent; border: none;")
        self._grid_widget = QWidget()
        self._grid_widget.setStyleSheet("background: transparent;")
        self._grid = QGridLayout(self._grid_widget)
        self._grid.setSpacing(16)
        scroll.setWidget(self._grid_widget)
        layout.addWidget(scroll, stretch=1)

    def _populate(self, apps=None) -> None:
        if apps is None:
            apps = self.app_discovery.apps()
        # Clear grid
        while self._grid.count():
            child = self._grid.takeAt(0)
            if child.widget():
                child.widget().deleteLater()
        cols = 6
        for i, app in enumerate(apps):
            from PySide6.QtWidgets import QPushButton
            btn = QPushButton(app.name)
            btn.setFixedSize(96, 116)
            btn.setStyleSheet("""
                QPushButton { background: rgba(255,255,255,0.1); color: #FFFFFF; border-radius: 16px; text-align: center; padding-top: 64px; font-size: 12px; }
                QPushButton:hover { background: rgba(255,255,255,0.25); }
            """)
            pm = app.icon.pixmap(48, 48) if not app.icon.isNull() else None
            if pm:
                btn.setIcon(pm)
                btn.setIconSize(pm.size())
            btn.clicked.connect(lambda checked, a=app: self._launch(a))
            row, col = divmod(i, cols)
            self._grid.addWidget(btn, row, col)

    def _filter(self, text: str) -> None:
        text = text.lower()
        apps = [a for a in self.app_discovery.apps() if text in a.name.lower()] if text else self.app_discovery.apps()
        self._populate(apps)

    def _launch(self, app) -> None:
        self.app_discovery.launch(app)
        self.close()

    def show_launchpad(self) -> None:
        self.showFullScreen()
        self.raise_()
        self.activateWindow()


class LaunchpadManager:
    """Manages the launchpad."""

    def __init__(self, app_discovery: AppDiscovery) -> None:
        self.app_discovery = app_discovery
        self._window: LaunchpadWindow | None = None

    def open(self) -> None:
        if self._window is None:
            self._window = LaunchpadWindow(self.app_discovery)
        self._window.show_launchpad()

    def close(self) -> None:
        if self._window:
            self._window.close()
