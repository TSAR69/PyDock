"""Animation tests for PyDock."""

from src.gfx import ease_cosine, ease_out_cubic, interpolate, interpolate_color
from PySide6.QtGui import QColor


def test_ease_cosine_bounds():
    assert ease_cosine(0.0) == 0.0
    assert ease_cosine(1.0) == 1.0
    assert 0.0 < ease_cosine(0.5) < 1.0


def test_interpolate():
    assert interpolate(0, 100, 0.0) == 0
    assert interpolate(0, 100, 1.0) == 100
    assert abs(interpolate(0, 100, 0.5) - 50) < 1e-9


def test_interpolate_color():
    c1 = QColor(255, 0, 0)
    c2 = QColor(0, 0, 255)
    c = interpolate_color(c1, c2, 0.5)
    assert c.red() == 127 or c.red() == 128
