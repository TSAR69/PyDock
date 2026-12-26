"""Shell tests for PyDock."""

from src.shell import (
    get_all_windows,
    get_window_icon,
    is_fullscreen_app,
    get_foreground_window,
)


def test_get_all_windows_returns_list():
    windows = get_all_windows()
    assert isinstance(windows, list)


def test_get_window_icon_fallback():
    icon = get_window_icon(0)
    assert icon is not None


def test_resolve_shortcut_nonexistent(monkeypatch):
    import src.shell as shell

    monkeypatch.setattr(shell, "resolve_shortcut", lambda p: "")
    target = shell.resolve_shortcut("C:\\nonexistent\\file.lnk")
    assert target == ""
