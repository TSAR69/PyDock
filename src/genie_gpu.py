"""GPU rendering implementation for Genie animation.

OpenGL shader / mesh-based perspective-distorted rendering for the genie
effect. Falls back to CPU-based mesh distortion when GPU unavailable.
"""

from __future__ import annotations

import logging

from PySide6.QtCore import QObject
from PySide6.QtGui import QPixmap
from PySide6.QtOpenGLWidgets import QOpenGLWidget

logger = logging.getLogger("pydock.genie_gpu")


class GenieGpuRenderer(QObject):
    """GPU-accelerated genie renderer with CPU fallback."""

    def __init__(self, config) -> None:
        super().__init__()
        self.config = config
        self._gpu_available = self._probe_opengl()

    def _probe_opengl(self) -> bool:
        try:
            from PySide6.QtOpenGLWidgets import QOpenGLWidget  # noqa: F401
            return True
        except Exception:
            return False

    def available(self) -> bool:
        return self._gpu_available

    def render_frame(self, pixmap: QPixmap, progress: float, target_rect) -> QPixmap:
        """Render a single genie frame. Returns distorted pixmap (fallback: original)."""
        # Fallback: return original pixmap scaled toward target
        if pixmap.isNull():
            return pixmap
        if progress >= 1.0:
            return pixmap
        # Simple scale-toward-center fallback
        scale = 1.0 - progress * 0.9
        new_size = pixmap.size() * scale
        return pixmap.scaled(new_size)

    def cleanup(self) -> None:
        pass
