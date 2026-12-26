"""Release helper for PyDock."""

from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(8192), b""):
            h.update(chunk)
    return h.hexdigest()


def main() -> int:
    dist = ROOT / "dist"
    if not dist.exists():
        print("No dist/ directory found. Run tools/build.py first.")
        return 1
    print("Release artifacts:")
    for p in sorted(dist.rglob("*")):
        if p.is_file():
            print(f"  {p.relative_to(dist)}  sha256={sha256_file(p)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
