"""Configuration tests for PyDock."""

import json
import os
import tempfile
from pathlib import Path

import pytest

from src.config import ConfigManager, DEFAULTS, ConfigError


@pytest.fixture
def tmp_config_path(tmp_path):
    return tmp_path / "config.json"


def test_first_run_creates_defaults(tmp_config_path):
    mgr = ConfigManager(tmp_config_path)
    cfg = mgr.load()
    assert cfg == DEFAULTS
    assert tmp_config_path.exists()


def test_valid_config_loading(tmp_config_path):
    tmp_config_path.write_text(json.dumps({"dock": {"position": "left"}}))
    mgr = ConfigManager(tmp_config_path)
    cfg = mgr.load()
    assert cfg["dock"]["position"] == "left"
    assert cfg["dock"]["icon_size"] == DEFAULTS["dock"]["icon_size"]


def test_invalid_json_uses_defaults(tmp_config_path):
    tmp_config_path.write_text("{not valid json")
    mgr = ConfigManager(tmp_config_path)
    cfg = mgr.load()
    assert cfg == DEFAULTS


def test_missing_keys_filled_from_defaults(tmp_config_path):
    tmp_config_path.write_text(json.dumps({"version": 1}))
    mgr = ConfigManager(tmp_config_path)
    cfg = mgr.load()
    assert cfg["dock"]["position"] == "bottom"


def test_atomic_save(tmp_config_path):
    mgr = ConfigManager(tmp_config_path)
    mgr.load()
    mgr.set("dock.icon_size", 96)
    saved = json.loads(tmp_config_path.read_text())
    assert saved["dock"]["icon_size"] == 96


def test_persistence_across_reload(tmp_config_path):
    mgr = ConfigManager(tmp_config_path)
    mgr.load()
    mgr.set("language", "id")
    mgr2 = ConfigManager(tmp_config_path)
    cfg = mgr2.load()
    assert cfg["language"] == "id"


def test_backup_created_on_save(tmp_config_path):
    mgr = ConfigManager(tmp_config_path)
    mgr.load()
    mgr.set("dock.position", "right")
    backup = tmp_config_path.with_suffix(".json.bak")
    assert backup.exists()


def test_get_set_dot_notation(tmp_config_path):
    mgr = ConfigManager(tmp_config_path)
    mgr.load()
    mgr.set("dock.icon_size", 48)
    assert mgr.get("dock.icon_size") == 48
    assert mgr.get("dock.missing", "fallback") == "fallback"


def test_invalid_position_corrected(tmp_config_path):
    tmp_config_path.write_text(json.dumps({"dock": {"position": "invalid"}}))
    mgr = ConfigManager(tmp_config_path)
    cfg = mgr.load()
    assert cfg["dock"]["position"] == "bottom"


def test_unknown_keys_preserved(tmp_config_path):
    tmp_config_path.write_text(json.dumps({"custom_key": "custom_value"}))
    mgr = ConfigManager(tmp_config_path)
    cfg = mgr.load()
    assert cfg["custom_key"] == "custom_value"
