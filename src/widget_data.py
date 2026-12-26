"""Widget data layer for PyDock.

CPU, RAM, disk, battery, time, and date data with background workers and caching.
"""

from __future__ import annotations

import logging
import threading
import time as _time
from dataclasses import dataclass, field
from datetime import datetime

from PySide6.QtCore import QObject, QTimer, Signal

logger = logging.getLogger("pydock.widget_data")


@dataclass
class WidgetData:
    cpu: float = 0.0
    ram: float = 0.0
    disk: float = 0.0
    battery: int = 0
    charging: bool = False
    time: str = ""
    date: str = ""
    updated_at: float = field(default_factory=_time.time)


class WidgetDataManager(QObject):
    """Provides cached system data for widgets."""

    data_changed = Signal(WidgetData)

    def __init__(self) -> None:
        super().__init__()
        self._data = WidgetData()
        self._lock = threading.Lock()
        self._timer: QTimer | None = None
        self._interval_ms = 2000

    def start(self, interval_ms: int = 2000) -> None:
        self._interval_ms = interval_ms
        self._timer = QTimer(self)
        self._timer.timeout.connect(self._poll)
        self._timer.start(interval_ms)
        self._poll()

    def stop(self) -> None:
        if self._timer:
            self._timer.stop()
            self._timer = None

    def _poll(self) -> None:
        data = self._read()
        with self._lock:
            self._data = data
        self.data_changed.emit(data)

    def _read(self) -> WidgetData:
        data = WidgetData()
        try:
            import psutil
            data.cpu = round(psutil.cpu_percent(interval=0.1), 1)
            mem = psutil.virtual_memory()
            data.ram = round(mem.percent, 1)
            disk = psutil.disk_usage("/")
            data.disk = round(disk.percent, 1)
            batt = psutil.sensors_battery()
            if batt:
                data.battery = int(batt.percent or 0)
                data.charging = bool(batt.power_plugged)
        except Exception as exc:
            logger.debug("Failed to read widget data: %s", exc)
        now = datetime.now()
        data.time = now.strftime("%H:%M")
        data.date = now.strftime("%A, %B %d")
        data.updated_at = _time.time()
        return data

    def current(self) -> dict:
        with self._lock:
            d = self._data
        return {
            "cpu": d.cpu,
            "ram": d.ram,
            "disk": d.disk,
            "battery": d.battery,
            "charging": d.charging,
            "time": d.time,
            "date": d.date,
        }
