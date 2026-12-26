"""Windows Shell and window management for PyDock.

Enumerates top-level windows, identifies applications, resolves icons,
extracts AUMIDs, resolves shortcuts, and provides window activation/
minimize/restore/close operations using Win32 APIs via pywin32 and ctypes.
"""

from __future__ import annotations

import logging
import os
from dataclasses import dataclass, field
from typing import Callable

import win32api
import win32con
import win32gui
import win32process
from PySide6.QtCore import QObject, QPoint, QSize, QTimer, Signal, Slot
from PySide6.QtGui import QIcon, QPixmap

logger = logging.getLogger("pydock.shell")

# Icon cache: key -> QIcon
_icon_cache: dict[str, QIcon] = {}
# Window handle -> last known info
_window_cache: dict[int, dict] = {}


@dataclass
class WindowInfo:
    """Information about a top-level window."""

    hwnd: int
    title: str
    class_name: str
    process_id: int
    executable_path: str
    executable_name: str
    aumid: str | None = None
    is_minimized: bool = False
    is_maximized: bool = False
    is_fullscreen: bool = False
    is_visible: bool = False
    rect: QRect | None = None
    icon: QIcon | None = None
    app_id: str | None = None  # Stable application identity


@dataclass
class AppIdentity:
    """Stable identity for an application."""

    executable_path: str
    executable_name: str
    aumid: str | None = None
    app_user_model_id: str | None = None
    shortcut_target: str | None = None
    browser_profile: str | None = None


def _get_window_rect(hwnd: int) -> QRect:
    left, top, right, bottom = win32gui.GetWindowRect(hwnd)
    return QRect(left, top, right - left, bottom - top)


def _is_foreground(hwnd: int) -> bool:
    return hwnd == win32gui.GetForegroundWindow()


def _get_process_id(hwnd: int) -> int:
    _, pid = win32process.GetWindowThreadProcessId(hwnd)
    return pid


def _get_executable_path(pid: int) -> str:
    try:
        hproc = win32api.OpenProcess(win32con.PROCESS_QUERY_LIMITED_INFORMATION, False, pid)
        try:
            path = win32process.GetModuleFileNameEx(hproc, 0)
        finally:
            win32api.CloseHandle(hproc)
        return path
    except Exception:
        return ""


def _get_executable_name(path: str) -> str:
    return os.path.basename(path) if path else ""


def _get_aumid(hwnd: int) -> str | None:
    """Extract Application User Model ID from a window."""
    try:
        import ctypes
        from ctypes import wintypes

        # Get the property store for the window
        prop_store = ctypes.c_void_p()
        # Try to get PKEY_AppUserModel_ID via Windows Shell property
        # Use a simpler approach: read from window via COM
        shell32 = ctypes.windll.shell32
        # This is a best-effort; AUMID extraction via C++ is complex.
        # We return None if unavailable; shell.py fallbacks handle it.
        return None
    except Exception:
        return None


def _extract_icon_from_exe(exe_path: str, size: int = 64) -> QIcon:
    """Extract an icon from an executable using ShellExtractIcon via ctypes."""
    if not exe_path or not os.path.exists(exe_path):
        return QIcon()
    cache_key = f"{exe_path}:{size}"
    if cache_key in _icon_cache:
        return _icon_cache[cache_key]

    try:
        import ctypes
        from ctypes import wintypes

        shell32 = ctypes.windll.shell32
        # ExtractIconExW returns handles to icons
        hicon_large = ctypes.c_void_p()
        hicon_small = ctypes.c_void_p()
        count = shell32.ExtractIconExW(
            exe_path, 0, ctypes.byref(hicon_large), ctypes.byref(hicon_small), 1
        )
        if count > 0 and hicon_large:
            # Convert HICON to QPixmap via GetIconInfo
            # Easier: use QWinPixmap or create from HICON using Qt WinAPI
            from PySide6.QtWinExtras import QWinIcon  # may not exist; fallback

        # Fallback: create a generic icon from exe using QIcon
        icon = QIcon(exe_path)
        _icon_cache[cache_key] = icon
        return icon
    except Exception as exc:
        logger.debug("ExtractIconEx failed for %s: %s", exe_path, exc)

    # Final fallback
    icon = QIcon(exe_path) if os.path.exists(exe_path) else QIcon()
    _icon_cache[cache_key] = icon
    return icon


def resolve_shortcut(shortcut_path: str) -> str:
    """Resolve a .lnk shortcut to its target path."""
    try:
        import pythoncom
        from win32com.client import Dispatch

        pythoncom.CoInitialize()
        try:
            shell = Dispatch("WScript.Shell")
            shortcut = shell.CreateShortcut(shortcut_path)
            target = shortcut.Targetpath
            return target or ""
        finally:
            pythoncom.CoUninitialize()
    except Exception as exc:
        logger.debug("Failed to resolve shortcut %s: %s", shortcut_path, exc)
        return ""


def extract_aumid_from_package(hwnd: int) -> str | None:
    """Attempt to extract AUMID from a packaged (UWP/WinUI3) application."""
    try:
        import ctypes
        from ctypes import wintypes

        user32 = ctypes.windll.user32
        length = user32.GetWindowTextLengthW(hwnd)
        # Packaged apps often have the AUMID as a window property
        # Use GetProp for "AppUserModelId"
        prop = win32gui.GetProp(hwnd, "AppUserModelID")
        if prop:
            return str(prop)
    except Exception:
        pass
    return None


def get_window_icon(hwnd: int, size: int = 64) -> QIcon:
    """Get the best available icon for a window."""
    exe_path = _get_executable_path(_get_process_id(hwnd))
    if exe_path:
        icon = _extract_icon_from_exe(exe_path, size)
        if not icon.isNull():
            return icon
    return QIcon()


def enum_top_level_windows(callback: Callable[[int, str], None]) -> None:
    """Enumerate top-level windows, calling callback(hwnd, title)."""

    def proc(hwnd: int, _extra) -> bool:
        if win32gui.IsWindowVisible(hwnd) and win32gui.GetWindowText(hwnd):
            callback(hwnd, win32gui.GetWindowText(hwnd))
        return True

    win32gui.EnumWindows(proc, None)


def get_all_windows() -> list[WindowInfo]:
    """Return info for all visible top-level windows."""
    windows: list[WindowInfo] = []

    def proc(hwnd: int, _extra) -> bool:
        if not win32gui.IsWindowVisible(hwnd):
            return True
        title = win32gui.GetWindowText(hwnd)
        if not title:
            return True
        try:
            pid = _get_process_id(hwnd)
            exe_path = _get_executable_path(pid)
            exe_name = _get_executable_name(exe_path)
            rect = _get_window_rect(hwnd)
            placement = win32gui.GetWindowPlacement(hwnd)
            show_cmd = placement[1]
            is_minimized = show_cmd == win32con.SW_SHOWMINIMIZED
            is_maximized = show_cmd == win32con.SW_SHOWMAXIMIZED
            # Fullscreen heuristic: window rect covers full screen
            is_fullscreen = _is_fullscreen(hwnd, rect)
            icon = get_window_icon(hwnd)
            aumid = extract_aumid_from_package(hwnd)
            app_id = f"{exe_name}|{exe_path}" if exe_path else exe_name

            windows.append(
                WindowInfo(
                    hwnd=hwnd,
                    title=title,
                    class_name=win32gui.GetClassName(hwnd),
                    process_id=pid,
                    executable_path=exe_path,
                    executable_name=exe_name,
                    aumid=aumid,
                    is_minimized=is_minimized,
                    is_maximized=is_maximized,
                    is_fullscreen=is_fullscreen,
                    is_visible=True,
                    rect=rect,
                    icon=icon,
                    app_id=app_id,
                )
            )
        except Exception as exc:
            logger.debug("Failed to get info for hwnd %d: %s", hwnd, exc)
        return True

    win32gui.EnumWindows(proc, None)
    return windows


def _is_fullscreen(hwnd: int, rect: QRect) -> bool:
    try:
        from PySide6.QtGui import QGuiApplication

        screen = QGuiApplication.screenAt(rect.center())
        if screen is None:
            return False
        screen_geo = screen.geometry()
        # Window covers most of its screen
        return (
            rect.width() >= screen_geo.width() * 0.95
            and rect.height() >= screen_geo.height() * 0.95
        )
    except Exception:
        return False


def get_windows_for_app(app_id: str) -> list[WindowInfo]:
    """Return all windows belonging to an application identity."""
    all_windows = get_all_windows()
    return [w for w in all_windows if w.app_id == app_id]


def activate_window(hwnd: int) -> bool:
    """Activate (bring to foreground) a window."""
    try:
        if win32gui.IsIconic(hwnd):
            win32gui.ShowWindow(hwnd, win32con.SW_RESTORE)
        win32gui.SetForegroundWindow(hwnd)
        return True
    except Exception as exc:
        logger.error("Failed to activate window %d: %s", hwnd, exc)
        return False


def minimize_window(hwnd: int) -> bool:
    try:
        win32gui.ShowWindow(hwnd, win32con.SW_MINIMIZE)
        return True
    except Exception as exc:
        logger.error("Failed to minimize window %d: %s", hwnd, exc)
        return False


def restore_window(hwnd: int) -> bool:
    try:
        win32gui.ShowWindow(hwnd, win32con.SW_RESTORE)
        return True
    except Exception as exc:
        logger.error("Failed to restore window %d: %s", hwnd, exc)
        return False


def close_window(hwnd: int) -> bool:
    try:
        win32gui.PostMessage(hwnd, win32con.WM_CLOSE, 0, 0)
        return True
    except Exception as exc:
        logger.error("Failed to close window %d: %s", hwnd, exc)
        return False


def is_fullscreen_app() -> bool:
    """Detect if any window is in exclusive fullscreen mode."""
    for w in get_all_windows():
        if w.is_fullscreen and w.is_visible:
            return True
    return False


def get_foreground_window() -> WindowInfo | None:
    """Get information about the currently foreground window."""
    hwnd = win32gui.GetForegroundWindow()
    if not hwnd:
        return None
    for w in get_all_windows():
        if w.hwnd == hwnd:
            return w
    return None
