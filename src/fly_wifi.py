"""Wi-Fi flyout for PyDock."""

from __future__ import annotations

import logging

from PySide6.QtCore import Qt
from PySide6.QtGui import QFont
from PySide6.QtWidgets import QVBoxLayout, QLabel, QPushButton, QWidget

from .config import ConfigManager
from .flyout import Flyout
from .wireless import WirelessManager

logger = logging.getLogger("pydock.fly_wifi")


class FlyWifi(Flyout):
    """Wi-Fi network flyout."""

    def __init__(self, config: ConfigManager, wireless: WirelessManager, trigger_pos, parent=None) -> None:
        super().__init__(config, trigger_pos, parent)
        self.wireless = wireless
        self._width = 320
        self._height = 400
        self._list_widget = QWidget()
        self._build_ui()
        wireless.state_changed.connect(self._on_state)

    def _build_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 16, 16, 16)
        layout.setSpacing(10)

        title = QLabel("Wi-Fi")
        f = title.font()
        f.setPointSizeF(16)
        f.setBold(True)
        title.setFont(f)
        title.setStyleSheet("color: #FFFFFF;")
        layout.addWidget(title)

        self._status = QLabel("Checking...")
        self._status.setStyleSheet("color: #AAAAAA;")
        layout.addWidget(self._status)

        from PySide6.QtWidgets import QScrollArea
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setStyleSheet("background: transparent; border: none;")
        self._list_widget = QWidget()
        self._list_layout = QVBoxLayout(self._list_widget)
        self._list_layout.setSpacing(6)
        scroll.setWidget(self._list_widget)
        layout.addWidget(scroll, stretch=1)

        btn_refresh = QPushButton("Refresh")
        btn_refresh.clicked.connect(self.wireless._poll)
        layout.addWidget(btn_refresh)

    def _on_state(self, state) -> None:
        # Clear list
        while self._list_layout.count():
            child = self._list_layout.takeAt(0)
            if child.widget():
                child.widget().deleteLater()

        if state.wifi_connected and state.connected_network:
            self._status.setText(f"Connected to {state.connected_network.ssid}")
            self._status.setStyleSheet("color: #34C759;")
        elif state.wifi_enabled:
            self._status.setText("Disconnected")
            self._status.setStyleSheet("color: #FFFFFF;")
        else:
            self._status.setText("Wi-Fi Off")
            self._status.setStyleSheet("color: #AAAAAA;")

        for net in state.available_networks:
            row = QPushButton()
            row.setFlat(True)
            mark = "● " if net.connected else ""
            row.setText(f"{mark}{net.ssid}  ({net.signal_strength}%)")
            row.setStyleSheet("text-align: left; color: #FFFFFF; padding: 6px;")
            row.setFixedHeight(32)
            self._list_layout.addWidget(row)

        self._list_layout.addStretch()
