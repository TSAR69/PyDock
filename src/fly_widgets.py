"""Widgets flyout for PyDock - widget configuration and controls."""

from __future__ import annotations

import logging

from PySide6.QtWidgets import QVBoxLayout, QLabel, QCheckBox, QWidget

from .config import ConfigManager
from .flyout import Flyout

logger = logging.getLogger("pydock.fly_widgets")


class FlyWidgets(Flyout):
    """Widget configuration flyout."""

    def __init__(self, config: ConfigManager, trigger_pos, parent=None) -> None:
        super().__init__(config, trigger_pos, parent)
        self._width = 300
        self._height = 400
        self._build_ui()

    def _build_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 16, 16, 16)
        layout.setSpacing(10)

        title = QLabel("Widgets")
        f = title.font()
        f.setPointSizeF(16)
        f.setBold(True)
        title.setFont(f)
        title.setStyleSheet("color: #FFFFFF;")
        layout.addWidget(title)

        for wname in ("clock", "date", "battery", "system"):
            cb = QCheckBox(f"{wname.capitalize()}")
            cb.setChecked(self.config.get(f"widgets.{wname}.visible", True))
            cb.stateChanged.connect(lambda s, n=wname: self.config.set(f"widgets.{n}.visible", bool(s)))
            cb.setStyleSheet("color: #FFFFFF;")
            layout.addWidget(cb)

        layout.addStretch()
