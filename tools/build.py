"""PyInstaller build script for PyDock."""

from __future__ import annotations

import PyInstaller.__main__  # type: ignore
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MAIN = ROOT / "src" / "main.py"
ICON = ROOT / "assets" / "icons" / "app.ico"


def build() -> None:
    args = [
        str(MAIN),
        "--name=PyDock",
        "--onedir",
        "--windowed",
        "--noconsole",
        f"--distpath={ROOT / 'dist'}",
        f"--workpath={ROOT / 'build'}",
        f"--specpath={ROOT / 'build'}",
        "--collect-all=PySide6",
        "--collect-all=win32com",
        "--collect-all=psutil",
    ]
    if ICON.exists():
        args.append(f"--icon={ICON}")
    PyInstaller.__main__.run(args)


if __name__ == "__main__":
    build()
