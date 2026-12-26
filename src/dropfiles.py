"""File drag and drop support for PyDock."""

from __future__ import annotations

import logging

from PySide6.QtCore import QObject, QMimeData, Qt
from PySide6.QtWidgets import QWidget

logger = logging.getLogger("pydock.dropfiles")


class DropFileHandler(QObject):
    """Handles native file drag-and-drop onto dock items."""

    files_dropped = object  # signal placeholder

    def __init__(self) -> None:
        super().__init__()

    def accept_drops(self, widget: QWidget) -> None:
        widget.setAcceptDrops(True)

    def extract_file_paths(self, mime_data: QMimeData) -> list[str]:
        """Extract local file paths from QMimeData."""
        paths: list[str] = []
        if mime_data.hasUrls():
            for url in mime_data.urls():
                if url.isLocalFile():
                    paths.append(url.toLocalFile())
        return paths
