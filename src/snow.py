"""Snow particle effects for PyDock dock."""

from __future__ import annotations

import logging
import random

from PySide6.QtCore import QPointF, QTimer, Qt
from PySide6.QtGui import QColor, QPainter

logger = logging.getLogger("pydock.snow")


class Snowflake:
    def __init__(self, width: int, height: int) -> None:
        self.x = random.uniform(0, width)
        self.y = random.uniform(-height, 0)
        self.speed = random.uniform(0.5, 2.0)
        self.size = random.uniform(1, 3)
        self.drift = random.uniform(-0.5, 0.5)

    def update(self, width: int, height: int) -> None:
        self.y += self.speed
        self.x += self.drift
        if self.y > height:
            self.y = -self.size
            self.x = random.uniform(0, width)
        if self.x < 0:
            self.x = width
        elif self.x > width:
            self.x = 0


class SnowEffect:
    def __init__(self, width: int, height: int, count: int = 40) -> None:
        self.width = width
        self.height = height
        self.flakes = [Snowflake(width, height) for _ in range(count)]
        self.enabled = True

    def update(self) -> None:
        for flake in self.flakes:
            flake.update(self.width, self.height)

    def paint(self, painter: QPainter) -> None:
        if not self.enabled:
            return
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor(255, 255, 255, 180))
        for flake in self.flakes:
            painter.drawEllipse(QPointF(flake.x, flake.y), flake.size, flake.size)

    def resize(self, width: int, height: int) -> None:
        self.width = width
        self.height = height

    def cleanup(self) -> None:
        self.flakes.clear()
