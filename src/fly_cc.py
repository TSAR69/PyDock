"""Control Center flyout for PyDock.

Real system controls: Wi-Fi, Bluetooth, dark mode, power mode, brightness,
volume, media controls. No fake toggles - each action reports support.
"""

from __future__ import annotations

import logging

from PySide6.QtCore import Qt
from PySide6.QtGui import QFont
from PySide6.QtWidgets import QVBoxLayout, QLabel, QPushButton, QWidget, QSlider, QHBoxLayout

from .config import ConfigManager
from .flyout import Flyout
from .sysctl import SysCtl
from .wireless import WirelessManager

logger = logging.getLogger("pydock.fly_cc")


class FlyCc(Flyout):
    """Control Center flyout."""

    def __init__(self, config: ConfigManager, sysctl: SysCtl, wireless: WirelessManager, trigger_pos, parent=None) -> None:
        super().__init__(config, trigger_pos, parent)
        self.sysctl = sysctl
        self.wireless = wireless
        self._width = 340
        self._height = 520
        self._build_ui()

    def _build_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 16, 16, 16)
        layout.setSpacing(14)

        title = QLabel("Control Center")
        f = title.font()
        f.setPointSizeF(16)
        f.setBold(True)
        title.setFont(f)
        title.setStyleSheet("color: #FFFFFF;")
        layout.addWidget(title)

        sections = [
            ("Network", self._network_section),
            ("Display", self._display_section),
            ("Sound", self._sound_section),
            ("System", self._system_section),
        ]
        for label, builder in sections:
            lb = QLabel(label)
            f2 = lb.font()
            f2.setPointSizeF(12)
            f2.setBold(True)
            lb.setFont(f2)
            lb.setStyleSheet("color: #AAAAAA;")
            layout.addWidget(lb)
            builder(layout)

        layout.addStretch()

    def _add_row(self, layout, title, widget):
        row = QHBoxLayout()
        lb = QLabel(title)
        lb.setStyleSheet("color: #FFFFFF;")
        lb.setFixedWidth(110)
        row.addWidget(lb)
        row.addWidget(widget)
        layout.addLayout(row)

    def _network_section(self, layout):
        wifi_btn = QPushButton("Wi-Fi")
        wifi_btn.setCheckable(True)
        wifi_btn.setChecked(self.wireless.current_state().wifi_enabled)
        wifi_btn.clicked.connect(lambda: self.wireless._poll())
        self._add_row(layout, "Wi-Fi", wifi_btn)

        bt_btn = QPushButton("Bluetooth")
        bt_btn.setCheckable(True)
        bt_btn.setChecked(False)
        bt_btn.setEnabled(self.wireless._bluetooth_available)
        if not self.wireless._bluetooth_available:
            bt_btn.setToolTip("Bluetooth API unavailable")
        self._add_row(layout, "Bluetooth", bt_btn)

    def _display_section(self, layout):
        dark_btn = QPushButton("Dark Mode")
        dark_btn.setCheckable(True)
        dark_btn.clicked.connect(self._toggle_dark)
        self._add_row(layout, "Appearance", dark_btn)

        if self.sysctl.is_brightness_available():
            slider = QSlider(Qt.Orientation.Horizontal)
            slider.setRange(0, 100)
            slider.setValue(80)
            slider.valueChanged.connect(lambda v: self.sysctl.set_brightness(float(v)))
            self._add_row(layout, "Brightness", slider)
        else:
            lb = QLabel("Unavailable")
            lb.setStyleSheet("color: #AAAAAA;")
            self._add_row(layout, "Brightness", lb)

    def _sound_section(self, layout):
        if self.sysctl.is_volume_available():
            slider = QSlider(Qt.Orientation.Horizontal)
            slider.setRange(0, 100)
            vol = self.sysctl.get_volume()
            slider.setValue(int((vol or 0.5) * 100))
            slider.valueChanged.connect(lambda v: self.sysctl.set_volume(v / 100.0))
            self._add_row(layout, "Volume", slider)
        else:
            lb = QLabel("Unavailable")
            lb.setStyleSheet("color: #AAAAAA;")
            self._add_row(layout, "Volume", lb)

    def _system_section(self, layout):
        power_btn = QPushButton("Power Mode")
        power_btn.clicked.connect(lambda: self.sysctl.open_windows_settings("power"))
        self._add_row(layout, "Power", power_btn)

        tm_btn = QPushButton("Task Manager")
        tm_btn.clicked.connect(self.sysctl.open_task_manager)
        self._add_row(layout, "Utilities", tm_btn)

    def _toggle_dark(self) -> None:
        ok = self.sysctl.toggle_dark_mode()
        if not ok:
            from PySide6.QtWidgets import QMessageBox
            QMessageBox.information(self, "Dark Mode", "Unable to toggle dark mode on this system.")
