"""AI usage monitoring for PyDock.

Optional local monitoring of Claude Code and Codex session logs.
No data is transmitted externally.
"""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Optional

from PySide6.QtCore import QObject, Signal

logger = logging.getLogger("pydock.ai_usage")


class AiUsageMonitor(QObject):
    """Monitors local AI tool usage."""

    usage_changed = Signal(dict)

    def __init__(self, config, enabled: bool = True) -> None:
        super().__init__()
        self.config = config
        self.enabled = enabled
        self._session_data: dict = {}

    def scan_local_logs(self) -> dict:
        """Read local AI session logs (read-only). Returns usage stats."""
        stats = {
            "claude_tokens": 0,
            "codex_tokens": 0,
            "sessions": [],
            "available": False,
        }
        if not self.enabled:
            return stats
        try:
            claude_dir = Path.home() / ".claude" / "logs"
            if claude_dir.exists():
                stats["available"] = True
        except Exception as exc:
            logger.debug("AI log scan failed: %s", exc)
        self._session_data = stats
        self.usage_changed.emit(stats)
        return stats

    def current_stats(self) -> dict:
        return dict(self._session_data)
