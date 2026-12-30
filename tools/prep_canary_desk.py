#!/usr/bin/env python3
"""Copy a board JSON into data/canary-desk-v2/db.json for the local canary desk.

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
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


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
    dest_env = (__import__("os").environ.get("LG_BOARD_DB") or "").strip()
    dest = Path(dest_env) if dest_env else ROOT / "data" / "canary-desk-v2" / "db.json"
    if not dest.is_absolute():
        dest = ROOT / dest
    dest.parent.mkdir(parents=True, exist_ok=True)
    if dest.exists() and dest.resolve() == src.resolve():
        print("refusing: source and dest are the same file", file=sys.stderr)
        return 1
    dest.write_text(json.dumps(db, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    try:
        shown = dest.relative_to(ROOT)
    except ValueError:
        shown = dest
    print(f"canary desk ready: {shown} ({len(db.get('tasks') or [])} tasks)")
    # Published Cursor Apps: no PIN file bootstrap — seats open via Cursor identity.
    import board_env

    if board_env.published_on():
        return 0
    pins = ROOT / "data" / "secrets" / "pins.json"
    env_pins = bool((__import__("os").environ.get("BOARD_PINS_JSON") or "").strip())
    if pins.exists() or env_pins:
        return 0
    # Local canary only: invent fresh PINs into the gitignored secrets dir.
    # Never bake fixed digits into source.
    import secrets as pysecrets

    def _pin() -> str:
        return f"{pysecrets.randbelow(9000) + 1000}"

    pins.parent.mkdir(parents=True, exist_ok=True)
    team = _pin()
    canary_pins = {
        "finance": _pin(),
        "manager": _pin(),
        "teamlead": _pin(),
        "designer": team,
        "art_director": team,
        "programmer": team,
        "client": _pin(),
        "superplay@lg-board": _pin(),
        "playtika@lg-board": _pin(),
        "slotomania@lg-board": _pin(),
    }
    pins.write_text(json.dumps(canary_pins, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    pins.chmod(0o600)
    note = pins.parent / "CANARY_PINS.txt"
    note.write_text(
        "Canary-local Studio PINs (gitignored). Generated on this machine — not live.\n"
        f"DL {canary_pins['finance']} · LP {canary_pins['manager']} · "
        f"TL {canary_pins['teamlead']} · team {team}\n"
        "Replace with live pins when available:\n"
        "  cp ~/lg-board/data/secrets/pins.json data/secrets/pins.json\n",
        encoding="utf-8",
    )
    print(
        "bootstrapped random canary-local PINs → data/secrets/pins.json\n"
        "  (values only in that gitignored file — not live)",
        file=sys.stderr,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
