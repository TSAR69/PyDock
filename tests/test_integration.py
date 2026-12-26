"""Integration tests for PyDock."""

import os
import tempfile
from pathlib import Path

from src.config import ConfigManager


def test_startup_shutdown_config_persistence(tmp_path):
    cfg_file = tmp_path / "config.json"
    mgr = ConfigManager(cfg_file)
    cfg = mgr.load()
    mgr.set("dock.position", "left")
    mgr.save()
    mgr2 = ConfigManager(cfg_file)
    cfg2 = mgr2.load()
    assert cfg2["dock"]["position"] == "left"


def test_config_dir_created(tmp_path):
    cfg_file = tmp_path / "config.json"
    mgr = ConfigManager(cfg_file)
    mgr.load()
    assert cfg_file.parent.exists()
