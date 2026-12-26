"""Graphics engine for PyDock.

Provides reusable QPainter-based drawing helpers for rounded rectangles,
squircles, glass surfaces, borders, shadows, gradients, icon rendering,
alpha blending, text rendering, clipping, and animation interpolation.
"""

from __future__ import annotations

import logging
import math
from typing import Callable

from PySide6.QtCore import QEasingCurve, QPoint, QRect, QSize, Qt
from PySide6.QtGui import (
    QBrush,
    QColor,
    QConicalGradient,
    QFont,
    QFontMetrics,
    QLinearGradient,
    QPainter,
    QPainterPath,
    QPen,
    QPixmap,
    QRadialGradient,
)

logger = logging.getLogger("pydock.gfx")


def squircle_path(rect: QRect, radius: float) -> QPainterPath:
    """Return a squircle (rounded square) path for the given rect."""
    path = QPainterPath()
    path.addRoundedRect(rect, radius, radius)
    return path


def rounded_rect_path(rect: QRect, radius: float) -> QPainterPath:
    """Return a rounded rectangle path."""
    return squircle_path(rect, radius)


def draw_glass_surface(
    painter: QPainter,
    rect: QRect,
    radius: float,
    color: QColor,
    border_color: QColor | None = None,
    border_width: float = 1.0,
) -> None:
    """Draw a translucent glass surface with optional border."""
    painter.save()
    painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
    path = squircle_path(rect, radius)
    painter.setClipPath(path)
    painter.fillPath(path, color)
    if border_color is not None and border_width > 0:
        pen = QPen(border_color, border_width)
        pen.setCosmetic(True)
        painter.setPen(pen)
        painter.drawPath(path)
    painter.restore()


def draw_shadow(
    painter: QPainter,
    rect: QRect,
    radius: float,
    offset: QPoint = QPoint(0, 4),
    blur: float = 12.0,
    color: QColor = QColor(0, 0, 0, 80),
) -> None:
    """Draw a drop shadow behind a rounded rect."""
    painter.save()
    painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
    shadow_rect = QRect(rect).translated(offset)
    path = squircle_path(shadow_rect, radius)
    # Multiple layers for soft shadow
    for i in range(1, 5):
        alpha = max(0, color.alpha() - i * 18)
        layer_color = QColor(color.red(), color.green(), color.blue(), alpha)
        layer_rect = QRect(rect).translated(offset)
        layer_rect.adjust(-i, -i, i, i)
        layer_path = squircle_path(layer_rect, radius + i)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(layer_color)
        painter.drawPath(layer_path)
    painter.restore()


def draw_gradient_rect(
    painter: QPainter,
    rect: QRect,
    colors: list[QColor],
    vertical: bool = True,
    radius: float | None = None,
) -> None:
    """Draw a gradient-filled rectangle."""
    painter.save()
    painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
    if vertical:
        gradient = QLinearGradient(rect.topLeft(), rect.bottomLeft())
    else:
        gradient = QLinearGradient(rect.topLeft(), rect.topRight())
    steps = len(colors) - 1 or 1
    for i, color in enumerate(colors):
        gradient.setColorAt(i / steps, color)
    if radius is not None:
        path = squircle_path(rect, radius)
        painter.setClipPath(path)
    painter.fillRect(rect, gradient)
    painter.restore()


def draw_icon(
    painter: QPainter,
    rect: QRect,
    pixmap: QPixmap,
    scale: float = 1.0,
    center: bool = True,
) -> None:
    """Draw a pixmap icon scaled to fit within rect."""
    if pixmap.isNull():
        return
    painter.save()
    painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, True)
    scaled_size = QSize(
        int(pixmap.width() * scale), int(pixmap.height() * scale)
    )
    target = QSize(rect.width(), rect.height())
    scaled = pixmap.scaled(
        scaled_size,
        Qt.AspectRatioMode.KeepAspectRatio,
        Qt.TransformationMode.SmoothTransformation,
    )
    if center:
        x = rect.x() + (rect.width() - scaled.width()) // 2
        y = rect.y() + (rect.height() - scaled.height()) // 2
    else:
        x, y = rect.x(), rect.y()
    painter.drawPixmap(x, y, scaled)
    painter.restore()


def draw_text(
    painter: QPainter,
    rect: QRect,
    text: str,
    font: QFont,
    color: QColor,
    alignment: Qt.AlignmentFlag = Qt.AlignmentFlag.AlignCenter,
    elide: bool = True,
) -> None:
    """Draw text within a rect, optionally eliding to fit."""
    painter.save()
    painter.setFont(font)
    painter.setPen(color)
    if elide:
        metrics = QFontMetrics(font)
        elided = metrics.elidedText(
            text, Qt.TextElideMode.ElideRight, rect.width()
        )
    else:
        elided = text
    painter.drawText(rect, alignment, elided)
    painter.restore()


def ease_cosine(t: float) -> float:
    """Cosine-based ease-in-out interpolation (0 to 1)."""
    return (1 - math.cos(t * math.pi)) / 2


def ease_out_cubic(t: float) -> float:
    """Cubic ease-out interpolation."""
    return 1 - pow(1 - t, 3)


def interpolate(start: float, end: float, t: float, easing: Callable[[float], float] | None = None) -> float:
    """Interpolate between start and end using t (0-1) and optional easing."""
    if easing is None:
        easing = ease_cosine
    t = max(0.0, min(1.0, t))
    return start + (end - start) * easing(t)


def interpolate_color(c1: QColor, c2: QColor, t: float) -> QColor:
    """Interpolate between two colors."""
    t = max(0.0, min(1.0, t))
    return QColor(
        int(c1.red() + (c2.red() - c1.red()) * t),
        int(c1.green() + (c2.green() - c1.green()) * t),
        int(c1.blue() + (c2.blue() - c1.blue()) * t),
        int(c1.alpha() + (c2.alpha() - c1.alpha()) * t),
    )


def premultiply_alpha(pixmap: QPixmap) -> QPixmap:
    """Return a premultiplied-alpha version of the pixmap."""
    image = pixmap.toImage()
    image = image.convertToFormat(image.format().PremultipliedAlpha if hasattr(image.format(), 'PremultipliedAlpha') else image.format())
    return QPixmap.fromImage(image)
