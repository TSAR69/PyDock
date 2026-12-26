"""Application discovery for PyDock.

Discovers installed applications from Start Menu shortcuts, desktop shortcuts,
registered applications, and packaged applications. Provides caching and
launching support.
"""

from __future__ import annotations

import logging
import os
import threading
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable

import win32com.client
from PySide6.QtCore import QObject, QTimer, Signal, Slot
from PySide6.QtGui import QIcon

from .config import ConfigManager
from .shell import get_window_icon, resolve_shortcut

logger = logging.getLogger("pydock.apps")


@dataclass
class AppEntry:
    """A discovered application entry."""

    id: str
    name: str
    executable: str
    target: str
    icon: QIcon = field(default_factory=QIcon)
    aumid: str | None = None
    shortcut_path: str | None = None
    install_location: str | None = None
    is_pinned: bool = False
    is_packaged: bool = False
    browser_profile: str | None = None


class AppDiscovery(QObject):
    """Discovers and caches installed applications."""

    apps_changed = Signal(list)  # list[AppEntry]
    discovery_finished = Signal()

    def __init__(self, config: ConfigManager) -> None:
        super().__init__()
        self.config = config
        self._apps: dict[str, AppEntry] = {}
        self._lock = threading.Lock()
        self._discovering = False
        self._start_menu_dirs: list[str] = []
        self._setup_start_menu_dirs()

    def _setup_start_menu_dirs(self) -> None:
        try:
            shell = win32com.client.Dispatch("WScript.Shell")
            start_menu = shell.SpecialFolders("StartMenu")
            programs = shell.SpecialFolders("Programs")
            desktop = shell.SpecialFolders("Desktop")
            for d in (start_menu, programs, desktop):
                if d and os.path.isdir(d):
                    self._start_menu_dirs.append(d)
        except Exception as exc:
            logger.debug("Failed to get special folders: %s", exc)

    def discover(self, force: bool = False) -> list[AppEntry]:
        """Discover all installed applications."""
        with self._lock:
            if self._discovering and not force:
                return list(self._apps.values())
            self._discovering = True

        try:
            apps: dict[str, AppEntry] = {}

            # Scan Start Menu shortcuts
            for dir_path in self._start_menu_dirs:
                self._scan_shortcuts(dir_path, apps)

            # Scan registered applications (uninstall registry)
            self._scan_registry(apps)

            # Convert to list, sort by name
            result = sorted(apps.values(), key=lambda a: a.name.lower())
            with self._lock:
                self._apps = {a.id: a for a in result}
                self._discovering = False
            self.apps_changed.emit(result)
            self.discovery_finished.emit()
            logger.info("Discovered %d applications", len(result))
            return result
        except Exception as exc:
            logger.error("Application discovery failed: %s", exc)
            with self._lock:
                self._discovering = False
            return list(self._apps.values())

    def _scan_shortcuts(self, dir_path: str, apps: dict[str, AppEntry]) -> None:
        for root, _dirs, files in os.walk(dir_path):
            for fname in files:
                if not fname.lower().endswith((".lnk", ".url")):
                    continue
                fpath = os.path.join(root, fname)
                try:
                    target = resolve_shortcut(fpath) if fname.endswith(".lnk") else ""
                    if not target:
                        continue
                    name = Path(fname).stem
                    app_id = f"shortcut:{os.path.abspath(fpath)}"
                    if app_id in apps:
                        continue
                    icon = get_window_icon(0)  # placeholder; will be replaced
                    # Try to extract icon from target
                    icon = QIcon(target) if os.path.exists(target) else QIcon()
                    apps[app_id] = AppEntry(
                        id=app_id,
                        name=name,
                        executable=target,
                        target=target,
                        icon=icon,
                        shortcut_path=fpath,
                        install_location=os.path.dirname(target),
                    )
                except Exception as exc:
                    logger.debug("Failed to scan shortcut %s: %s", fpath, exc)

    def _scan_registry(self, apps: dict[str, AppEntry]) -> None:
        try:
            import winreg

            for hive, root in (
                (winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall"),
                (winreg.HKEY_CURRENT_USER, r"SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall"),
            ):
                try:
                    key = winreg.OpenKey(hive, root)
                except OSError:
                    continue
                try:
                    for i in range(winreg.QueryInfoKey(key)[0]):
                        try:
                            subkey_name = winreg.EnumKey(key, i)
                            subkey = winreg.OpenKey(key, subkey_name)
                            try:
                                name = winreg.QueryValueEx(subkey, "DisplayName")[0]
                            except OSError:
                                continue
                            try:
                                install_loc = winreg.QueryValueEx(subkey, "InstallLocation")[0]
                            except OSError:
                                install_loc = ""
                            try:
                                exe = winreg.QueryValueEx(subkey, "DisplayIcon")[0]
                            except OSError:
                                exe = ""
                            icon = QIcon(exe) if exe and os.path.exists(exe) else QIcon()
                            app_id = f"reg:{subkey_name}"
                            if app_id not in apps:
                                apps[app_id] = AppEntry(
                                    id=app_id,
                                    name=name,
                                    executable=exe or install_loc or "",
                                    target=exe or install_loc or "",
                                    icon=icon,
                                    install_location=install_loc,
                                )
                            winreg.CloseKey(subkey)
                        except OSError:
                            continue
                    winreg.CloseKey(key)
                except OSError:
                    continue
        except ImportError:
            logger.debug("winreg not available")
        except Exception as exc:
            logger.debug("Registry scan failed: %s", exc)

    def apps(self) -> list[AppEntry]:
        with self._lock:
            return list(self._apps.values())

    def find_by_executable(self, executable: str) -> AppEntry | None:
        exe_lower = executable.lower()
        for app in self._apps.values():
            if app.executable.lower() == exe_lower:
                return app
        return None

    def find_by_aumid(self, aumid: str) -> AppEntry | None:
        for app in self._apps.values():
            if app.aumid == aumid:
                return app
        return None

    def launch(self, app: AppEntry, file_args: list[str] | None = None) -> bool:
        """Launch an application, optionally with files."""
        try:
            import subprocess

            args = [app.executable]
            if file_args:
                args.extend(file_args)
            subprocess.Popen(args, cwd=app.install_location or None)
            logger.info("Launched %s (%s)", app.name, app.executable)
            return True
        except Exception as exc:
            logger.error("Failed to launch %s: %s", app.name, exc)
            return False

    def set_pinned(self, app_id: str, pinned: bool) -> None:
        with self._lock:
            app = self._apps.get(app_id)
            if app:
                app.is_pinned = pinned
        self.config.set("applications.pinned", [a.id for a in self._apps.values() if a.is_pinned])

    def pinned_apps(self) -> list[AppEntry]:
        with self._lock:
            return [a for a in self._apps.values() if a.is_pinned]
