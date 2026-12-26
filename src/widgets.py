"""Desktop widgets for PyDock.

Analog clock, date, battery ring, and CPU/RAM/disk metrics widgets.
Translucent glass surfaces that sit behind normal application windows.
"""

from __future__ import annotations

import logging
import math
from datetime import datetime

from PySide6.QtCore import QTimer, Qt
from PySide6.QtGui import QColor, QFont, QPainter, QPen
from PySide6.QtWidgets import QWidget

from .config import ConfigManager
from .widget_data import WidgetDataManager

logger = logging.getLogger("pydock.widgets")


class BaseWidget(QWidget):
    """Base desktop widget with glass background."""

    def __init__(self, config: ConfigManager, widget_name: str, parent=None) -> None:
        super().__init__(parent)
        self.config = config
        self.widget_name = widget_name
        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.Tool
            | Qt.WindowType.WindowStaysOnBottomHint
            | Qt.WindowType.NoDropShadowWindowHint
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating, True)
        self._visible = config.get(f"widgets.{widget_name}.visible", True)
        self.setVisible(self._visible)
        self._size = config.get(f"widgets.{widget_name}.size", 200)
        self.resize(self._size, self._size)
        pos = config.get(f"widgets.{widget_name}", {})
        self.move(pos.get("x", 50), pos.get("y", 50))

    def paintEvent(self, event) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        rect = self.rect()
        from .gfx import draw_glass_surface, draw_shadow
        draw_shadow(painter, rect, 16.0)
        draw_glass_surface(painter, rect, 16.0, QColor(30, 30, 35, 180))


class ClockWidget(BaseWidget):
    """Analog clock widget."""

    def __init__(self, config: ConfigManager, parent=None) -> None:
        super().__init__(config, "clock", parent)
        self._timer = QTimer(self)
        self._timer.timeout.connect(self.update)
        self._timer.start(1000)

    def paintEvent(self, event) -> None:
        super().paintEvent(event)
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        rect = self.rect()
        center = rect.center()
        radius = min(rect.width(), rect.height()) * 0.38
        now = datetime.now()
        painter.setPen(QPen(QColor(255, 255, 255, 220), 3))
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor(255, 255, 255, 220))
        # Hour hand
        painter.save()
        painter.translate(center)
        hour_angle = (now.hour % 12 + now.minute / 60.0) * 30
        painter.rotate(hour_angle)
        painter.drawRect(-3, -radius * 0.5, 6, radius * 0.5)
        painter.restore()
        # Minute hand
        painter.save()
        painter.translate(center)
        minute_angle = now.minute * 6
        painter.rotate(minute_angle)
        painter.setBrush(QColor(255, 255, 255, 200))
        painter.drawRect(-2, -radius * 0.75, 4, radius * 0.75)
        painter.restore()

    def mousePressEvent(self, event) -> None:
        from .fly_cal import FlyCal
        from .flyout import Flyout
        self.close()


class DateWidget(BaseWidget):
    """Date widget."""

    def __init__(self, config: ConfigManager, parent=None) -> None:
        super().__init__(config, "date", parent)
        self._timer = QTimer(self)
        self._timer.timeout.connect(self.update)
        self._timer.start(1000)

    def paintEvent(self, event) -> None:
        super().paintEvent(event)
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        painter.setPen(QColor(255, 255, 255))
        font = QFont()
        font.setPointSizeF(16)
        font.setBold(True)
        painter.setFont(font)
        now = datetime.now()
        text = now.strftime("%A, %B %d")
        painter.drawText(self.rect(), Qt.AlignmentFlag.AlignCenter, text)

    def mousePressEvent(self, event) -> None:
        self.close()


class BatteryWidget(BaseWidget):
    """Battery ring widget."""

    def __init__(self, config: ConfigManager, power=None, parent=None) -> None:
        super().__init__(config, "battery", parent)
        self.power = power
        self._timer = QTimer(self)
        self._timer.timeout.connect(self.update)
        self._timer.start(5000)

    def paintEvent(self, event) -> None:
        super().paintEvent(event)
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        rect = self.rect()
        center = rect.center()
        radius = min(rect.width(), rect.height()) * 0.38
        pct = 50
        charging = False
        if self.power:
            info = self.power.current_battery()
            pct = info.percentage or 50
            charging = info.charging
        color = QColor(34, 197, 94) if charging else QColor(255, 255, 255)
        painter.setPen(QPen(color, 6))
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(color)
        # Draw arc
        span = int(360 * pct / 100) * 16
        painter.drawArc(
            int(center.x() - radius), int(center.y() - radius),
            int(radius * 2), int(radius * 2),
            90 * 16, -span
        )
        painter.setPen(QColor(255, 255, 255))
        font = QFont()
        font.setPointSizeF(14)
        font.setBold(True)
        painter.setFont(font)
        painter.drawText(self.rect(), Qt.AlignmentFlag.AlignCenter, f"{pct}%")


class SystemWidget(BaseWidget):
    """CPU/RAM/disk metrics widget."""

    def __init__(self, config: ConfigManager, widget_data=None, parent=None) -> None:
        super().__init__(config, "system", parent)
        self.widget_data = widget_data
        self._timer = QTimer(self)
        self._timer.timeout.connect(self.update)
        self._timer.start(2000)

    def paintEvent(self, event) -> None:
        super().paintEvent(event)
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        painter.setPen(QColor(255, 255, 255))
        font = QFont()
        font.setPointSizeF(12)
        painter.setFont(font)
        lines = ["CPU: --%", "RAM: --%", "Disk: --%"]
        if self.widget_data:
            data = self.widget_data.current()
            lines = [f"CPU: {data.get('cpu', '--')}%", f"RAM: {data.get('ram', '--')}%", f"Disk: {data.get('disk', '--')}%"]
        painter.drawText(self.rect(), Qt.AlignmentFlag.AlignCenter, "\n".join(lines))


class WidgetManager:
    """Manages desktop widgets."""

    def __init__(self, config: ConfigManager, widget_data=None, power=None) -> None:
        self.config = config
        self.widget_data = widget_data
        self.power = power
        self._widgets: dict[str, BaseWidget] = {}

    def create_clock(self) -> ClockWidget:
        w = ClockWidget(self.config)
        self._widgets["clock"] = w
        return w

    def create_date(self) -> DateWidget:
        w = DateWidget(self.config)
        self._widgets["date"] = w
        return w

    def create_battery(self) -> BatteryWidget:
        w = BatteryWidget(self.config, self.power)
        self._widgets["battery"] = w
        return w

    def create_system(self) -> SystemWidget:
        w = SystemWidget(self.config, self.widget_data)
        self._widgets["system"] = w
        return w

    def show_all(self) -> None:
        for w in self._widgets.values():
            w.show()

    def hide_all(self) -> None:
        for w in self._widgets.values():
            w.hide()
