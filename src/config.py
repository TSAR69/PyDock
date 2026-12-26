"""Configuration system for PyDock.

Stores user configuration in %APPDATA%\\PyDock\\config.json with atomic saves,
backups, validation, and graceful handling of malformed or missing files.
"""

from __future__ import annotations

import json
import logging
import os
import shutil
import tempfile
from pathlib import Path
from typing import Any

logger = logging.getLogger("pydock.config")

CONFIG_DIR = Path(os.environ.get("APPDATA", Path.home())) / "PyDock"
CONFIG_FILE = CONFIG_DIR / "config.json"
BACKUP_FILE = CONFIG_DIR / "config.json.bak"


DEFAULTS: dict[str, Any] = {
    "version": 1,
    "dock": {
        "position": "bottom",
        "monitor": 0,
        "icon_size": 64,
        "magnification": True,
        "max_scale": 1.4,
        "spacing": 12,
        "transparency": 0.85,
        "auto_hide": False,
        "animation_speed": 1.0,
        "show_labels": True,
        "show_recent": True,
        "show_downloads": True,
        "max_recent": 3,
    },
    "menubar": {
        "visible": True,
        "position": "top",
        "monitor": 0,
        "transparency": 0.9,
        "auto_hide": False,
        "clock_format": "12h",
        "show_seconds": False,
    },
    "appearance": {
        "theme": "glass",
        "accent_color": "#007AFF",
        "border_color": "#FFFFFF40",
        "shadow_enabled": True,
        "reduce_motion": False,
    },
    "animations": {
        "enabled": True,
        "genie_enabled": True,
        "bounce_enabled": True,
        "magnification_enabled": True,
        "flyout_open_duration": 200,
    },
    "switcher": {
        "enabled": True,
        "replace_alt_tab": True,
        "show_windows_per_app": False,
        "show_previews": True,
    },
    "widgets": {
        "clock": {"visible": True, "x": 50, "y": 50, "size": 200},
        "date": {"visible": True, "x": 300, "y": 50, "size": 180},
        "battery": {"visible": True, "x": 550, "y": 50, "size": 160},
        "system": {"visible": True, "x": 800, "y": 50, "size": 240},
    },
    "applications": {
        "pinned": [],
        "recent": [],
        "badges": {},
    },
    "system": {
        "start_on_boot": False,
        "hide_taskbar": False,
        "fullscreen_hide": True,
        "check_updates": True,
    },
    "language": "en",
    "updates": {
        "enabled": True,
        "endpoint": "",
        "check_interval_hours": 24,
    },
    "advanced": {
        "debug_logging": False,
        "disable_graphics_capture": False,
        "disable_genie_gpu": False,
        "max_icon_cache_size": 200,
    },
}


class ConfigError(Exception):
    """Raised when configuration cannot be loaded or saved."""


class ConfigManager:
    """Central configuration manager with atomic saves and validation."""

    def __init__(self, config_file: Path | None = None) -> None:
        self.config_file = config_file or CONFIG_FILE
        self.backup_file = self.config_file.with_suffix(".json.bak")
        self._config: dict[str, Any] = {}
        self._dirty = False
        self._ensure_dir()

    def _ensure_dir(self) -> None:
        try:
            self.config_file.parent.mkdir(parents=True, exist_ok=True)
        except OSError as exc:
            logger.error("Failed to create config directory: %s", exc)
            raise ConfigError(f"Cannot create config directory: {exc}") from exc

    def load(self) -> dict[str, Any]:
        """Load configuration from disk, falling back to defaults on error."""
        if not self.config_file.exists():
            logger.info("No config file found; creating defaults")
            self._config = self._deep_copy(DEFAULTS)
            self.save()
            return self._config

        try:
            raw = self.config_file.read_text(encoding="utf-8")
            loaded = json.loads(raw)
        except (OSError, json.JSONDecodeError) as exc:
            logger.warning("Failed to read config (%s); using defaults", exc)
            self._config = self._deep_copy(DEFAULTS)
            return self._config

        if not isinstance(loaded, dict):
            logger.warning("Config root is not an object; using defaults")
            self._config = self._deep_copy(DEFAULTS)
            return self._config

        # Merge loaded values over defaults, preserving unknown keys.
        merged = self._deep_copy(DEFAULTS)
        merged = self._deep_merge(merged, loaded)
        merged = self._validate(merged)
        self._config = merged
        self._dirty = False
        logger.info("Configuration loaded from %s", self.config_file)
        return self._config

    def save(self) -> None:
        """Atomically save configuration to disk with a backup."""
        if self.config is None:
            return
        self._ensure_dir()
        tmp_fd, tmp_path = tempfile.mkstemp(
            dir=str(self.config_file.parent), suffix=".tmp"
        )
        try:
            with os.fdopen(tmp_fd, "w", encoding="utf-8") as fh:
                json.dump(self._config, fh, indent=2, ensure_ascii=False)
                fh.flush()
                os.fsync(fh.fileno())
            # Backup existing file before replacing.
            if self.config_file.exists():
                shutil.copy2(self.config_file, self.backup_file)
            os.replace(tmp_path, self.config_file)
            self._dirty = False
            logger.debug("Configuration saved to %s", self.config_file)
        except OSError as exc:
            logger.error("Failed to save configuration: %s", exc)
            try:
                os.unlink(tmp_path)
            except OSError:
                pass
            raise ConfigError(f"Cannot save configuration: {exc}") from exc

    @property
    def config(self) -> dict[str, Any]:
        return self._config

    def get(self, key_path: str, default: Any = None) -> Any:
        """Get a nested config value using dot notation (e.g. 'dock.icon_size')."""
        parts = key_path.split(".")
        node: Any = self._config
        for part in parts:
            if not isinstance(node, dict) or part not in node:
                return default
            node = node[part]
        return node

    def set(self, key_path: str, value: Any, persist: bool = True) -> None:
        """Set a nested config value using dot notation."""
        parts = key_path.split(".")
        node = self._config
        for part in parts[:-1]:
            if part not in node or not isinstance(node[part], dict):
                node[part] = {}
            node = node[part]
        node[parts[-1]] = value
        self._dirty = True
        if persist:
            self.save()

    def reload(self) -> dict[str, Any]:
        """Reload configuration from disk."""
        return self.load()

    @staticmethod
    def _deep_copy(obj: Any) -> Any:
        if isinstance(obj, dict):
            return {k: ConfigManager._deep_copy(v) for k, v in obj.items()}
        if isinstance(obj, list):
            return [ConfigManager._deep_copy(v) for v in obj]
        return obj

    @staticmethod
    def _deep_merge(defaults: dict[str, Any], loaded: dict[str, Any]) -> dict[str, Any]:
        result = dict(defaults)
        for key, value in loaded.items():
            if (
                key in result
                and isinstance(result[key], dict)
                and isinstance(value, dict)
            ):
                result[key] = ConfigManager._deep_merge(result[key], value)
            else:
                result[key] = value
        return result

    @staticmethod
    def _validate(config: dict[str, Any]) -> dict[str, Any]:
        """Ensure required keys exist with sensible types; fill missing from defaults."""
        dock = config.setdefault("dock", {})
        dock.setdefault("position", "bottom")
        if dock["position"] not in ("bottom", "left", "right"):
            dock["position"] = "bottom"
        dock.setdefault("icon_size", 64)
        dock.setdefault("magnification", True)
        dock.setdefault("max_scale", 1.4)
        dock.setdefault("spacing", 12)
        dock.setdefault("transparency", 0.85)
        dock.setdefault("auto_hide", False)
        dock.setdefault("animation_speed", 1.0)
        dock.setdefault("show_labels", True)
        dock.setdefault("show_recent", True)
        dock.setdefault("show_downloads", True)
        dock.setdefault("max_recent", 3)

        menubar = config.setdefault("menubar", {})
        menubar.setdefault("visible", True)
        menubar.setdefault("position", "top")
        menubar.setdefault("transparency", 0.9)
        menubar.setdefault("auto_hide", False)

        appearance = config.setdefault("appearance", {})
        appearance.setdefault("theme", "glass")
        appearance.setdefault("reduce_motion", False)

        animations = config.setdefault("animations", {})
        animations.setdefault("enabled", True)
        animations.setdefault("genie_enabled", True)
        animations.setdefault("bounce_enabled", True)

        switcher = config.setdefault("switcher", {})
        switcher.setdefault("enabled", True)
        switcher.setdefault("replace_alt_tab", True)

        system = config.setdefault("system", {})
        system.setdefault("start_on_boot", False)
        system.setdefault("hide_taskbar", False)
        system.setdefault("fullscreen_hide", True)
        system.setdefault("check_updates", True)

        config.setdefault("language", "en")
        config.setdefault("version", 1)
        return config
