"""Battery flyout for PyDock."""

from __future__ import annotations

import logging

from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QFont, QPainter, QPen
from PySide6.QtWidgets import QVBoxLayout, QLabel, QWidget

from .config import ConfigManager
from .flyout import Flyout
from .power import PowerManager

logger = logging.getLogger("pydock.fly_battery")


class FlyBattery(Flyout):
    """Battery information flyout."""

    def __init__(self, config: ConfigManager, power: PowerManager, trigger_pos, parent=None) -> None:
        super().__init__(config, trigger_pos, parent)
        self.power = power
        self._width = 300
        self._height = 320
        self._label = QLabel("Battery")
        self._pct = QLabel("--")
        self._state = QLabel("--")
        self._time = QLabel("--")
        self._build_ui()
        power.battery_changed.connect(self._on_battery)

    def _build_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(12)

        title = QLabel("Battery")
        f = title.font()
        f.setPointSizeF(16)
        f.setBold(True)
        title.setFont(f)
        title.setStyleSheet("color: #FFFFFF;")
        layout.addWidget(title)

        self._pct.setAlignment(Qt.AlignmentFlag.AlignCenter)
        f2 = self._pct.font()
        f2.setPointSizeF(40)
        f2.setBold(True)
        self._pct.setFont(f2)
        self._pct.setStyleSheet("color: #FFFFFF;")
        layout.addWidget(self._pct)

        self._state.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._state.setStyleSheet("color: #AAAAAA;")
        layout.addWidget(self._state)

        self._time.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._time.setStyleSheet("color: #AAAAAA;")
        layout.addWidget(self._time)

        layout.addStretch()

    def _on_battery(self, info) -> None:
        pct = info.percentage if info.percentage is not None else 0
        self._pct.setText(f"{pct}%")
        if info.charging:
            self._state.setText("Charging")
            self._pct.setStyleSheet("color: #34C759;")
        elif info.ac_online:
            self._state.setText("Plugged in")
        else:
            self._state.setText("Discharging")
            self._pct.setStyleSheet("color: #FFFFFF;")
        if info.remaining_seconds is not None:
            h = info.remaining_seconds // 3600
            m = (info.remaining_seconds % 3600) // 60
            self._time.setText(f"{h}h {m}m remaining")
        else:
            self._time.setText("")
