"""Menu bar for PyDock.

macOS-style menu bar at the top of the desktop: application logo, active
application name, standard menus, and right-section system indicators.
"""

from __future__ import annotations

import logging

from PySide6.QtCore import QTimer, Qt
from PySide6.QtGui import QFont
from PySide6.QtWidgets import QLabel, QMenu, QVBoxLayout, QWidget

from .config import ConfigManager
from .display import DisplayManager
from .i18n import t
from .shell import get_foreground_window

logger = logging.getLogger("pydock.menubar")


class MenuBarWindow(QWidget):
    """Floating transparent menu bar window."""

    def __init__(self, config: ConfigManager, display: DisplayManager) -> None:
        super().__init__()
        self.config = config
        self.display = display
        self._active_app = QLabel("PyDock")
        self._clock = QLabel()
        self._setup_window()
        self._build_ui()
        self._timer = QTimer(self)
        self._timer.timeout.connect(self._tick)
        self._timer.start(1000)
        self._tick()

    def _setup_window(self) -> None:
        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.Tool
            | Qt.WindowType.WindowStaysOnTopHint
            | Qt.WindowType.NoDropShadowWindowHint
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating, True)

    def _build_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        self._active_app.setStyleSheet("color: #FFFFFF; font-weight: bold; font-size: 13px;")
        self._active_app.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
        layout.addWidget(self._active_app)

        self._clock.setStyleSheet("color: #FFFFFF; font-size: 13px;")
        self._clock.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        layout.addWidget(self._clock)

    def _tick(self) -> None:
        from datetime import datetime
        fmt = "%I:%M %p" if self.config.get("menubar.clock_format", "12h") == "12h" else "%H:%M"
        if self.config.get("menubar.show_seconds", False):
            fmt += ":%S"
        self._clock.setText(datetime.now().strftime(fmt))

    def set_active_app(self, name: str) -> None:
        self._active_app.setText(name)

    def sizeHint(self):
        from PySide6.QtCore import QSize
        return QSize(self.display.available_geometry(0).width(), 32)


class MenuBarManager:
    """Manages the menu bar and active application tracking."""

    def __init__(self, config: ConfigManager, display: DisplayManager) -> None:
        self.config = config
        self.display = display
        self._window: MenuBarWindow | None = None
        self._timer = None

    def create_window(self) -> MenuBarWindow:
        if self._window is None:
            self._window = MenuBarWindow(self.config, self.display)
        return self._window

    def window(self) -> MenuBarWindow | None:
        return self._window

    def update_active_app(self) -> None:
        from PySide6.QtWidgets import QApplication
        if not QApplication.instance():
            return
        win = get_foreground_window()
        name = win.title if win else "PyDock"
        if self._window:
            self._window.set_active_app(name)
