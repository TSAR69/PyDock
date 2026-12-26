"""Settings flyout for PyDock.

Application settings interface with sections: General, Dock, Menu Bar,
Appearance, Animations, Widgets, Applications, System, Language, Updates, About.
"""

from __future__ import annotations

import logging

from PySide6.QtCore import Qt
from PySide6.QtGui import QFont
from PySide6.QtWidgets import (
    QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QWidget,
    QCheckBox, QComboBox, QSlider, QListWidget, QListWidgetItem,
    QScrollArea,
)

from .config import ConfigManager
from .flyout import Flyout
from .i18n import set_language, get_i18n

logger = logging.getLogger("pydock.fly_settings")


class FlySettings(Flyout):
    """Application settings flyout."""

    def __init__(self, config: ConfigManager, trigger_pos, parent=None) -> None:
        super().__init__(config, trigger_pos, parent)
        self._width = 420
        self._height = 600
        self._build_ui()

    def _build_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 16, 16, 16)
        layout.setSpacing(10)

        title = QLabel("Settings")
        f = title.font()
        f.setPointSizeF(16)
        f.setBold(True)
        title.setFont(f)
        title.setStyleSheet("color: #FFFFFF;")
        layout.addWidget(title)

        from PySide6.QtWidgets import QScrollArea
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setStyleSheet("background: transparent; border: none;")
        content = QWidget()
        content.setStyleSheet("background: transparent;")
        clayout = QVBoxLayout(content)
        clayout.setSpacing(16)

        sections = [
            ("General", self._general_section),
            ("Dock", self._dock_section),
            ("Menu Bar", self._menubar_section),
            ("Appearance", self._appearance_section),
            ("Animations", self._animations_section),
            ("Widgets", self._widgets_section),
            ("Applications", self._applications_section),
            ("System", self._system_section),
            ("Language", self._language_section),
            ("Updates", self._updates_section),
            ("About", self._about_section),
        ]
        for label, builder in sections:
            lb = QLabel(label)
            f2 = lb.font()
            f2.setPointSizeF(12)
            f2.setBold(True)
            lb.setFont(f2)
            lb.setStyleSheet("color: #AAAAAA;")
            clayout.addWidget(lb)
            builder(clayout)

        clayout.addStretch()
        scroll.setWidget(content)
        layout.addWidget(scroll, stretch=1)

    def _general_section(self, layout):
        cb = QCheckBox("Start on boot")
        cb.setChecked(self.config.get("system.start_on_boot", False))
        cb.stateChanged.connect(lambda s: self.config.set("system.start_on_boot", bool(s)))
        cb.setStyleSheet("color: #FFFFFF;")
        layout.addWidget(cb)

    def _dock_section(self, layout):
        pos = QComboBox()
        pos.addItems(["Bottom", "Left", "Right"])
        pos.setCurrentText(self.config.get("dock.position", "bottom").capitalize())
        pos.currentTextChanged.connect(lambda t: self.config.set("dock.position", t.lower()))
        pos.setStyleSheet("color: #FFFFFF;")
        layout.addWidget(pos)

        auto = QCheckBox("Auto-hide")
        auto.setChecked(self.config.get("dock.auto_hide", False))
        auto.stateChanged.connect(lambda s: self.config.set("dock.auto_hide", bool(s)))
        auto.setStyleSheet("color: #FFFFFF;")
        layout.addWidget(auto)

        size = QSlider(Qt.Orientation.Horizontal)
        size.setRange(32, 128)
        size.setValue(self.config.get("dock.icon_size", 64))
        size.valueChanged.connect(lambda v: self.config.set("dock.icon_size", v))
        size.setStyleSheet("color: #FFFFFF;")
        layout.addWidget(size)

    def _menubar_section(self, layout):
        vis = QCheckBox("Show menu bar")
        vis.setChecked(self.config.get("menubar.visible", True))
        vis.stateChanged.connect(lambda s: self.config.set("menubar.visible", bool(s)))
        vis.setStyleSheet("color: #FFFFFF;")
        layout.addWidget(vis)

    def _appearance_section(self, layout):
        theme = QComboBox()
        theme.addItems(["Glass", "Dark", "Light"])
        theme.setStyleSheet("color: #FFFFFF;")
        layout.addWidget(theme)

    def _animations_section(self, layout):
        anim = QCheckBox("Enable animations")
        anim.setChecked(self.config.get("animations.enabled", True))
        anim.stateChanged.connect(lambda s: self.config.set("animations.enabled", bool(s)))
        anim.setStyleSheet("color: #FFFFFF;")
        layout.addWidget(anim)

        reduce = QCheckBox("Reduce motion")
        reduce.setChecked(self.config.get("appearance.reduce_motion", False))
        reduce.stateChanged.connect(lambda s: self.config.set("appearance.reduce_motion", bool(s)))
        reduce.setStyleSheet("color: #FFFFFF;")
        layout.addWidget(reduce)

    def _widgets_section(self, layout):
        for wname in ("clock", "date", "battery", "system"):
            cb = QCheckBox(f"{wname.capitalize()} widget")
            cb.setChecked(self.config.get(f"widgets.{wname}.visible", True))
            cb.stateChanged.connect(lambda s, n=wname: self.config.set(f"widgets.{n}.visible", bool(s)))
            cb.setStyleSheet("color: #FFFFFF;")
            layout.addWidget(cb)

    def _applications_section(self, layout):
        lb = QLabel("Application management handled via dock context menus.")
        lb.setStyleSheet("color: #AAAAAA;")
        layout.addWidget(lb)

    def _system_section(self, layout):
        lb = QLabel("System settings handled via Control Center.")
        lb.setStyleSheet("color: #AAAAAA;")
        layout.addWidget(lb)

    def _language_section(self, layout):
        lang = QComboBox()
        lang.addItems(["English", "Indonesian", "Simplified Chinese"])
        lang.setCurrentText(get_i18n().language)
        lang.currentTextChanged.connect(self._change_language)
        lang.setStyleSheet("color: #FFFFFF;")
        layout.addWidget(lang)

    def _change_language(self, text: str) -> None:
        mapping = {"English": "en", "Indonesian": "id", "Simplified Chinese": "zh_CN"}
        code = mapping.get(text, "en")
        set_language(code)
        self.config.set("language", code)

    def _updates_section(self, layout):
        cb = QCheckBox("Check for updates")
        cb.setChecked(self.config.get("updates.enabled", True))
        cb.stateChanged.connect(lambda s: self.config.set("updates.enabled", bool(s)))
        cb.setStyleSheet("color: #FFFFFF;")
        layout.addWidget(cb)

    def _about_section(self, layout):
        lb = QLabel("PyDock v1.0.0")
        lb.setStyleSheet("color: #FFFFFF;")
        layout.addWidget(lb)
        lb2 = QLabel("macOS-style dock for Windows 11")
        lb2.setStyleSheet("color: #AAAAAA;")
        layout.addWidget(lb2)
