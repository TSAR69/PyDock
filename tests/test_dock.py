"""Dock tests for PyDock."""

from src.dock import DockItem, DockManager, DockWindow
from src.tile import TileRenderer
from PySide6.QtCore import QPointF


def test_item_creation():
    item = DockItem(id="app:test", kind="app", label="Test")
    assert item.id == "app:test"
    assert item.kind == "app"


def test_item_kinds():
    for kind in ("app", "recent", "trash", "downloads", "separator"):
        item = DockItem(id=f"{kind}:x", kind=kind, label="x")
        assert item.kind == kind


def test_tile_renderer_scale():
    from src.config import ConfigManager
    cfg = ConfigManager()
    cfg.load()
    r = TileRenderer(cfg)
    assert r.state.scale == 1.0
    r.state.scale = 1.4
    assert r.state.scale == 1.4


def test_magnification_calculation():
    from src.config import ConfigManager
    cfg = ConfigManager()
    cfg.load()
    r = TileRenderer(cfg)
    # pointer at center
    scale = r.magnified_scale(QPointF(0, 0), QPointF(0, 0), 1.4)
    assert abs(scale - 1.4) < 1e-9
    # pointer far away
    scale = r.magnified_scale(QPointF(1000, 1000), QPointF(0, 0), 1.4)
    assert abs(scale - 1.0) < 1e-9
