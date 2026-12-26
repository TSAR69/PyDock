# PyDock

macOS-style desktop environment enhancement for Windows 11.

A floating dock, top menu bar, desktop widgets, application switcher,
flyouts, and system integration — built primarily in Python with PySide6.

## Features

- macOS-style floating dock with magnification
- Top menu bar with active application and system indicators
- Translucent glass surfaces with live background capture
- Application switcher (Alt+Tab replacement)
- Desktop widgets: clock, date, battery, system metrics
- Flyouts: battery, Wi-Fi, Control Center, calendar, settings, tray, AI
- Launchpad (full-screen app launcher) and Spotlight (Alt+Space)
- Genie minimize/restore animation
- System tray integration and notification badges
- Persistent JSON configuration
- Internationalization (English, Indonesian, Simplified Chinese)

## Requirements

- Windows 11, x64
- Python 3.12+
- Dependencies: see `requirements.txt`

## Installation

```powershell
pip install -r requirements.txt
```

## Running

From the PyDock directory:

```powershell
python -m src.main
```

Or:

```powershell
run_pydock.bat
```

## Configuration

Stored at `%APPDATA%\PyDock\config.json`. See `config.example.json` for all
available settings. Settings persist across restarts.

## Development

```powershell
pip install -r requirements.txt
pytest tests/
```

## Build

```powershell
python tools/build.py
```

Produces a distributable directory under `dist/`.

## Known Limitations

- Some native features (Wi-Fi control, Bluetooth, volume) require optional
  packages (pycaw, wmi) and degrade gracefully when unavailable.
- Windows Graphics Capture requires WinRT support.
- Genie GPU rendering falls back to CPU mesh distortion when OpenGL is
  unavailable.
- Update checking requires a configured release endpoint.

## Privacy

- No telemetry or analytics by default.
- No network access unless update checking is explicitly enabled.
- AI usage monitoring reads only local session logs and never uploads data.
- No credentials are collected or stored.

See `docs/` for architecture, features, and troubleshooting.
