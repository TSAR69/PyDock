"""Context menus for PyDock."""

from __future__ import annotations

import logging

from PySide6.QtCore import Qt
from PySide6.QtGui import QAction, QFont
from PySide6.QtWidgets import QMenu

from .config import ConfigManager
from .i18n import t

logger = logging.getLogger("pydock.menu")


class MenuBuilder:
    """Builds consistent context menus."""

    def __init__(self, config: ConfigManager) -> None:
        self.config = config

    def dock_context_menu(self, app_name: str, actions: dict[str, callable], parent=None) -> QMenu:
        """Build a dock item context menu with only applicable actions."""
        menu = QMenu(parent)
        menu.setStyleSheet("""
            QMenu { background: rgba(40,40,45,230); color: #FFFFFF; border: 1px solid rgba(255,255,255,80); border-radius: 8px; padding: 6px; }
            QMenu::item { padding: 8px 20px; border-radius: 4px; }
            QMenu::item:selected { background: rgba(0,122,255,160); }
            QMenu::separator { height: 1px; background: rgba(255,255,255,40); margin: 4px 0; }
        """)

        if actions.get("open"):
            act = QAction(t("dock.open"), parent)
            act.triggered.connect(actions["open"])
            menu.addAction(act)
        if actions.get("new_window"):
            act = QAction(t("dock.new_window"), parent)
            act.triggered.connect(actions["new_window"])
            menu.addAction(act)
        if actions.get("show_all"):
            act = QAction(t("dock.show_all"), parent)
            act.triggered.connect(actions["show_all"])
            menu.addAction(act)
        if actions.get("minimize_all"):
            act = QAction(t("dock.minimize_all"), parent)
            act.triggered.connect(actions["minimize_all"])
            menu.addAction(act)
        if actions.get("close_all"):
            act = QAction(t("dock.close_all"), parent)
            act.triggered.connect(actions["close_all"])
            menu.addAction(act)
        menu.addSeparator()
        if actions.get("keep"):
            act = QAction(t("dock.keep_in_dock"), parent)
            act.triggered.connect(actions["keep"])
            menu.addAction(act)
        if actions.get("remove"):
            act = QAction(t("dock.remove_from_dock"), parent)
            act.triggered.connect(actions["remove"])
            menu.addAction(act)
        menu.addSeparator()
        if actions.get("show_in_explorer"):
            act = QAction(t("dock.show_in_explorer"), parent)
            act.triggered.connect(actions["show_in_explorer"])
            menu.addAction(act)
        if actions.get("change_icon"):
            act = QAction(t("dock.change_icon"), parent)
            act.triggered.connect(actions["change_icon"])
            menu.addAction(act)
        menu.addSeparator()
        if actions.get("quit"):
            act = QAction(t("dock.quit"), parent)
            act.triggered.connect(actions["quit"])
            menu.addAction(act)
        return menu
