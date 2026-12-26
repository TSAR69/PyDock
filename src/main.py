"""PyDock - macOS-style desktop environment enhancement for Windows 11.

Entry point and central lifecycle manager.
"""

from __future__ import annotations

import atexit
import logging
import os
import sys
import threading
from typing import Optional

# Ensure src package is importable when run directly
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import win32api
import win32con
import win32event
from PySide6.QtCore import QTimer, Qt
from PySide6.QtGui import QGuiApplication
from PySide6.QtWidgets import QApplication

from .apps import AppDiscovery
from .backdrop import BackdropManager
from .config import ConfigManager, CONFIG_DIR, CONFIG_FILE
from .display import DisplayManager
from .dock import DockManager
from .flyout import FlyoutManager
from .fly_ai import FlyAi
from .fly_battery import FlyBattery
from .fly_cc import FlyCc
from .fly_cal import FlyCal
from .fly_settings import FlySettings
from .fly_tray import FlyTray
from .fly_widgets import FlyWidgets
from .fly_wifi import FlyWifi
from .genie import GenieManager
from .hang import HangDetector
from .i18n import set_language, t
from .launchpad import LaunchpadManager
from .menubar import MenuBarManager
from .power import PowerManager
from .shell import is_fullscreen_app
from .spotlight import SpotlightManager
from .switcher import SwitcherManager
from .taskbar import TaskbarManager
from .tray import TrayManager
from .update import UpdateManager
from .widget_cfg import WidgetConfig
from .widget_data import WidgetDataManager
from .widgets import WidgetManager
from .winkey import WinKeyManager
from .wireless import WirelessManager

logger = logging.getLogger("pydock")

MUTEX_NAME = "PyDock.SingleInstance.Mutex"


class ApplicationController:
    """Central lifecycle manager for PyDock."""

    def __init__(self) -> None:
        self.config: Optional[ConfigManager] = None
        self.display: Optional[DisplayManager] = None
        self.shell_windows = None
        self.app_discovery: Optional[AppDiscovery] = None
        self.dock: Optional[DockManager] = None
        self.dock_window = None
        self.menu_bar: Optional[MenuBarManager] = None
        self.menu_bar_window = None
        self.tray: Optional[TrayManager] = None
        self.flyout_manager: Optional[FlyoutManager] = None
        self.widgets: Optional[WidgetManager] = None
        self.widget_data: Optional[WidgetDataManager] = None
        self.widget_cfg: Optional[WidgetConfig] = None
        self.switcher: Optional[SwitcherManager] = None
        self.power: Optional[PowerManager] = None
        self.wireless: Optional[WirelessManager] = None
        self.badges = None
        self.genie: Optional[GenieManager] = None
        self.backdrop: Optional[BackdropManager] = None
        self.launcher: Optional[LaunchpadManager] = None
        self.spotlight: Optional[SpotlightManager] = None
        self.update_mgr: Optional[UpdateManager] = None
        self.hang: Optional[HangDetector] = None
        self.winkey: Optional[WinKeyManager] = None
        self._app: Optional[QApplication] = None
        self._mutex = None
        self._fullscreen_timer: Optional[QTimer] = None
        self._ui_tick_timer: Optional[QTimer] = None
        self._cleanup_done = False

    # ------------------------------------------------------------------ #
    # Lifecycle
    # ------------------------------------------------------------------ #
    def run(self) -> int:
        try:
            self._init_logging()
            self._enable_dpi_awareness()
            self._app = QApplication(sys.argv)
            self._app.setQuitOnLastWindowClosed(False)

            self._init_com()
            self._acquire_mutex()
            self.config = ConfigManager()
            self.config.load()

            set_language(self.config.get("language", "en"))

            self.display = DisplayManager()
            self.display.bind_to_app(QGuiApplication.instance())

            self.app_discovery = AppDiscovery(self.config)
            self.app_discovery.discover()

            self.badges = None  # BadgeManager created lazily below
            from .badges import BadgeManager
            self.badges = BadgeManager()

            self.dock = DockManager(
                self.config, self.display, self.app_discovery, self.badges
            )
            self.dock_window = self.dock.create_window()

            self.menu_bar = MenuBarManager(self.config, self.display)
            self.menu_bar_window = self.menu_bar.create_window()

            self.tray = TrayManager()
            self.flyout_manager = FlyoutManager(self.config)

            self.widget_data = WidgetDataManager()
            self.widget_cfg = WidgetConfig(self.config)

            self.switcher = SwitcherManager(self.config)
            self.switcher.start()

            self.power = PowerManager()
            self.power.start()

            self.widgets = WidgetManager(self.config, self.widget_data, self.power)

            self.wireless = WirelessManager()
            self.wireless.start()

            self.genie = GenieManager(self.config)
            self.backdrop = BackdropManager(self.config)
            self.backdrop.start()

            self.launcher = LaunchpadManager(self.app_discovery)
            self.spotlight = SpotlightManager(self.app_discovery)

            self.update_mgr = UpdateManager(self.config)
            self.update_mgr.start()

            self.hang = HangDetector(self.config)
            self.hang.start()

            self.winkey = WinKeyManager()

            # Taskbar integration
            taskbar = TaskbarManager()
            dock_pos = self.config.get("dock.position", "bottom")
            edge = {
                "bottom": 3,  # ABE_BOTTOM
                "left": 0,    # ABE_LEFT
                "right": 1,   # ABE_RIGHT
            }.get(dock_pos, 3)
            monitor = self.display.monitor_at(self.config.get("dock.monitor", 0))
            rect = monitor.available_geometry if monitor else None
            taskbar.register(edge=edge, rect=rect)

            atexit.register(self.cleanup)

            # Show windows
            if self.config.get("dock.auto_hide", False):
                self.dock_window.hide()
            else:
                self.dock_window.show()

            if self.config.get("menubar.visible", True):
                self.menu_bar_window.show()

            self.widgets.show_all()

            # Fullscreen detection timer
            self._fullscreen_timer = QTimer()
            self._fullscreen_timer.timeout.connect(self._check_fullscreen)
            self._fullscreen_timer.start(1000)

            # Active app tracking timer
            self._active_app_timer = QTimer()
            self._active_app_timer.timeout.connect(self._update_active_app)
            self._active_app_timer.start(2000)

            # UI responsiveness tick for hang detector
            self._ui_tick_timer = QTimer()
            self._ui_tick_timer.timeout.connect(self.hang.mark_ui_tick)
            self._ui_tick_timer.start(500)

            logger.info("PyDock started successfully")
            return self._app.exec()
        except Exception as exc:
            logger.exception("PyDock failed to start: %s", exc)
            return 1
        finally:
            self.cleanup()

    def _init_logging(self) -> None:
        log_dir = CONFIG_DIR
        log_dir.mkdir(parents=True, exist_ok=True)
        log_file = log_dir / "pydock.log"
        logging.basicConfig(
            level=logging.INFO,
            format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
            handlers=[
                logging.FileHandler(log_file, encoding="utf-8"),
                logging.StreamHandler(sys.stdout),
            ],
        )

    def _enable_dpi_awareness(self) -> None:
        try:
            win32api.SetProcessDPIAware()
        except Exception:
            try:
                import ctypes
                ctypes.windll.shcore.SetProcessDpiAwareness(2)  # PROCESS_PER_MONITOR_DPI_AWARE
            except Exception as exc:
                logger.warning("Failed to set DPI awareness: %s", exc)

    def _init_com(self) -> None:
        import pythoncom
        pythoncom.CoInitialize()
        threading.current_thread().name = "MainThread"

    def _acquire_mutex(self) -> None:
        try:
            self._mutex = win32event.CreateMutex(None, False, MUTEX_NAME)
            last_error = win32api.GetLastError()
            if last_error == 183:  # ERROR_ALREADY_EXISTS
                logger.warning("Another instance of PyDock is already running")
                self._mutex = None
                raise RuntimeError("PyDock is already running")
        except RuntimeError:
            raise
        except Exception as exc:
            logger.error("Failed to create single-instance mutex: %s", exc)

    # ------------------------------------------------------------------ #
    # Fullscreen handling
    # ------------------------------------------------------------------ #
    def _check_fullscreen(self) -> None:
        if not self.config.get("system.fullscreen_hide", True):
            return
        fullscreen = is_fullscreen_app()
        if self.dock_window:
            self.dock_window.setVisible(not fullscreen)
        if self.menu_bar_window:
            self.menu_bar_window.setVisible(not fullscreen)

    def _update_active_app(self) -> None:
        if self.menu_bar_window:
            self.menu_bar.update_active_app()

    # ------------------------------------------------------------------ #
    # Cleanup
    # ------------------------------------------------------------------ #
    def cleanup(self) -> None:
        if self._cleanup_done:
            return
        self._cleanup_done = True
        logger.info("PyDock cleaning up...")

        try:
            if self._fullscreen_timer:
                self._fullscreen_timer.stop()
            if self._active_app_timer:
                self._active_app_timer.stop()
            if self._ui_tick_timer:
                self._ui_tick_timer.stop()
        except Exception:
            pass

        for mgr, name in (
            (self.switcher, "switcher"),
            (self.power, "power"),
            (self.wireless, "wireless"),
            (self.backdrop, "backdrop"),
            (self.update_mgr, "update"),
            (self.hang, "hang"),
            (self.widget_data, "widget_data"),
            (self.winkey, "winkey"),
        ):
            if mgr is not None:
                try:
                    if hasattr(mgr, "stop"):
                        mgr.stop()
                    logger.debug("Stopped %s", name)
                except Exception as exc:
                    logger.error("Error stopping %s: %s", name, exc)

        if self.tray is not None:
            try:
                # tray cleanup
                pass
            except Exception as exc:
                logger.error("Error cleaning up tray: %s", exc)

        # Restore taskbar if hidden
        try:
            taskbar = TaskbarManager()
            taskbar.restore_taskbar()
        except Exception as exc:
            logger.error("Error restoring taskbar: %s", exc)

        # Release mutex
        if self._mutex is not None:
            try:
                import win32api as _wa
                _wa.CloseHandle(self._mutex)
            except Exception:
                pass
            self._mutex = None

        # Uninitialize COM
        try:
            import pythoncom
            pythoncom.CoUninitialize()
        except Exception:
            pass

        # Quit app
        if self._app is not None:
            try:
                self._app.quit()
            except Exception:
                pass

        logger.info("PyDock cleanup complete")


def main() -> int:
    controller = ApplicationController()
    return controller.run()


if __name__ == "__main__":
    sys.exit(main())
