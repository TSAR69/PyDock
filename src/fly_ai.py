"""AI usage flyout for PyDock - local AI usage information and statistics."""

from __future__ import annotations

import logging

from PySide6.QtWidgets import QVBoxLayout, QLabel, QWidget

from .config import ConfigManager
from .flyout import Flyout

logger = logging.getLogger("pydock.fly_ai")


class FlyAi(Flyout):
    """AI usage information flyout."""

    def __init__(self, config: ConfigManager, trigger_pos, parent=None) -> None:
        super().__init__(config, trigger_pos, parent)
        self._width = 300
        self._height = 300
        self._build_ui()

    def _build_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 16, 16, 16)
        layout.setSpacing(10)

        title = QLabel("AI Usage")
        f = title.font()
        f.setPointSizeF(16)
        f.setBold(True)
        title.setFont(f)
        title.setStyleSheet("color: #FFFFFF;")
        layout.addWidget(title)

        lb = QLabel("Local AI usage monitoring is optional and reads only local session logs.")
        lb.setStyleSheet("color: #AAAAAA;")
        lb.setWordWrap(True)
        layout.addWidget(lb)

        self._stats = QLabel("No local AI sessions detected.")
        self._stats.setStyleSheet("color: #FFFFFF;")
        layout.addWidget(self._stats)

        layout.addStretch()
