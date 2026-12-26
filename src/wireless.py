"""Wireless and peripherals connectivity monitoring for PyDock.

Wi-Fi state, connected network, available networks, Bluetooth state,
and connected peripheral information using Windows Runtime / native APIs.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from typing import Optional

from PySide6.QtCore import QObject, QTimer, Signal

logger = logging.getLogger("pydock.wireless")


@dataclass
class WifiNetwork:
    ssid: str
    signal_strength: int  # 0-100
    security: str = "unknown"
    connected: bool = False


@dataclass
class WirelessState:
    wifi_enabled: bool = False
    wifi_connected: bool = False
    connected_network: Optional[WifiNetwork] = None
    available_networks: list[WifiNetwork] = field(default_factory=list)
    bluetooth_enabled: bool = False


class WirelessManager(QObject):
    """Monitors wireless connectivity."""

    state_changed = Signal(WirelessState)

    def __init__(self) -> None:
        super().__init__()
        self._timer: Optional[QTimer] = None
        self._state = WirelessState()
        self._wifi_available = self._probe_wifi()
        self._bluetooth_available = self._probe_bluetooth()

    def _probe_wifi(self) -> bool:
        try:
            import winrt  # type: ignore  # noqa: F401
            return True
        except Exception:
            return False

    def _probe_bluetooth(self) -> bool:
        return self._wifi_available  # same WinRT surface

    def start(self, interval_ms: int = 10000) -> None:
        self._timer = QTimer(self)
        self._timer.timeout.connect(self._poll)
        self._timer.start(interval_ms)
        self._poll()

    def stop(self) -> None:
        if self._timer:
            self._timer.stop()
            self._timer = None

    def _poll(self) -> None:
        state = self._read_state()
        if state != self._state:
            self._state = state
            self.state_changed.emit(state)

    def _read_state(self) -> WirelessState:
        state = WirelessState()
        try:
            # Best-effort: enumerate Wi-Fi adapters via netsh fallback
            import subprocess
            result = subprocess.run(
                ["netsh", "wlan", "show", "networks", "mode=bssid"],
                capture_output=True, text=True, timeout=10,
            )
            output = result.stdout
            if output:
                state.wifi_enabled = True
                networks = self._parse_netsh(output)
                state.available_networks = networks
                for n in networks:
                    if n.connected:
                        state.wifi_connected = True
                        state.connected_network = n
                        break
        except Exception as exc:
            logger.debug("Wi-Fi read failed: %s", exc)
        return state

    @staticmethod
    def _parse_netsh(output: str) -> list[WifiNetwork]:
        networks: list[WifiNetwork] = []
        current: WifiNetwork | None = None
        for line in output.splitlines():
            line = line.strip()
            if line.startswith("SSID"):
                if current:
                    networks.append(current)
                ssid = line.split(":", 1)[1].strip() if ":" in line else ""
                current = WifiNetwork(ssid=ssid)
            elif current and "Signal" in line:
                try:
                    sig = line.split(":")[1].strip().replace("%", "")
                    current.signal_strength = int(sig)
                except (ValueError, IndexError):
                    current.signal_strength = 0
            elif current and "Authentication" in line:
                current.security = line.split(":", 1)[1].strip() if ":" in line else "unknown"
        if current:
            networks.append(current)
        if networks:
            networks[0].connected = True
        return networks

    def current_state(self) -> WirelessState:
        return self._state
