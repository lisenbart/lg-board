#!/usr/bin/env python3
"""Smoke: SYSTEM facades import and Finance.snapshot matches finance_io."""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import finance_io
from system import MODULES, client, employees, finance, work


def main() -> int:
    assert MODULES == ("client", "employees", "work", "finance"), MODULES
    assert client.label("superplay")
    assert client.SUPERPLAY == "superplay"
    assert "month_end" in client.MONEY_KINDS
    assert callable(employees.person_by_id)
    assert callable(employees.ensure_crew)
    assert callable(work.hours_of)
    assert work.PLAYABLES == "playables"
    assert callable(work.playable_can_set)
    assert callable(work.write_playables_month)
    assert finance.snapshot is finance_io.snapshot
    assert callable(finance.issue_invoice)
    assert callable(finance.set_employee_paid)
    assert finance.playtika is not None
    assert callable(client.sync_slotomania_quotes_from_drive)

    db_path = ROOT / "data" / "canary-desk" / "db.json"
    if not db_path.is_file():
        db_path = ROOT / "data" / "seed.json"
    db = json.loads(db_path.read_text(encoding="utf-8"))
    month = (db.get("meta") or {}).get("month") or "2026-10"
    snap = finance.snapshot(db, month)
    assert isinstance(snap, dict), type(snap)
    for key in ("byClient", "payroll", "employeePaid", "clientIn", "month"):
        assert key in snap, key
    print("ok  system modules", MODULES)
    print("ok  finance.snapshot month", month, "keys", sorted(snap.keys())[:12])
    print("ok  client.visible", client.visible_ids())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
