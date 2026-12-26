"""Flyout framework for PyDock.

Shared base class for translucent glass flyouts with open/close animations,
click-outside dismissal, keyboard navigation, and intelligent positioning.
"""

from __future__ import annotations

import logging
from typing import Optional

from PySide6.QtCore import QEasingCurve, QObject, QPoint, QPropertyAnimation, QRect, Qt
from PySide6.QtGui import QColor, QPainter
from PySide6.QtWidgets import QWidget

from .config import ConfigManager
from .gfx import draw_glass_surface, draw_shadow, ease_cosine

logger = logging.getLogger("pydock.flyout")


class Flyout(QWidget):
    """Base class for all flyouts."""

    def __init__(self, config: ConfigManager, trigger_pos: QPoint, parent=None) -> None:
        super().__init__(parent)
        self.config = config
        self._trigger_pos = trigger_pos
        self._visible = False
        self._width = 320
        self._height = 400
        self._radius = 16.0
        self._setup_window()
        self._anim = QPropertyAnimation(self, b"geometry", self)
        self._anim.setDuration(config.get("animations.flyout_open_duration", 200))
        self._anim.setEasingCurve(QEasingCurve.Type.OutCubic)

    def _setup_window(self) -> None:
        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.Tool
            | Qt.WindowType.WindowStaysOnTopHint
            | Qt.WindowType.NoDropShadowWindowHint
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating, True)
        self.setMouseTracking(True)

    def show_flyout(self) -> None:
        """Animate the flyout open at an intelligent position."""
        self._position()
        target = self.geometry()
        start = QRect(target)
        start.moveCenter(self._trigger_pos)
        start.setWidth(0)
        self.setGeometry(start)
        self.show()
        self.raise_()
        self.activateWindow()
        self._anim.setStartValue(start)
        self._anim.setEndValue(target)
        self._anim.start()
        self._visible = True

    def close_flyout(self) -> None:
        """Animate the flyout closed."""
        target = QRect(self.geometry())
        target.setWidth(0)
        target.moveCenter(self._trigger_pos)
        self._anim.setStartValue(self.geometry())
        self._anim.setEndValue(target)
        self._anim.finished.connect(self.hide)
        self._anim.start()
        self._visible = False

    def _position(self) -> None:
        """Position flyout intelligently relative to trigger, staying on screen."""
        from PySide6.QtGui import QGuiApplication

        screen = QGuiApplication.screenAt(self._trigger_pos)
        if screen is None:
            screen = QGuiApplication.primaryScreen()
        geo = screen.geometry()

        x = self._trigger_pos.x() - self._width // 2
        y = self._trigger_pos.y() - self._height - 12

        if x < geo.x():
            x = geo.x() + 12
        if x + self._width > geo.x() + geo.width():
            x = geo.x() + geo.width() - self._width - 12
        if y < geo.y():
            y = self._trigger_pos.y() + 12

        self.setGeometry(x, y, self._width, self._height)

    def paintEvent(self, event) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        rect = self.rect()
        draw_shadow(painter, rect, self._radius)
        glass = QColor(30, 30, 35, int(230 * self.config.get("menubar.transparency", 0.9)))
        draw_glass_surface(painter, rect, self._radius, glass)

    def sizeHint(self):
        from PySide6.QtCore import QSize
        return QSize(self._width, self._height)

    def mousePressEvent(self, event) -> None:
        # Click outside child content closes flyout; subclasses override
        self.close_flyout()
        event.accept()

    def is_visible(self) -> bool:
        return self._visible


class FlyoutManager(QObject):
    """Manages flyout lifecycle and ensures only one flyout is open at a time."""

    def __init__(self, config: ConfigManager) -> None:
        super().__init__()
        self.config = config
        self._current: Optional[Flyout] = None

    def open(self, flyout: Flyout) -> None:
        self.close_current()
        self._current = flyout
        flyout.show_flyout()

    def close_current(self) -> None:
        if self._current is not None and self._current.is_visible():
            self._current.close_flyout()
        self._current = None

    def is_open(self) -> bool:
        return self._current is not None and self._current.is_visible()
