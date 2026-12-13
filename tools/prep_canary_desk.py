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
    if pins.exists() or env_pins:
        return 0
    # Cloud / fresh VM: no live pins and no BOARD_PINS_JSON. Bootstrap canary-only
    # credentials into the gitignored secrets dir so Studio login works locally.
    # These are NOT live desk PINs — replace with a copy from Mac/VPS when you have one.
    pins.parent.mkdir(parents=True, exist_ok=True)
    canary_pins = {
        "finance": "9101",
        "manager": "9102",
        "teamlead": "9103",
        "designer": "9104",
        "art_director": "9104",
        "programmer": "9104",
        "client": "9105",
        "superplay@lg-board": "9105",
        "playtika@lg-board": "9106",
        "slotomania@lg-board": "9107",
    }
    pins.write_text(json.dumps(canary_pins, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    pins.chmod(0o600)
    note = pins.parent / "CANARY_PINS.txt"
    note.write_text(
        "Canary-local Studio PINs (gitignored). Not the live board.\n"
        "DL 9101 · LP 9102 · TL 9103 · MD/AD/DEV 9104\n"
        "Client SuperPlay 9105 · Playtika 9106 · Slotomania 9107\n"
        "Replace with live pins when available:\n"
        "  cp ~/lg-board/data/secrets/pins.json data/secrets/pins.json\n",
        encoding="utf-8",
    )
    print(
        "bootstrapped canary-local PINs → data/secrets/pins.json\n"
        "  DL 9101 · LP 9102 · TL 9103 · team 9104 · clients 9105–9107\n"
        "  (not live — see data/secrets/CANARY_PINS.txt)",
        file=sys.stderr,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
