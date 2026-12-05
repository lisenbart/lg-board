#!/usr/bin/env python3
"""Copy seed (or a given db) into data/mirror-desk/db.json for local mirror runs.

Does not touch data/db.json. The folder is gitignored.
Run: python3 tools/prep_mirror_desk.py
     python3 tools/prep_mirror_desk.py --from data/seed.json
"""
from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--from",
        dest="source",
        default=str(ROOT / "data" / "seed.json"),
        help="JSON board to copy (default: data/seed.json)",
    )
    args = parser.parse_args()
    src = Path(args.source)
    if not src.is_absolute():
        src = ROOT / src
    if not src.exists():
        print(f"missing source: {src}", file=sys.stderr)
        return 1
    db = json.loads(src.read_text(encoding="utf-8"))
    if not isinstance(db, dict):
        print("source is not a board object", file=sys.stderr)
        return 1
    meta = db.setdefault("meta", {})
    meta["mode"] = "mirror"
    meta["driveMode"] = "read"
    meta["mirrorOf"] = str(src.relative_to(ROOT) if src.is_relative_to(ROOT) else src)
    meta["mirroredAt"] = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    dest = ROOT / "data" / "mirror-desk" / "db.json"
    dest.parent.mkdir(parents=True, exist_ok=True)
    if dest.exists() and dest.resolve() == src.resolve():
        print("refusing: source and dest are the same file", file=sys.stderr)
        return 1
    dest.write_text(json.dumps(db, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"mirror desk ready: {dest.relative_to(ROOT)} ({len(db.get('tasks') or [])} tasks)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
