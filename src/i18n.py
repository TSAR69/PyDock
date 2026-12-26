"""Internationalization (i18n) system for PyDock.

Provides translated user-facing strings with English as the fallback language.
Initial languages: English, Indonesian, Simplified Chinese.
"""

from __future__ import annotations

import json
import logging
from pathlib import Path
from typing import Any

logger = logging.getLogger("pydock.i18n")

# Bundle path for translation JSON files.
_TRANSLATIONS_DIR = Path(__file__).resolve().parent.parent / "assets" / "locales"

SUPPORTED_LANGUAGES = ("en", "id", "zh_CN")
FALLBACK_LANGUAGE = "en"


class I18n:
    """Translation manager. Loads JSON locale files and provides t() lookups."""

    def __init__(self, language: str = FALLBACK_LANGUAGE) -> None:
        self._language = language if language in SUPPORTED_LANGUAGES else FALLBACK_LANGUAGE
        self._strings: dict[str, dict[str, str]] = {}
        self._load_all()

    def _load_all(self) -> None:
        for lang in SUPPORTED_LANGUAGES:
            path = _TRANSLATIONS_DIR / f"{lang}.json"
            if path.exists():
                try:
                    self._strings[lang] = json.loads(path.read_text(encoding="utf-8"))
                except (OSError, json.JSONDecodeError) as exc:
                    logger.warning("Failed to load locale %s: %s", lang, exc)
                    self._strings[lang] = {}
            else:
                self._strings[lang] = {}
        # Always ensure English exists as fallback.
        self._strings.setdefault(FALLBACK_LANGUAGE, {})

    def set_language(self, language: str) -> None:
        if language in SUPPORTED_LANGUAGES:
            self._language = language
        else:
            logger.warning("Unsupported language '%s'; falling back to %s", language, FALLBACK_LANGUAGE)
            self._language = FALLBACK_LANGUAGE

    @property
    def language(self) -> str:
        return self._language

    def t(self, key: str, **params: Any) -> str:
        """Translate a dotted key, with optional format parameters."""
        value = self._lookup(self._language, key)
        if value is None:
            value = self._lookup(FALLBACK_LANGUAGE, key)
        if value is None:
            logger.debug("Missing translation for key: %s", key)
            value = key
        if params:
            try:
                value = value.format(**params)
            except (KeyError, IndexError) as exc:
                logger.warning("Failed to format translation '%s': %s", key, exc)
        return value

    @staticmethod
    def _lookup(strings: dict[str, dict[str, str]], key: str) -> str | None:
        node: Any = strings
        for part in key.split("."):
            if not isinstance(node, dict) or part not in node:
                return None
            node = node[part]
        return node if isinstance(node, str) else None


# Default embedded English strings (used if locale files are missing).
DEFAULT_STRINGS: dict[str, dict[str, str]] = {
    "en": {
        "app.name": "PyDock",
        "app.about": "PyDock - macOS-style dock for Windows 11",
        "menu.file": "File",
        "menu.edit": "Edit",
        "menu.view": "View",
        "menu.window": "Window",
        "menu.help": "Help",
        "dock.open": "Open",
        "dock.new_window": "New Window",
        "dock.show_all": "Show All Windows",
        "dock.minimize_all": "Minimize All Windows",
        "dock.close_all": "Close All Windows",
        "dock.keep_in_dock": "Keep in Dock",
        "dock.remove_from_dock": "Remove from Dock",
        "dock.show_in_explorer": "Show in Explorer",
        "dock.change_icon": "Change Icon",
        "dock.quit": "Quit",
        "flyout.battery.title": "Battery",
        "flyout.battery.charging": "Charging",
        "flyout.battery.discharging": "Discharging",
        "flyout.battery.unknown": "Unknown",
        "flyout.wifi.title": "Wi-Fi",
        "flyout.wifi.connected": "Connected",
        "flyout.wifi.disconnected": "Disconnected",
        "flyout.wifi.refresh": "Refresh",
        "flyout.cc.title": "Control Center",
        "flyout.cc.wifi": "Wi-Fi",
        "flyout.cc.bluetooth": "Bluetooth",
        "flyout.cc.dark_mode": "Dark Mode",
        "flyout.cc.power_mode": "Power Mode",
        "flyout.cc.brightness": "Brightness",
        "flyout.cc.volume": "Volume",
        "flyout.cc.media": "Media Controls",
        "flyout.cal.title": "Calendar",
        "flyout.settings.title": "Settings",
        "settings.general": "General",
        "settings.dock": "Dock",
        "settings.menubar": "Menu Bar",
        "settings.appearance": "Appearance",
        "settings.animations": "Animations",
        "settings.widgets": "Widgets",
        "settings.applications": "Applications",
        "settings.system": "System",
        "settings.language": "Language",
        "settings.updates": "Updates",
        "settings.about": "About",
        "switcher.quit": "Quit",
        "switcher.minimize": "Minimize",
        "widget.clock": "Clock",
        "widget.date": "Date",
        "widget.battery": "Battery",
        "widget.system": "System",
        "spotlight.search": "Search",
        "launchpad.title": "Launchpad",
        "tray.title": "System Tray",
        "update.available": "Update available",
        "update.up_to_date": "Up to date",
        "error.unsupported": "Not supported on this system",
        "error.failed": "Operation failed",
    },
    "id": {
        "app.name": "PyDock",
        "app.about": "PyDock - dock gaya macOS untuk Windows 11",
        "menu.file": "Berkas",
        "menu.edit": "Edit",
        "menu.view": "Tampilan",
        "menu.window": "Jendela",
        "menu.help": "Bantuan",
        "dock.open": "Buka",
        "dock.new_window": "Jendela Baru",
        "dock.show_all": "Tampilkan Semua Jendela",
        "dock.minimize_all": "Minimalkan Semua Jendela",
        "dock.close_all": "Tutup Semua Jendela",
        "dock.keep_in_dock": "Tetap di Dock",
        "dock.remove_from_dock": "Hapus dari Dock",
        "dock.show_in_explorer": "Tampilkan di Explorer",
        "dock.change_icon": "Ubah Ikon",
        "dock.quit": "Keluar",
        "flyout.battery.title": "Baterai",
        "flyout.battery.charging": "Mengisi Daya",
        "flyout.battery.discharging": "Menguras Daya",
        "flyout.battery.unknown": "Tidak Diketahui",
        "flyout.wifi.title": "Wi-Fi",
        "flyout.wifi.connected": "Terhubung",
        "flyout.wifi.disconnected": "Tidak Terhubung",
        "flyout.wifi.refresh": "Segarkan",
        "flyout.cc.title": "Pusat Kontrol",
        "flyout.cc.wifi": "Wi-Fi",
        "flyout.cc.bluetooth": "Bluetooth",
        "flyout.cc.dark_mode": "Mode Gelap",
        "flyout.cc.power_mode": "Mode Daya",
        "flyout.cc.brightness": "Kecerahan",
        "flyout.cc.volume": "Volume",
        "flyout.cc.media": "Kontrol Media",
        "flyout.cal.title": "Kalender",
        "flyout.settings.title": "Pengaturan",
        "settings.general": "Umum",
        "settings.dock": "Dock",
        "settings.menubar": "Bar Menu",
        "settings.appearance": "Tampilan",
        "settings.animations": "Animasi",
        "settings.widgets": "Widget",
        "settings.applications": "Aplikasi",
        "settings.system": "Sistem",
        "settings.language": "Bahasa",
        "settings.updates": "Pembaruan",
        "settings.about": "Tentang",
        "switcher.quit": "Keluar",
        "switcher.minimize": "Minimalkan",
        "widget.clock": "Jam",
        "widget.date": "Tanggal",
        "widget.battery": "Baterai",
        "widget.system": "Sistem",
        "spotlight.search": "Cari",
        "launchpad.title": "Launchpad",
        "tray.title": "Tray Sistem",
        "update.available": "Pembaruan tersedia",
        "update.up_to_date": "Terkini",
        "error.unsupported": "Tidak didukung pada sistem ini",
        "error.failed": "Operasi gagal",
    },
    "zh_CN": {
        "app.name": "PyDock",
        "app.about": "PyDock - 适用于 Windows 11 的 macOS 风格程序坞",
        "menu.file": "文件",
        "menu.edit": "编辑",
        "menu.view": "查看",
        "menu.window": "窗口",
        "menu.help": "帮助",
        "dock.open": "打开",
        "dock.new_window": "新建窗口",
        "dock.show_all": "显示所有窗口",
        "dock.minimize_all": "最小化所有窗口",
        "dock.close_all": "关闭所有窗口",
        "dock.keep_in_dock": "保留在程序坞",
        "dock.remove_from_dock": "从程序坞移除",
        "dock.show_in_explorer": "在资源管理器中显示",
        "dock.change_icon": "更改图标",
        "dock.quit": "退出",
        "flyout.battery.title": "电池",
        "flyout.battery.charging": "正在充电",
        "flyout.battery.discharging": "正在放电",
        "flyout.battery.unknown": "未知",
        "flyout.wifi.title": "Wi-Fi",
        "flyout.wifi.connected": "已连接",
        "flyout.wifi.disconnected": "已断开",
        "flyout.wifi.refresh": "刷新",
        "flyout.cc.title": "控制中心",
        "flyout.cc.wifi": "Wi-Fi",
        "flyout.cc.bluetooth": "蓝牙",
        "flyout.cc.dark_mode": "深色模式",
        "flyout.cc.power_mode": "电源模式",
        "flyout.cc.brightness": "亮度",
        "flyout.cc.volume": "音量",
        "flyout.cc.media": "媒体控制",
        "flyout.cal.title": "日历",
        "flyout.settings.title": "设置",
        "settings.general": "常规",
        "settings.dock": "程序坞",
        "settings.menubar": "菜单栏",
        "settings.appearance": "外观",
        "settings.animations": "动画",
        "settings.widgets": "小部件",
        "settings.applications": "应用程序",
        "settings.system": "系统",
        "settings.language": "语言",
        "settings.updates": "更新",
        "settings.about": "关于",
        "switcher.quit": "退出",
        "switcher.minimize": "最小化",
        "widget.clock": "时钟",
        "widget.date": "日期",
        "widget.battery": "电池",
        "widget.system": "系统",
        "spotlight.search": "搜索",
        "launchpad.title": "启动台",
        "tray.title": "系统托盘",
        "update.available": "有可用更新",
        "update.up_to_date": "已是最新",
        "error.unsupported": "此系统不支持",
        "error.failed": "操作失败",
    },
}

_i18n_instance: I18n | None = None


def get_i18n() -> I18n:
    global _i18n_instance
    if _i18n_instance is None:
        _i18n_instance = I18n()
    return _i18n_instance


def t(key: str, **params: Any) -> str:
    return get_i18n().t(key, **params)


def set_language(language: str) -> None:
    get_i18n().set_language(language)
