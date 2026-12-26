# PyDock Troubleshooting

## Application will not start

- Ensure Python 3.12+ is installed.
- Install dependencies: `pip install -r requirements.txt`
- Run from the PyDock directory: `python -m src.main` or `run_pydock.bat`
- Check %APPDATA%\PyDock\pydock.log for errors.

## Dock does not appear

- Verify configuration dock.position and dock.monitor are valid.
- Check that another instance is not already running (single-instance mutex).

## Magnification not working

- Ensure animations.enabled and animations.magnification_enabled are true.
- Move the mouse pointer over dock icons.

## Windows taskbar hidden

- PyDock restores the taskbar on clean shutdown via atexit.
- If the taskbar remains hidden, restart Explorer or re-run PyDock.

## Native features unavailable

- Wi-Fi, Bluetooth, volume, brightness depend on available Windows APIs.
- PyDock degrades gracefully and reports unsupported features.

## Logs

- %APPDATA%\PyDock\pydock.log
