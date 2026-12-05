#!/usr/bin/env python3
"""Refresh mirror / canary / preview desks from a board JSON (ideally live db.json).

Does not write the live VPS db. Gitignored buffers:
  data/mirror-desk/db.json
  data/canary-desk/db.json

Also regenerates committed test packs (scrubbed):
  data/seed.json
  public/assets/preview-state.json

Examples:
  python3 tools/refresh_test_desk.py --from data/db.json
  python3 tools/refresh_test_desk.py --from /path/to/live-db.json
  python3 tools/refresh_test_desk.py --from data/live-db.json --skip-seed
"""
from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import constructor_io  # noqa: E402

DROP_PERSON = constructor_io._SAMPLE_DROP | {
    "clientRateUsd",
    "designerRateUsd",
    "managerRateUsd",
    "taxPct",
    "shiftHours",
}


def _utc() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _load(path: Path) -> dict:
    db = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(db, dict):
        raise SystemExit(f"not a board object: {path}")
    if not isinstance(db.get("tasks"), list):
        raise SystemExit(f"board has no tasks list: {path}")
    return db


def _scrub_board(db: dict) -> dict:
    """Drop payroll / bank / pin fields; keep seats, statuses, hours."""
    out = json.loads(json.dumps(db))
    people = []
    for row in out.get("people") or []:
        if not isinstance(row, dict):
            continue
        people.append({k: v for k, v in row.items() if k not in DROP_PERSON})
    out["people"] = people
    meta = out.setdefault("meta", {})
    for key in list(meta.keys()):
        if key in DROP_PERSON or key.startswith("drive"):
            # Keep drive folder links out of the committed seed/preview packs.
            if key.startswith("drive") or key in DROP_PERSON:
                meta.pop(key, None)
    return out


def _write_json(path: Path, db: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(db, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def _desk_copy(db: dict, dest: Path, *, mode: str, source: str) -> None:
    out = json.loads(json.dumps(db))
    meta = out.setdefault("meta", {})
    meta["mode"] = mode
    meta["driveMode"] = "read" if mode == "mirror" else meta.get("driveMode") or "read"
    meta["mirrorOf"] = source
    meta["mirroredAt"] = _utc()
    if mode == "canary":
        meta["canaryAt"] = _utc()
    if mode == "preview":
        meta["preview"] = True
        meta["driveMode"] = "off"
    _write_json(dest, out)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--from",
        dest="source",
        default=str(ROOT / "data" / "db.json"),
        help="Board JSON to copy (default: data/db.json)",
    )
    parser.add_argument("--skip-seed", action="store_true", help="Do not rewrite data/seed.json")
    parser.add_argument(
        "--skip-preview",
        action="store_true",
        help="Do not rewrite public/assets/preview-state.json",
    )
    args = parser.parse_args()
    src = Path(args.source)
    if not src.is_absolute():
        src = ROOT / src
    if not src.exists():
        print(f"missing source: {src}", file=sys.stderr)
        print(
            "Copy live db first, e.g.\n"
            "  scp board:~/lg-board/data/db.json data/live-db.json\n"
            "  python3 tools/refresh_test_desk.py --from data/live-db.json",
            file=sys.stderr,
        )
        return 1

    raw = _load(src)
    rel = str(src.relative_to(ROOT) if src.is_relative_to(ROOT) else src)
    tasks = len(raw.get("tasks") or [])
    people = len(raw.get("people") or [])
    print(f"source {rel}: {tasks} tasks, {people} people")

    _desk_copy(raw, ROOT / "data" / "mirror-desk" / "db.json", mode="mirror", source=rel)
    print("wrote data/mirror-desk/db.json")
    _desk_copy(raw, ROOT / "data" / "canary-desk" / "db.json", mode="canary", source=rel)
    print("wrote data/canary-desk/db.json")

    scrubbed = _scrub_board(raw)
    if not args.skip_seed:
        seed = json.loads(json.dumps(scrubbed))
        seed.setdefault("meta", {})["mode"] = "mirror"
        seed["meta"]["driveMode"] = "read"
        seed["meta"]["refreshedFrom"] = rel
        seed["meta"]["refreshedAt"] = _utc()
        _write_json(ROOT / "data" / "seed.json", seed)
        print("wrote data/seed.json (scrubbed)")

    if not args.skip_preview:
        preview = json.loads(json.dumps(scrubbed))
        meta = preview.setdefault("meta", {})
        meta["mode"] = "preview"
        meta["preview"] = True
        meta["driveMode"] = "off"
        meta["refreshedFrom"] = rel
        meta["refreshedAt"] = _utc()
        # preview pack keeps people emails for seat labels; drop rates already scrubbed
        _write_json(ROOT / "public" / "assets" / "preview-state.json", preview)
        print("wrote public/assets/preview-state.json (scrubbed)")

    if not args.skip_seed:
        # Constructor lab static pack tracks seed.json.
        pack = constructor_io.sample_pack()
        _write_json(ROOT / "public" / "constructor" / "sample.json", pack)
        print("wrote public/constructor/sample.json")

    assigned = sum(1 for t in (raw.get("tasks") or []) if str(t.get("assigneeId") or "").strip())
    print(f"done — assignees set on {assigned}/{tasks} cards")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
