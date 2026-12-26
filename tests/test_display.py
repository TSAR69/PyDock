"""Display tests for PyDock."""

from src.display import DisplayManager, MonitorInfo


def test_display_manager_creation():
    dm = DisplayManager()
    monitors = dm.monitors()
    assert isinstance(monitors, list)


def test_monitor_info_defaults():
    m = MonitorInfo(
        name="Test",
        geometry=None,
        available_geometry=None,
        scale=1.0,
        primary=True,
        orientation="landscape",
        dpi=96,
    )
    assert m.primary is True
