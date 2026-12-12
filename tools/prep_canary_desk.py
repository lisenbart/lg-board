#!/usr/bin/env python3
"""Copy a board JSON into data/canary-desk/db.json for the local canary desk.

Live-shaped process (not LG_BOARD_MIRROR): same UI/login as production, with
constructor writes on. Does not touch data/db.json or the VPS live desk.

Run: python3 tools/prep_canary_desk.py
     python3 tools/prep_canary_desk.py --from data/live-db.json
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
        default="",
        help="JSON board to copy (default: live-db, else mirror-desk, else seed)",
    )
    args = parser.parse_args()
    if args.source:
        src = Path(args.source)
        if not src.is_absolute():
            src = ROOT / src
    else:
        candidates = (
            ROOT / "data" / "live-db.json",
            ROOT / "data" / "mirror-desk" / "db.json",
            ROOT / "data" / "seed.json",
        )
        src = next((p for p in candidates if p.exists()), None)
        if src is None:
            print("missing source board JSON", file=sys.stderr)
            return 1
    if not src.exists():
        print(f"missing source: {src}", file=sys.stderr)
        return 1
    db = json.loads(src.read_text(encoding="utf-8"))
    if not isinstance(db, dict):
        print("source is not a board object", file=sys.stderr)
        return 1
    meta = db.setdefault("meta", {})
    meta["mode"] = "canary"
    meta["driveMode"] = "read"
    meta["mirrorOf"] = str(src.relative_to(ROOT) if src.is_relative_to(ROOT) else src)
    meta["mirroredAt"] = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    meta["canaryAt"] = meta["mirroredAt"]
    dest = ROOT / "data" / "canary-desk" / "db.json"
    dest.parent.mkdir(parents=True, exist_ok=True)
    if dest.exists() and dest.resolve() == src.resolve():
        print("refusing: source and dest are the same file", file=sys.stderr)
        return 1
    dest.write_text(json.dumps(db, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"canary desk ready: {dest.relative_to(ROOT)} ({len(db.get('tasks') or [])} tasks)")
    pins = ROOT / "data" / "secrets" / "pins.json"
    env_pins = bool((__import__("os").environ.get("BOARD_PINS_JSON") or "").strip())
    if not pins.exists() and not env_pins:
        print(
            "WARNING: no PINs — login will fail.\n"
            "  Put live pins at data/secrets/pins.json (gitignored), or set BOARD_PINS_JSON.\n"
            "  Example copy from your Mac live desk:\n"
            "    cp ~/lg-board/data/secrets/pins.json data/secrets/pins.json",
            file=sys.stderr,
        )
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
