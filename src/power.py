"""Power management for PyDock.

Retrieves battery status, capacities, cycle count, and power consumption
estimates using Windows power APIs and optional NVML for GPU power.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass
from typing import Optional

from PySide6.QtCore import QObject, QTimer, Signal

logger = logging.getLogger("pydock.power")


@dataclass
class BatteryInfo:
    """Battery information with measured vs estimated distinction."""

    percentage: Optional[int] = None
    charging: bool = False
    ac_online: bool = False
    remaining_seconds: Optional[int] = None
    design_capacity_mwh: Optional[int] = None
    full_charge_capacity_mwh: Optional[int] = None
    cycle_count: Optional[int] = None
    power_draw_watts: Optional[float] = None
    power_source: str = "estimated"  # "measured" or "estimated"


@dataclass
class SystemPowerInfo:
    """Total system power consumption information."""

    battery_power_watts: Optional[float] = None
    cpu_package_power_watts: Optional[float] = None
    gpu_power_watts: Optional[float] = None
    total_discharge_watts: Optional[float] = None
    power_source: str = "estimated"


class PowerManager(QObject):
    """Monitors battery and system power."""

    battery_changed = Signal(BatteryInfo)
    system_power_changed = Signal(SystemPowerInfo)

    def __init__(self) -> None:
        super().__init__()
        self._timer: Optional[QTimer] = None
        self._nvml_available = self._probe_nvml()
        self._last_battery = BatteryInfo()
        self._interval_ms = 5000

    def _probe_nvml(self) -> bool:
        try:
            import pynvml  # type: ignore  # noqa: F401
            return True
        except Exception:
            return False

    def start(self, interval_ms: int = 5000) -> None:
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
        info = self._read_battery()
        if info != self._last_battery:
            self._last_battery = info
            self.battery_changed.emit(info)
        sys_power = self._read_system_power()
        self.system_power_changed.emit(sys_power)

    def _read_battery(self) -> BatteryInfo:
        info = BatteryInfo()
        try:
            import psutil
            batt = psutil.sensors_battery()
            if batt is not None:
                info.percentage = int(batt.percent) if batt.percent is not None else None
                info.charging = bool(batt.power_plugged)
                info.ac_online = bool(batt.power_plugged)
                info.power_source = "measured"
                if batt.secsleft is not None and batt.secsleft >= 0:
                    info.remaining_seconds = int(batt.secsleft)
        except Exception as exc:
            logger.debug("psutil battery read failed: %s", exc)
        # Try Windows power APIs for capacity / cycle count
        try:
            import ctypes
            from ctypes import wintypes
            # BEST EFFORT: attempt to read battery info via WMI if available
            try:
                import wmi  # type: ignore
                c = wmi.WMI(namespace="root\\wmi")
                for b in c.BatteryStaticData():
                    info.design_capacity_mwh = int(getattr(b, "DesignedCapacity", 0) or 0)
                    info.full_charge_capacity_mwh = int(getattr(b, "FullChargedCapacity", 0) or 0)
                    break
                for b in c.BatteryCycleCount():
                    info.cycle_count = int(getattr(b, "CycleCount", 0) or 0)
                    break
            except Exception:
                pass
        except Exception as exc:
            logger.debug("WMI battery read failed: %s", exc)
        return info

    def _read_system_power(self) -> SystemPowerInfo:
        info = SystemPowerInfo()
        # Estimate discharge power from battery if percentage known
        try:
            import psutil
            batt = psutil.sensors_battery()
            if batt is not None and batt.percent is not None and not batt.power_plugged:
                info.battery_power_watts = 10.0  # rough estimate placeholder
                info.power_source = "estimated"
        except Exception:
            pass
        # GPU power via NVML
        if self._nvml_available:
            try:
                import pynvml  # type: ignore
                pynvml.nvmlInit()
                handle = pynvml.nvmlDeviceGetHandleByIndex(0)
                power = pynvml.nvmlDeviceGetPowerUsage(handle)  # milliwatts
                info.gpu_power_watts = power / 1000.0
            except Exception as exc:
                logger.debug("NVML read failed: %s", exc)
        return info

    def current_battery(self) -> BatteryInfo:
        return self._last_battery
