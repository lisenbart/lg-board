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
    assert client.BUILTIN_IDS == client.CLIENTS
    assert "month_end" in client.MONEY_KINDS
    assert callable(employees.person_by_id)
    assert callable(employees.ensure_crew)
    assert callable(work.hours_of)
    assert work.PLAYABLES == "playables"
    assert callable(work.playable_can_set)
    assert callable(work.write_playables_month)
    assert finance.snapshot is finance_io.snapshot
    assert callable(finance.picture)
    assert callable(finance.issue_invoice)
    assert callable(finance.set_employee_paid)
    assert finance.playtika is not None
    assert callable(client.sync_slotomania_quotes_from_drive)
    # Client SoT: RATE_USD derived from SPECS; registry merges builtins.
    import client_io
    import direction_io

    assert client_io.RATE_USD["playtika"] == client.rate_of("playtika", "mgx")
    assert client_io.RATE_USD["slotomania"] == client.rate_of("slotomania", "playables")
    assert abs(client_io.quote_amount({"quoteHours": 10, "clientId": "slotomania"}) - 400.0) < 0.01
    # Each client has own rates; SuperPlay legacy helper must not bleed to others.
    assert client.rate_of("playtika", "mgx") == 35.0
    assert client.rate_of("slotomania", "playables") == 40.0
    assert finance.bill_rate_for_task({"clientId": "playtika", "department": "MGX"}, {}) == client.rate_of(
        "playtika", "mgx"
    )
    assert finance.bill_rate_for_task({"clientId": "slotomania", "department": "Playables"}, {}) == client.rate_of(
        "slotomania", "playables"
    )
    assert direction_io.client_rate("mgx", {}) == client.rate_of("superplay", "mgx")

    db_path = ROOT / "data" / "canary-desk" / "db.json"
    if not db_path.is_file():
        db_path = ROOT / "data" / "seed.json"
    db = json.loads(db_path.read_text(encoding="utf-8"))
    month = (db.get("meta") or {}).get("month") or "2026-10"
    snap = finance.snapshot(db, month)
    assert isinstance(snap, dict), type(snap)
    for key in ("byClient", "payroll", "employeePaid", "clientIn", "month"):
        assert key in snap, key
    pic = finance.picture(db, month)
    assert pic.get("system", {}).get("role") == "calculator"
    assert pic["clientIn"] == snap["clientIn"] and pic["empl"] == snap["empl"]
    reg = client.registry(db, include_archived=False)
    ids = [r["id"] for r in reg]
    assert ids[:3] == ["superplay", "playtika", "slotomania"], ids
    assert all("rates" in r and "money" in r and "directions" in r for r in reg)
    people = employees.roster(db, heal=True)
    assert people and all(p["role"] in employees.EMPLOYEE_ROLES for p in people), people[:2]
    assert not any(p["role"] == "client" for p in people)
    cards = [work.task_card(t) for t in work.month_tasks(db, month)]
    assert all("clientId" in c and "direction" in c and "hours" in c for c in cards[:5] or [{"clientId":"","direction":"","hours":0}])
    ft = work.finance_tasks(db, month)
    assert all(client.is_superplay(t) for t in ft)

    import playtika_bank

    bank_db = {
        "meta": {"month": "2026-11", "shiftHours": 9},
        "people": [],
        "tasks": [
            {"name": "PT-A", "clientId": "playtika", "month": "2026-11", "hours": 10, "department": "MGX"}
        ],
    }
    playtika_bank.ensure(bank_db["meta"])
    bank_db["meta"]["playtikaBank"]["orders"][1]["paid"] = True
    bsnap = playtika_bank.snapshot(bank_db, "2026-11")
    assert bsnap["paidHours"] == 400 and bsnap["unpaidHours"] == 0, bsnap
    pub = playtika_bank.hours_public(bsnap)
    assert "rate" not in pub and "paidUsd" not in pub and pub["paidHours"] == 400

    lead = {
        "id": "tl1",
        "role": "teamlead",
        "leadTeam": ["designer1"],
        "leadScopes": [{"clientId": "playtika", "direction": "mgx"}],
    }
    mine = {"clientId": "playtika", "department": "MGX", "assigneeId": "designer1"}
    other = {"clientId": "playtika", "department": "MGX", "assigneeId": "designer9"}
    unassigned = {"clientId": "playtika", "department": "MGX"}
    foreign = {"clientId": "slotomania", "department": "Playables", "assigneeId": "designer1"}
    assert work.lead_can_see_task(lead, mine)
    assert work.lead_can_see_task(lead, unassigned)
    assert not work.lead_can_see_task(lead, other)
    assert not work.lead_can_see_task(lead, foreign)

    from system import crew

    assert crew.EDITOR_ROLES == frozenset({"finance", "manager"})
    crew_db = {
        "meta": {},
        "people": [
            {"id": "tl1", "role": "teamlead", "name": "Nastya"},
            {"id": "tl2", "role": "teamlead", "name": "Other"},
            {"id": "designer1", "role": "designer", "name": "MD"},
            {"id": "designer9", "role": "designer", "name": "Other MD"},
            {"id": "lp", "role": "manager", "name": "LP"},
        ],
        "tasks": [],
    }
    blank = crew.apply(crew_db, [])
    assert blank == [] and not crew_db["meta"].get("crewOn")
    try:
        crew.apply(
            crew_db,
            [{"clientId": "playtika", "direction": "mgx", "leadId": "lp", "members": []}],
        )
        raise AssertionError("LP must not be a crew lead")
    except ValueError:
        pass
    saved = crew.apply(
        crew_db,
        [
            {
                "clientId": "playtika",
                "direction": "mgx",
                "leadId": "tl1",
                "members": ["designer1"],
            }
        ],
    )
    assert crew_db["meta"]["crewOn"] is True
    assert saved[0]["leadId"] == "tl1" and saved[0]["members"] == ["designer1"]
    tl1 = next(p for p in crew_db["people"] if p["id"] == "tl1")
    assert tl1["leadScopes"] == [{"clientId": "playtika", "direction": "mgx"}]
    assert tl1["leadTeam"] == ["designer1"]
    # Per board: designer1 on Slotomania is not visible just because they sit on Playtika.
    assert work.lead_can_see_task(tl1, mine, crew_db)
    assert work.lead_can_see_task(tl1, unassigned, crew_db)
    assert not work.lead_can_see_task(tl1, other, crew_db)
    assert not work.lead_can_see_task(tl1, foreign, crew_db)
    assert not work.lead_can_see_task({"id": "tl2", "role": "teamlead"}, mine, crew_db)
    # Lead with no people ticked still sees the whole board.
    crew.apply(
        crew_db,
        [{"clientId": "playtika", "direction": "mgx", "leadId": "tl1", "members": []}],
    )
    assert work.lead_can_see_task(tl1, other, crew_db)
    crew.apply(
        crew_db,
        [
            {
                "clientId": "playtika",
                "direction": "mgx",
                "leadId": "tl1",
                "members": ["designer1"],
            }
        ],
    )
    assert crew.members_for_task(crew_db, mine) == {"designer1"}
    assert crew.allow_person(crew_db, mine, "designer1") is None
    assert crew.allow_person(crew_db, mine, "designer9") == "pick someone from this board's crew"
    assert crew.allow_person(crew_db, mine, "designer9", previous="designer9") is None
    assert crew.allow_person(crew_db, mine, "") is None
    assert crew.members_for_task({"meta": {}}, mine) is None
    # Front: no hardcoded CLIENTS mirror; desk reads /api/system/registry.
    js = (ROOT / "public" / "assets" / "app.js").read_text(encoding="utf-8")
    assert "const CLIENTS" not in js
    assert "function refreshClientRegistry" in js
    assert "/api/system/registry" in js
    assert "never sticky October" in js
    assert '["October", d.october]' not in js
    # Pipeline stays Work UI — Drive strip is Cabinet / Finance / Payouts only.
    assert "Pipeline = Work UI" in js
    assert "driveBand = scopeAll ? \"\" : driveStrip()" in js or "driveBand = scopeAll ? '' : driveStrip()" in js
    html = (ROOT / "public" / "index.html").read_text(encoding="utf-8")
    assert 'id="monthLabel">October' not in html
    src = (ROOT / "client_io.py").read_text(encoding="utf-8")
    assert "no hardcoded CLIENTS mirror" in src
    print("ok  system modules", MODULES)
    print("ok  finance.picture month", month, "clientIn", pic["clientIn"])
    print("ok  client.registry", ids)
    print("ok  employees.roster", len(people), "roles", sorted({p["role"] for p in people}))
    print("ok  work.month_tasks", len(cards), "finance_tasks", len(ft))
    print("ok  client.visible", client.visible_ids())
    print("ok  front clients from registry (no CLIENTS mirror)")
    print("ok  pipeline without Drive strip; cabinet owns Drive band")
    import board_env

    assert callable(board_env.pinless_on)
    # Live default: pinless never on unless canary.
    assert board_env.pinless_on() is False or board_env.canary_on()
    assert "pack[\"pinless\"]" in (ROOT / "server.py").read_text(encoding="utf-8") or 'pack["pinless"]' in (
        ROOT / "server.py"
    ).read_text(encoding="utf-8")
    assert "isPinlessLogin" in js
    assert "bootFlags" in js
    assert "_serve_desk_html" in (ROOT / "server.py").read_text(encoding="utf-8")
    assert "skip pack fill and Playtika repair" in (ROOT / "server.py").read_text(encoding="utf-8")
    print("ok  canary pinless login helpers")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
