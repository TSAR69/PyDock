"""Widget configuration for PyDock.

Widget visibility, positions, sizes, ordering, appearance, persistence.
"""

from __future__ import annotations

import logging

from PySide6.QtCore import QObject

logger = logging.getLogger("pydock.widget_cfg")


class WidgetConfig(QObject):
    """Widget configuration backed by the central ConfigManager."""

    def __init__(self, config) -> None:
        super().__init__()
        self.config = config

    def visible(self, widget_name: str) -> bool:
        return self.config.get(f"widgets.{widget_name}.visible", True)

    def set_visible(self, widget_name: str, visible: bool) -> None:
        self.config.set(f"widgets.{widget_name}.visible", bool(visible))

    def position(self, widget_name: str) -> dict:
        return self.config.get(f"widgets.{widget_name}", {"x": 50, "y": 50, "size": 200})

    def set_position(self, widget_name: str, x: int, y: int, size: int = 200) -> None:
        self.config.set(f"widgets.{widget_name}.x", x)
        self.config.set(f"widgets.{widget_name}.y", y)
        self.config.set(f"widgets.{widget_name}.size", size)

    def all_widgets(self) -> dict:
        return self.config.get("widgets", {})
