"""The dock - PyDock's primary component.

A floating macOS-style dock with magnification, application launching,
window association, drag-and-drop reordering, context menus, recent apps,
Downloads stack, and Trash.
"""

from __future__ import annotations

import logging
import os
import threading
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable, Optional

try:  # winshell is optional
    import winshell  # type: ignore
except Exception:  # pragma: no cover - graceful degradation
    winshell = None  # type: ignore
from PySide6.QtCore import (
    QEasingCurve,
    QPropertyAnimation,
    QRect,
    QSize,
    Qt,
    QTimer,
    QPropertyAnimation,
    Signal,
    QObject,
    QPoint,
    QPointF,
)
from PySide6.QtGui import QColor, QEnterEvent, QIcon, QPainter, QPixmap
from PySide6.QtWidgets import QApplication, QWidget

from .apps import AppDiscovery, AppEntry
from .badges import BadgeManager
from .config import ConfigManager
from .display import DisplayManager, MonitorInfo
from .dropfiles import DropFileHandler
from .gfx import (
    draw_glass_surface,
    draw_shadow,
    ease_cosine,
    interpolate,
    squircle_path,
)
from .shell import (
    activate_window,
    get_all_windows,
    get_windows_for_app,
    get_window_icon,
    minimize_window,
)
from .tile import TileRenderer, TileState

logger = logging.getLogger("pydock.dock")


@dataclass
class DockItem:
    """An item in the dock."""

    id: str
    kind: str  # "app", "recent", "trash", "downloads", "separator"
    app: Optional[AppEntry] = None
    label: str = ""
    icon: QIcon = field(default_factory=QIcon)
    tooltip: str = ""
    order: int = 0


class DockWindow(QWidget):
    """Frameless transparent dock window."""

    def __init__(self, config: ConfigManager, display: DisplayManager) -> None:
        super().__init__()
        self.config = config
        self.display = display
        self._items: list[DockItem] = []
        self._renderers: dict[str, TileRenderer] = {}
        self._hover_item_id: Optional[str] = None
        self._pointer_pos = QPoint()
        self._magnification_timer: Optional[QTimer] = None
        self._position = config.get("dock.position", "bottom")
        self._monitor_index = config.get("dock.monitor", 0)
        self._icon_size = config.get("dock.icon_size", 64)
        self._spacing = config.get("dock.spacing", 12)
        self._transparency = config.get("dock.transparency", 0.85)
        self._auto_hide = config.get("dock.auto_hide", False)
        self._max_scale = config.get("dock.max_scale", 1.4)
        self._anim_speed = config.get("dock.animation_speed", 1.0)

        self._setup_window()
        self._setup_magnification_timer()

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
        self.setAcceptDrops(True)

    def _setup_magnification_timer(self) -> None:
        self._magnification_timer = QTimer(self)
        self._magnification_timer.setInterval(16)  # ~60fps
        self._magnification_timer.timeout.connect(self._update_magnification)
        self._magnification_timer.start()

    def set_items(self, items: list[DockItem]) -> None:
        self._items = items
        self._renderers = {}
        for item in items:
            renderer = TileRenderer(self.config)
            renderer.set_icon_size(self._icon_size)
            if item.icon and not item.icon.isNull():
                renderer.state.scale = 1.0
            self._renderers[item.id] = renderer
        self._layout_items()
        self.update()

    def _layout_items(self) -> None:
        """Compute positions for all items based on dock orientation."""
        x = self._spacing
        y = self._spacing
        for item in self._items:
            renderer = self._renderers.get(item.id)
            if renderer is None:
                continue
            size = self._icon_size
            if self._position in ("left", "right"):
                item.rect = QRect(x, y, size, size)
                y += size + self._spacing
            else:
                item.rect = QRect(x, y, size, size)
                x += size + self._spacing
        self._recompute_size()

    def _recompute_size(self) -> None:
        if not self._items:
            self.resize(200, 120)
            return
        if self._position in ("left", "right"):
            w = self._icon_size + 2 * self._spacing
            h = len(self._items) * (self._icon_size + self._spacing) + self._spacing
        else:
            w = len(self._items) * (self._icon_size + self._spacing) + self._spacing
            h = self._icon_size + 2 * self._spacing
        self.resize(w, h)
        self._position_on_monitor()

    def _position_on_monitor(self) -> None:
        monitor = self.display.monitor_at(self._monitor_index)
        if monitor is None:
            return
        geo = monitor.available_geometry
        w, h = self.width(), self.height()
        if self._position == "bottom":
            x = geo.x() + (geo.width() - w) // 2
            y = geo.y() + geo.height() - h - 30
        elif self._position == "top":
            x = geo.x() + (geo.width() - w) // 2
            y = geo.y() + 30
        elif self._position == "left":
            x = geo.x() + 30
            y = geo.y() + (geo.height() - h) // 2
        else:  # right
            x = geo.x() + geo.width() - w - 30
            y = geo.y() + (geo.height() - h) // 2
        self.move(x, y)

    def showEvent(self, event) -> None:
        super().showEvent(event)
        self._position_on_monitor()

    def enterEvent(self, event: QEnterEvent) -> None:
        self._pointer_pos = event.position().toPoint()
        self.update()

    def mouseMoveEvent(self, event) -> None:
        self._pointer_pos = event.position().toPoint()
        self._check_hover()
        self.update()

    def leaveEvent(self, event) -> None:
        self._hover_item_id = None
        for renderer in self._renderers.values():
            renderer.state.hovered = False
            renderer.state.scale = 1.0
        self.update()

    def _check_hover(self) -> None:
        hovered_id: Optional[str] = None
        for item in self._items:
            if item.rect.contains(self._pointer_pos):
                hovered_id = item.id
                break
        if hovered_id != self._hover_item_id:
            if self._hover_item_id is not None:
                r = self._renderers.get(self._hover_item_id)
                if r:
                    r.state.hovered = False
                    r.state.scale = 1.0
            self._hover_item_id = hovered_id
            if hovered_id is not None:
                r = self._renderers.get(hovered_id)
                if r:
                    r.state.hovered = True

    def _update_magnification(self) -> None:
        if not self._items or not self._renderers:
            return
        changed = False
        for item in self._items:
            renderer = self._renderers.get(item.id)
            if renderer is None:
                continue
            center = QPointF(item.rect.center())
            scale = renderer.magnified_scale(
                QPointF(self._pointer_pos), center, self._max_scale
            )
            # Smooth interpolation toward target
            current = renderer.state.scale
            new_scale = interpolate(current, scale, 0.25, ease_cosine)
            if abs(new_scale - current) > 0.001:
                renderer.state.scale = new_scale
                changed = True
        if changed:
            self.update()

    def paintEvent(self, event) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, True)

        rect = self.rect()
        radius = 20.0

        # Shadow
        draw_shadow(painter, rect, radius)

        # Glass background
        glass_color = QColor(30, 30, 35, int(180 * self._transparency))
        draw_glass_surface(painter, rect, radius, glass_color)

        # Items
        for item in self._items:
            renderer = self._renderers.get(item.id)
            if renderer is None:
                continue
            pixmap = None
            if item.icon and not item.icon.isNull():
                pm = item.icon.pixmap(self._icon_size, self._icon_size)
                pixmap = pm
            renderer.paint(painter, item.rect, pixmap, item.label)

    def sizeHint(self) -> QSize:
        return QSize(self.width(), self.height())


class DockManager(QObject):
    """Manages the dock: items, launching, window association, events."""

    item_launched = Signal(str)  # app id
    item_activated = Signal(str)
    item_removed = Signal(str)
    item_reordered = Signal(list)  # new order of ids

    def __init__(
        self,
        config: ConfigManager,
        display: DisplayManager,
        app_discovery: AppDiscovery,
        badge_manager: BadgeManager,
    ) -> None:
        super().__init__()
        self.config = config
        self.display = display
        self.app_discovery = app_discovery
        self.badge_manager = badge_manager
        self._window: Optional[DockWindow] = None
        self._items: list[DockItem] = []
        self._app_to_item: dict[str, str] = {}  # app_id -> item id
        self._recent_apps: list[str] = []
        self._lock = threading.Lock()

    def create_window(self) -> DockWindow:
        if self._window is None:
            self._window = DockWindow(self.config, self.display)
            self._rebuild_items()
        return self._window

    def window(self) -> Optional[DockWindow]:
        return self._window

    def _rebuild_items(self) -> None:
        items: list[DockItem] = []
        order = 0

        # Pinned apps
        pinned = self.app_discovery.pinned_apps()
        for app in pinned:
            item = DockItem(
                id=f"app:{app.id}",
                kind="app",
                app=app,
                label=app.name,
                icon=app.icon,
                order=order,
            )
            items.append(item)
            self._app_to_item[app.id] = item.id
            order += 1

        # Separator before recent
        if self._recent_apps:
            items.append(DockItem(id="sep:recent", kind="separator", order=order))
            order += 1

        # Recent apps
        for app_id in self._recent_apps:
            app = self.app_discovery.find_by_executable(app_id) or self.app_discovery.find_by_aumid(app_id)
            if app:
                item = DockItem(
                    id=f"recent:{app_id}",
                    kind="recent",
                    app=app,
                    label=app.name,
                    icon=app.icon,
                    order=order,
                )
                items.append(item)
                order += 1

        # Downloads stack
        if self.config.get("dock.show_downloads", True):
            items.append(
                DockItem(
                    id="stack:downloads",
                    kind="downloads",
                    label="Downloads",
                    order=order,
                )
            )
            order += 1

        # Trash
        items.append(
            DockItem(
                id="item:trash",
                kind="trash",
                label="Trash",
                order=order,
            )
        )

        self._items = items
        if self._window:
            self._window.set_items(items)

    def add_app(self, app: AppEntry) -> None:
        with self._lock:
            self.app_discovery.set_pinned(app.id, True)
        self._rebuild_items()

    def remove_app(self, app_id: str) -> None:
        with self._lock:
            self.app_discovery.set_pinned(app_id, False)
        self._rebuild_items()
        self.item_removed.emit(app_id)

    def add_recent_app(self, app_id: str) -> None:
        if app_id in self._recent_apps:
            self._recent_apps.remove(app_id)
        self._recent_apps.insert(0, app_id)
        max_recent = self.config.get("dock.max_recent", 3)
        self._recent_apps = self._recent_apps[:max_recent]
        self.config.set("applications.recent", self._recent_apps)
        self._rebuild_items()

    def launch_app(self, item: DockItem, file_args: list[str] | None = None) -> None:
        if item.kind == "app" and item.app:
            success = self.app_discovery.launch(item.app, file_args)
            if success:
                self.item_launched.emit(item.app.id)
                self.add_recent_app(item.app.executable)
        elif item.kind == "recent" and item.app:
            success = self.app_discovery.launch(item.app, file_args)
            if success:
                self.item_launched.emit(item.app.id)
        elif item.kind == "trash":
            self._open_trash()
        elif item.kind == "downloads":
            self._open_downloads()

    def _open_trash(self) -> None:
        try:
            os.startfile("shell:RecycleBinFolder")
        except Exception as exc:
            logger.error("Failed to open Trash: %s", exc)

    def _open_downloads(self) -> None:
        try:
            downloads = winshell.downloads()
            os.startfile(downloads)
        except Exception as exc:
            logger.error("Failed to open Downloads: %s", exc)

    def get_window_for_item(self, item: DockItem) -> list:
        """Get windows associated with a dock item."""
        if item.kind == "app" and item.app:
            exe_name = item.app.executable_name
            exe_path = item.app.executable
            return get_windows_for_app(f"{exe_name}|{exe_path}")
        return []

    def activate_item(self, item: DockItem) -> None:
        windows = self.get_window_for_item(item)
        if windows:
            # Activate the most recent / foreground candidate
            win = windows[0]
            activate_window(win.hwnd)
        else:
            self.launch_app(item)
        self.item_activated.emit(item.id)
