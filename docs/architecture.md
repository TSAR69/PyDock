# PyDock Architecture

PyDock is a modular, event-driven desktop application for Windows 11 that
recreates the macOS dock and menu bar experience.

## Central Controller

`ApplicationController` (src/main.py) owns the application lifecycle and
holds references to all managers:

- ConfigManager — configuration persistence
- DisplayManager — multi-monitor detection
- ShellManager — window enumeration and activation
- DockManager — the floating dock
- MenuBarManager — top menu bar
- FlyoutManager — shared flyout framework
- WindowManager — window associations
- AnimationManager — centralized animation engine
- PowerManager — battery and system power
- WirelessManager — Wi-Fi/Bluetooth state
- WidgetManager — desktop widgets
- SwitcherManager — Alt+Tab replacement
- TrayManager — notification-area icons
- UpdateManager — update checking

## Communication

Modules communicate through Qt signals and an internal event bus. Background
workers never touch Qt widgets directly; they emit signals queued to the UI
thread.

## Module Responsibilities

| Module | Responsibility |
|--------|---------------|
| config.py | JSON config with atomic saves and backups |
| shell.py | Windows shell/window management |
| dock.py | Floating dock with magnification |
| tile.py | Icon tile rendering |
| gfx.py | Graphics drawing helpers |
| display.py | Multi-monitor support |
| apps.py | Application discovery |
| menubar.py | Top menu bar |
| flyout.py | Shared flyout framework |
| fly_*.py | Individual flyouts |
| switcher.py | Application switcher |
| widgets.py | Desktop widgets |
| widget_data.py | Widget data layer |
| widget_cfg.py | Widget configuration |
| power.py | Power management |
| wireless.py | Wireless connectivity |
| badges.py | Notification badges |
| tray.py | System tray |
| taskbar.py | AppBar integration |
| genie.py | Genie animation state machine |
| genie_gpu.py | Genie GPU rendering |
| backdrop.py | Live glass background |
| spotlight.py | Global search |
| launchpad.py | App launcher |
| fan.py | Window fan previews |
| picker.py | Window picker |
| dropfiles.py | Drag and drop |
| menu.py | Context menus |
| sysctl.py | System control |
| winkey.py | Keyboard integration |
| ai_usage.py | AI usage monitoring |
| update.py | Update system |
| hang.py | Hang detection |
| i18n.py | Internationalization |
| snow.py | Snow effects |
| dock_snow.py | Dock snow integration |
