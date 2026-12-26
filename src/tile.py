"""Icon tile rendering for PyDock.

Reusable icon tiles with squircle backgrounds, running indicators,
notification badges, selection states, hover effects, and scale transformations.
"""

from __future__ import annotations

import logging
import math
from typing import Optional

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QFont, QPainter, QPainterPath, QPixmap

from .config import ConfigManager
from .gfx import ease_cosine, interpolate, squircle_path

logger = logging.getLogger("pydock.tile")


class TileState:
    """Visual state of a dock tile."""

    def __init__(self) -> None:
        self.hovered: bool = False
        self.pressed: bool = False
        self.running: bool = False
        self.selected: bool = False
        self.scale: float = 1.0
        self.badge_count: int = 0
        self.opacity: float = 1.0


class TileRenderer:
    """Renders a single dock icon tile."""

    def __init__(self, config: ConfigManager) -> None:
        self.config = config
        self.state = TileState()
        self.icon_size: int = config.get("dock.icon_size", 64)
        self._badge_font = None

    def set_icon_size(self, size: int) -> None:
        self.icon_size = size

    def squircle_path(self, rect: QRectF, radius: float) -> QPainterPath:
        return squircle_path(rect.toRect(), radius)

    def paint(
        self,
        painter: QPainter,
        rect: QRectF,
        pixmap: Optional[QPixmap],
        label: str,
    ) -> None:
        """Paint the tile at the given rect."""
        painter.save()
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, True)

        scale = self.state.scale
        radius = min(rect.width(), rect.height()) * 0.22

        # Background glass plate
        bg = QColor(255, 255, 255, int(140 * self.state.opacity))
        if self.state.hovered:
            bg = QColor(255, 255, 255, int(200 * self.state.opacity))
        if self.state.selected:
            bg = QColor(0, 122, 255, int(160 * self.state.opacity))

        tile_rect = QRectF(rect)
        # Center-scaled: if magnified, keep center position
        if scale != 1.0:
            new_w = rect.width() * scale
            new_h = rect.height() * scale
            dx = (rect.width() - new_w) / 2
            dy = (rect.height() - new_h) / 2
            tile_rect = QRectF(rect.x() + dx, rect.y() + dy, new_w, new_h)

        path = self.squircle_path(tile_rect, radius * scale)
        painter.fillPath(path, bg)

        # Border
        border = QColor(255, 255, 255, int(60 * self.state.opacity))
        if self.state.hovered:
            border = QColor(255, 255, 255, int(120 * self.state.opacity))
        pen = painter.pen()
        pen.setColor(border)
        pen.setWidthF(1.0)
        pen.setCosmetic(True)
        painter.setPen(pen)
        painter.drawPath(path)

        # Running indicator (dot at bottom)
        if self.state.running:
            dot_r = max(4, radius * 0.18 * scale)
            dot_y = tile_rect.bottom() - dot_r * 1.5
            dot_x = tile_rect.center().x()
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(QColor(0, 122, 255, int(240 * self.state.opacity)))
            painter.drawEllipse(QPointF(dot_x, dot_y), dot_r, dot_r)

        # Icon
        if pixmap and not pixmap.isNull():
            icon_r = min(tile_rect.width(), tile_rect.height()) * 0.55 * scale
            icon_size = icon_r * 2
            ix = tile_rect.center().x() - icon_size / 2
            iy = tile_rect.center().y() - icon_size / 2
            scaled = pixmap.scaled(
                int(icon_size),
                int(icon_size),
                Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.SmoothTransformation,
            )
            painter.drawPixmap(int(ix), int(iy), scaled)

        # Notification badge
        if self.state.badge_count > 0:
            badge_r = max(6, radius * 0.25 * scale)
            badge_x = tile_rect.right() - badge_r * 0.6
            badge_y = tile_rect.top() + badge_r * 0.6
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(QColor(255, 45, 45, int(240 * self.state.opacity)))
            painter.drawEllipse(QPointF(badge_x, badge_y), badge_r, badge_r)
            # Badge number
            if self._badge_font is None:
                from PySide6.QtGui import QFont as _QFont
                self._badge_font = _QFont()
                self._badge_font.setPointSizeF(max(6, badge_r * 0.75))
            painter.setFont(self._badge_font)
            painter.setPen(QColor(255, 255, 255))
            txt = str(min(self.state.badge_count, 99))
            metrics = painter.fontMetrics()
            tw = metrics.horizontalAdvance(txt)
            th = metrics.height()
            painter.drawText(
                QPointF(badge_x - tw / 2, badge_y + th / 3), txt
            )

        # Label below
        if label and self.config.get("dock.show_labels", True):
            label_y = rect.bottom() + 4
            label_h = 16
            label_rect = QRectF(rect.x(), label_y, rect.width(), label_h)
            font = painter.font()
            font.setPointSizeF(10)
            painter.setFont(font)
            painter.setPen(QColor(220, 220, 220, int(200 * self.state.opacity)))
            metrics = painter.fontMetrics()
            elided = metrics.elidedText(
                label, Qt.TextElideMode.ElideRight, int(rect.width())
            )
            painter.drawText(label_rect, Qt.AlignmentFlag.AlignCenter, elided)

        painter.restore()

    def magnified_scale(self, pointer_pos: QPointF, tile_center: QPointF, max_scale: float, falloff: float = 120.0) -> float:
        """Compute cosine-based magnification scale based on pointer distance."""
        dx = pointer_pos.x() - tile_center.x()
        dy = pointer_pos.y() - tile_center.y()
        dist = math.hypot(dx, dy)
        if dist >= falloff:
            return 1.0
        t = 1.0 - dist / falloff
        # Cosine falloff: peak at center, 1.0 at falloff distance
        t = ease_cosine(t)
        return 1.0 + (max_scale - 1.0) * t
