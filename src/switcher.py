"""Application switcher for PyDock.

macOS-style Alt+Tab replacement showing one icon per application,
sorted by most recent use, on a dedicated hook thread.
"""

from __future__ import annotations

import logging
import threading
from dataclasses import dataclass, field
from typing import Optional

import win32con
import win32gui
import win32process
from PySide6.QtCore import QObject, QPoint, QSize, Qt, QTimer, Signal
from PySide6.QtGui import QColor, QFont, QIcon, QPainter, QPixmap
from PySide6.QtWidgets import QApplication, QWidget

from .config import ConfigManager
from .shell import activate_window, get_all_windows, close_window, minimize_window

logger = logging.getLogger("pydock.switcher")


@dataclass
class SwitcherApp:
    id: str
    name: str
    icon: QIcon
    windows: list[int] = field(default_factory=list)


class SwitcherWindow(QWidget):
    """Overlay window showing application switcher."""

    def __init__(self, config: ConfigManager) -> None:
        super().__init__()
        self.config = config
        self._apps: list[SwitcherApp] = []
        self._selected = 0
        self._visible = False
        self._icon_size = 96
        self._setup_window()

    def _setup_window(self) -> None:
        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.Tool
            | Qt.WindowType.WindowStaysOnTopHint
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating, True)
        self.setMouseTracking(True)

    def set_apps(self, apps: list[SwitcherApp]) -> None:
        self._apps = apps
        self._selected = min(self._selected, max(0, len(apps) - 1))
        self._layout()
        self.update()

    def _layout(self) -> None:
        size = self._icon_size
        gap = 24
        cols = max(1, QApplication.primaryScreen().geometry().width() // (size + gap))
        rows = (len(self._apps) + cols - 1) // cols
        w = cols * (size + gap) + 80
        h = rows * (size + gap + 40) + 100
        geo = QApplication.primaryScreen().geometry()
        x = geo.x() + (geo.width() - w) // 2
        y = geo.y() + (geo.height() - h) // 2
        self.setGeometry(x, y, w, h)

    def show_switcher(self, apps: list[SwitcherApp]) -> None:
        self.set_apps(apps)
        self._selected = 0
        self._visible = True
        self.show()
        self.raise_()
        self.activateWindow()

    def hide_switcher(self) -> None:
        self._visible = False
        self.hide()

    def select_next(self) -> None:
        if not self._apps:
            return
        self._selected = (self._selected + 1) % len(self._apps)
        self.update()

    def select_previous(self) -> None:
        if not self._apps:
            return
        self._selected = (self._selected - 1) % len(self._apps)
        self.update()

    def activate_selected(self) -> Optional[SwitcherApp]:
        if not self._apps:
            return None
        app = self._apps[self._selected]
        if app.windows:
            activate_window(app.windows[0])
        self.hide_switcher()
        return app

    def quit_selected(self) -> None:
        if not self._apps:
            return
        app = self._apps[self._selected]
        for hwnd in app.windows:
            close_window(hwnd)

    def minimize_selected(self) -> None:
        if not self._apps:
            return
        app = self._apps[self._selected]
        for hwnd in app.windows:
            minimize_window(hwnd)

    def paintEvent(self, event) -> None:
        if not self._apps:
            return
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        rect = self.rect()
        # Background glass
        bg = QColor(30, 30, 35, 200)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(bg)
        painter.drawRoundedRect(rect, 20, 20)

        size = self._icon_size
        gap = 24
        cols = max(1, rect.width() // (size + gap))
        x0, y0 = 40, 60
        for i, app in enumerate(self._apps):
            col = i % cols
            row = i // cols
            x = x0 + col * (size + gap)
            y = y0 + row * (size + gap + 40)
            selected = i == self._selected
            tile_rect = QRect(x, y, size, size)
            radius = 16.0
            # Selection highlight
            if selected:
                painter.setBrush(QColor(0, 122, 255, 160))
                painter.drawRoundedRect(tile_rect, radius, radius)
            # Icon
            pm = app.icon.pixmap(size, size)
            painter.drawPixmap(x, y, pm)
            # Name
            painter.setPen(QColor(255, 255, 255))
            font = QFont()
            font.setPointSizeF(12)
            painter.setFont(font)
            painter.drawText(x, y + size + 8, size, 20, Qt.AlignmentFlag.AlignCenter, app.name)

    def keyPressEvent(self, event) -> None:
        key = event.key()
        if key in (Qt.Key.Key_Tab, Qt.Key.Key_Right, Qt.Key.Key_Down):
            event.accept()
            self.select_next()
        elif key in (Qt.Key.Key_Backtab, Qt.Key.Key_Left, Qt.Key.Key_Up):
            event.accept()
            self.select_previous()
        elif key == Qt.Key.Key_Return or key == Qt.Key.Key_Enter:
            event.accept()
            self.activate_selected()
        elif key == Qt.Key.Key_Escape:
            event.accept()
            self.hide_switcher()
        elif key == Qt.Key.Key_Q:
            event.accept()
            self.quit_selected()
        elif key == Qt.Key.Key_H:
            event.accept()
            self.minimize_selected()
        else:
            super().keyPressEvent(event)


class SwitcherManager(QObject):
    """Manages global Alt+Tab hook and switcher window."""

    switcher_opened = Signal()
    switcher_closed = Signal()

    def __init__(self, config: ConfigManager) -> None:
        super().__init__()
        self.config = config
        self._window = SwitcherWindow(config)
        self._hook_thread: Optional[threading.Thread] = None
        self._stop_event = threading.Event()
        self._hooked = False
        self._alt_pressed = False
        self._tab_pressed = False
        self._last_alt_tab_time = 0.0

    def is_enabled(self) -> bool:
        return self.config.get("switcher.enabled", True)

    def replace_alt_tab(self) -> bool:
        return self.config.get("switcher.replace_alt_tab", True) and self.is_enabled()

    def start(self) -> None:
        if not self.replace_alt_tab():
            logger.info("Alt+Tab replacement disabled")
            return
        self._stop_event.clear()
        self._hook_thread = threading.Thread(target=self._hook_loop, daemon=True)
        self._hook_thread.start()
        self._hooked = True
        logger.info("Switcher hook started")

    def stop(self) -> None:
        self._stop_event.set()
        self._window.hide_switcher()
        self._hooked = False
        logger.info("Switcher hook stopped")

    def _hook_loop(self) -> None:
        """Low-level keyboard hook on a dedicated thread."""
        import ctypes
        from ctypes import wintypes
        try:
            import pythoncom
        except Exception:
            pythoncom = None  # type: ignore
        # pyWinhook is an optional fallback; the ctypes hook below is primary.
        try:
            import pyWinhook  # type: ignore  # noqa: F401
        except Exception:
            pyWinhook = None  # type: ignore

        user32 = ctypes.windll.user32
        WH_KEYBOARD_LL = 13
        WM_KEYDOWN = 0x0100
        WM_KEYUP = 0x0101
        VK_TAB = 0x09
        VK_MENU = 0x12  # Alt
        VK_ESCAPE = 0x1B
        VK_Q = 0x51
        VK_H = 0x48

        hook_proc_type = ctypes.WINFUNCTYPE(
            ctypes.c_int, ctypes.c_int, wintypes.WPARAM, wintypes.LPARAM
        )

        def callback(nCode, wParam, lParam):
            if nCode >= 0:
                # vk code is at lParam + 0 (KBDLLHOOKSTRUCT vkCode)
                vk = ctypes.cast(lParam, ctypes.POINTER(wintypes.DWORD)).contents.value
                if wParam == WM_KEYDOWN:
                    if vk == VK_MENU:
                        self._alt_pressed = True
                    elif vk == VK_TAB and self._alt_pressed:
                        self._tab_pressed = True
                        self._open_switcher()
                        return 1  # block system alt-tab
                elif wParam == WM_KEYUP:
                    if vk == VK_MENU:
                        self._alt_pressed = False
                        if self._tab_pressed:
                            self._tab_pressed = False
                            app = self._window.activate_selected()
                            if app:
                                self.switcher_closed.emit()
                            return 1
            return user32.CallNextHookEx(None, nCode, wParam, lParam)

        ptr = hook_proc_type(callback)
        hhook = user32.SetWindowsHookExW(WH_KEYBOARD_LL, ptr, None, 0)
        if not hhook:
            logger.error("Failed to install keyboard hook")
            self._hooked = False
            return

        # Message loop required for hook
        msg = wintypes.MSG()
        while not self._stop_event.is_set():
            if user32.GetMessageW(ctypes.byref(msg), None, 0, 0) != 0:
                user32.TranslateMessage(ctypes.byref(msg))
                user32.DispatchMessageW(ctypes.byref(msg))
        user32.UnhookWindowsHookEx(hhook)

    def _open_switcher(self) -> None:
        apps = self._gather_apps()
        self._window.show_switcher(apps)
        self.switcher_opened.emit()

    def _gather_apps(self) -> list[SwitcherApp]:
        apps: list[SwitcherApp] = []
        seen: set[str] = set()
        windows = get_all_windows()
        # Group by app_id, sort recency by reverse enumeration order
        for w in reversed(windows):
            app_id = w.app_id or f"{w.executable_name}|{w.executable_path}"
            if app_id in seen:
                continue
            seen.add(app_id)
            icon = w.icon if not w.icon.isNull() else QIcon()
            apps.append(
                SwitcherApp(
                    id=app_id,
                    name=w.title or w.executable_name,
                    icon=icon,
                    windows=[w.hwnd],
                )
            )
        return apps
