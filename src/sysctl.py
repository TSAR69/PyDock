"""System control abstraction for PyDock.

Safe wrappers for volume, brightness, power mode, dark mode, and other
system actions.
"""

from __future__ import annotations

import logging

from PySide6.QtCore import QObject

logger = logging.getLogger("pydock.sysctl")


class SysCtl(QObject):
    """Centralized system-control abstraction."""

    def __init__(self) -> None:
        super().__init__()
        self._volume_available = self._probe_volume()
        self._brightness_available = self._probe_brightness()

    def _probe_volume(self) -> bool:
        try:
            from ctypes import windll  # noqa: F401
            return True
        except Exception:
            return False

    def _probe_brightness(self) -> bool:
        try:
            import wmi  # type: ignore  # noqa: F401
            return True
        except Exception:
            return False

    def set_volume(self, level: float) -> bool:
        """Set system volume level (0.0-1.0). Returns True if supported."""
        level = max(0.0, min(1.0, level))
        try:
            from ctypes import cast, POINTER
            from ctypes import comtypes  # noqa: F401
            from comtypes import CLSCTX_ALL
            from pycaw.pycaw import AudioUtilities, IAudioEndpointVolume  # type: ignore
        except Exception:
            logger.warning("Volume control not available (pycaw not installed)")
            return False
        try:
            devices = AudioUtilities.GetSpeakers()
            interface = devices.Activate(IAudioEndpointVolume._iid_, CLSCTX_ALL, None)
            volume = cast(interface, POINTER(IAudioEndpointVolume))
            volume.SetMasterVolumeLevelScalar(level, None)
            return True
        except Exception as exc:
            logger.error("Failed to set volume: %s", exc)
            return False

    def get_volume(self) -> float | None:
        try:
            from comtypes import CLSCTX_ALL
            from pycaw.pycaw import AudioUtilities, IAudioEndpointVolume  # type: ignore
        except Exception:
            return None
        try:
            devices = AudioUtilities.GetSpeakers()
            interface = devices.Activate(IAudioEndpointVolume._iid_, CLSCTX_ALL, None)
            volume = interface.QueryInterface(IAudioEndpointVolume)
            return volume.GetMasterVolumeLevelScalar()
        except Exception as exc:
            logger.debug("Failed to read volume: %s", exc)
            return None

    def set_brightness(self, level: float) -> bool:
        """Set display brightness (0-100). Returns True if supported."""
        if not self._brightness_available:
            logger.warning("Brightness control not available (wmi not installed)")
            return False
        try:
            import wmi  # type: ignore
            c = wmi.WMI(namespace="root\\wmi")
            methods = c.WmiMonitorBrightnessMethods()
            for m in methods:
                m.WmiSetBrightness(int(level), 0)
            return True
        except Exception as exc:
            logger.error("Failed to set brightness: %s", exc)
            return False

    def toggle_dark_mode(self) -> bool:
        """Toggle Windows dark mode. Best-effort via registry."""
        try:
            import winreg
            key = winreg.OpenKey(
                winreg.HKEY_CURRENT_USER,
                r"Software\Microsoft\Windows\CurrentVersion\Themes\Personalize",
                0,
                winreg.KEY_SET_VALUE,
            )
            try:
                current = winreg.QueryValueEx(key, "AppsUseLightTheme")[0]
            except OSError:
                current = 1
            new_value = 0 if current == 1 else 1
            winreg.SetValueEx(key, "AppsUseLightTheme", 0, winreg.REG_DWORD, new_value)
            winreg.CloseKey(key)
            # Also system-wide
            key2 = winreg.OpenKey(
                winreg.HKEY_CURRENT_USER,
                r"Software\Microsoft\Windows\CurrentVersion\Themes\Personalize",
                0,
                winreg.KEY_SET_VALUE,
            )
            winreg.SetValueEx(key2, "SystemUsesLightTheme", 0, winreg.REG_DWORD, new_value)
            winreg.CloseKey(key2)
            return True
        except Exception as exc:
            logger.error("Failed to toggle dark mode: %s", exc)
            return False

    def open_task_manager(self) -> bool:
        try:
            import os
            os.startfile("taskmgr")
            return True
        except Exception as exc:
            logger.error("Failed to open Task Manager: %s", exc)
            return False

    def open_windows_settings(self, page: str | None = None) -> bool:
        try:
            import os
            uri = "ms-settings:"
            if page:
                uri += page
            os.startfile(uri)
            return True
        except Exception as exc:
            logger.error("Failed to open Windows Settings: %s", exc)
            return False

    def is_volume_available(self) -> bool:
        return self._volume_available

    def is_brightness_available(self) -> bool:
        return self._brightness_available
