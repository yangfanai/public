#!/usr/bin/env python3
"""Copy the canonical agent catalog into the GitHub Pages artifact."""

from __future__ import annotations

import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "agent-catalog.json"
TARGET = ROOT / "docs" / "catalog.json"


def main() -> int:
    catalog = json.loads(SOURCE.read_text(encoding="utf-8"))
    TARGET.parent.mkdir(parents=True, exist_ok=True)
    TARGET.write_text(json.dumps(catalog, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"CATALOG BUILT: {len(catalog.get('packages', []))} packages")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
