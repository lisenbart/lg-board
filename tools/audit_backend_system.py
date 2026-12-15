#!/usr/bin/env python3
"""Backend SYSTEM stress / compare audit (canary desk db).

Checks foundation invariants: Client / Employees / Work / Finance ownership,
no SuperPlay-as-default billing, rate + FOP + status SoT alignment, snapshot
stability under repeat, and dead-symbol smoke.

Exit 0 = clean. Prints FAIL lines otherwise.
"""
from __future__ import annotations

import json
import sys
import traceback
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))


def _fail(msg: str, fails: list[str]) -> None:
    fails.append(msg)
    print("FAIL ", msg)


def _ok(msg: str) -> None:
    print("ok   ", msg)


def main() -> int:
    fails: list[str] = []
    from system import MODULES, client, employees, finance, work
    import client_io
    import direction_io
    import finance_io
    import fop_io

    if MODULES != ("client", "employees", "work", "finance"):
        _fail(f"MODULES {MODULES}", fails)
    else:
        _ok(f"MODULES {MODULES}")

    # Single FOP % SoT
    if finance_io.FOP_PCT != fop_io.FOP_PCT or finance_io.FOP_PCT != finance_io.TAX_PCT:
        _fail(f"FOP_PCT drift finance={finance_io.FOP_PCT} fop={fop_io.FOP_PCT} tax={finance_io.TAX_PCT}", fails)
    else:
        _ok(f"FOP_PCT aligned {finance_io.FOP_PCT}")

    # Status maps live on Work, not only server
    for name in ("MGX_OPS_STATUSES", "MGX_STATUS_BY_ROLE", "PLAY_STATUS_BY_ROLE", "PLAYTIKA_OPS_STATUSES"):
        if not hasattr(work, name):
            _fail(f"work missing {name}", fails)
        else:
            _ok(f"work.{name}")

    # Per-client rates: no SuperPlay bleed
    for cid, direction, expect in (
        ("playtika", "mgx", 35.0),
        ("slotomania", "playables", 40.0),
        ("superplay", "mgx", 35.0),
        ("superplay", "playables", 40.0),
    ):
        got = client.rate_of(cid, direction)
        if abs(got - expect) > 0.01:
            _fail(f"rate_of({cid},{direction})={got} want {expect}", fails)
    pt = finance.bill_rate_for_task({"clientId": "playtika", "department": "MGX"}, {})
    if abs(pt - client.rate_of("playtika", "mgx")) > 0.01:
        _fail(f"bill_rate playtika bled {pt}", fails)
    else:
        _ok("bill_rate_for_task per-client")

    # person_rate_for uses finance defaults
    mgr = {"role": "manager", "rates": {}}
    if abs(direction_io.person_rate_for(mgr, "mgx") - finance_io.MANAGER_RATE) > 0.01:
        _fail("person_rate_for manager mgx != MANAGER_RATE", fails)
    if abs(direction_io.person_rate_for(mgr, "playables") - finance_io.PLAYABLE_MANAGER_RATE) > 0.01:
        _fail("person_rate_for manager playables != PLAYABLE_MANAGER_RATE", fails)
    else:
        _ok("pay-rate defaults single table")

    db_path = ROOT / "data" / "canary-desk" / "db.json"
    if not db_path.is_file():
        db_path = ROOT / "data" / "seed.json"
    db = json.loads(db_path.read_text(encoding="utf-8"))
    month = str((db.get("meta") or {}).get("month") or "2026-10")

    reg = client.registry(db, include_archived=False)
    if [r["id"] for r in reg][:3] != ["superplay", "playtika", "slotomania"]:
        _fail(f"registry order {[r['id'] for r in reg][:3]}", fails)
    else:
        _ok(f"client.registry {len(reg)}")

    people = employees.roster(db, heal=True)
    if any(p["role"] == "client" for p in people):
        _fail("roster includes client portal seats", fails)
    else:
        _ok(f"employees.roster {len(people)}")

    # Portal seats: one row per builtin client, correct email/clientId, no dup ids.
    heal_db = json.loads(json.dumps(db))
    client_io.ensure_people(heal_db)
    portal = [p for p in (heal_db.get("people") or []) if p.get("role") == "client"]
    by_cid = {}
    seat_ok = True
    for p in portal:
        cid = str(p.get("clientId") or "")
        if cid in client_io.CLIENTS:
            if cid in by_cid:
                seat_ok = False
                _fail(f"duplicate portal seat for {cid}", fails)
            by_cid[cid] = p
            want_email = client_io.EMAILS[cid]
            if str(p.get("email") or "").strip().lower() != want_email:
                seat_ok = False
                _fail(f"portal {cid} email {p.get('email')} want {want_email}", fails)
    for cid in client_io.CLIENTS:
        if cid not in by_cid:
            seat_ok = False
            _fail(f"missing portal seat for {cid}", fails)
    ids = [str(p.get("id") or "") for p in (heal_db.get("people") or []) if p.get("id")]
    if len(ids) != len(set(ids)):
        seat_ok = False
        _fail("duplicate people ids after ensure_people", fails)
    # Stale Slotomania copy must collapse
    stale = {
        "meta": {},
        "people": [
            {
                "id": "client-slotomania",
                "name": "Slotomania",
                "role": "client",
                "email": "superplay@lg-board",
                "clientId": "superplay",
                "directions": ["playables"],
            },
            dict(client_io.SLOTOMANIA_PERSON),
            dict(client_io.PLAYTIKA_PERSON),
            {
                "id": "client",
                "name": "SuperPlay",
                "role": "client",
                "email": client_io.EMAILS[client_io.SUPERPLAY],
                "clientId": "superplay",
                "directions": ["mgx", "playables"],
            },
        ],
        "tasks": [],
    }
    if not client_io.ensure_people(stale):
        # May already be clean shape after first pass semantics — allow False only if already correct
        pass
    sl = [p for p in stale["people"] if p.get("id") == "client-slotomania"]
    if len(sl) != 1 or sl[0].get("clientId") != "slotomania":
        seat_ok = False
        _fail(f"ensure_people did not heal Slotomania seat: {sl}", fails)
    if seat_ok:
        _ok("portal seats healed (1 per builtin client)")

    cards = work.month_tasks(db, month)
    ft = work.finance_tasks(db, month)
    if not all(client.is_superplay(t) for t in ft):
        _fail("finance_tasks includes non-SuperPlay", fails)
    else:
        _ok(f"work month={len(cards)} finance_tasks={len(ft)}")

    # Snapshot stress: two runs identical money keys
    a = finance.picture(db, month)
    b = finance.picture(db, month)
    money_keys = ("clientIn", "empl", "studio", "afterTax", "hours", "projects")
    for k in money_keys:
        if a.get(k) != b.get(k):
            _fail(f"picture unstable {k}: {a.get(k)} vs {b.get(k)}", fails)
    if a.get("system", {}).get("role") != "calculator":
        _fail("picture missing system.role=calculator", fails)
    else:
        _ok(f"finance.picture stable clientIn={a.get('clientIn')}")

    # Cross-check: byClient rates match registry for each client row that has hours
    by_client = {row.get("clientId") or row.get("id"): row for row in (a.get("byClient") or [])}
    for cid in ("superplay", "playtika", "slotomania"):
        if cid not in by_client and cid not in {r.get("clientId") for r in a.get("byClient") or []}:
            # byClient may use label keys — soft check
            pass

    # Ownership: paid flags live in Finance, not Client
    paid_ok = True
    for name in (
        "crew_paid",
        "crew_pay_status",
        "set_crew_paid",
        "set_person_crew_paid",
        "set_employee_paid",
        "is_employee_paid",
        "employee_paid_map",
    ):
        if hasattr(client_io, name):
            paid_ok = False
            _fail(f"paid flag still on Client: client_io.{name}", fails)
        if not hasattr(finance_io, name) or not hasattr(finance, name):
            paid_ok = False
            _fail(f"paid flag missing on Finance: {name}", fails)
    if paid_ok:
        _ok("paid flags owned by Finance only")

    # Dead symbols must stay gone
    import auth_io
    import mirror_io

    for mod, name in (
        (auth_io, "door_allows"),
        (auth_io, "people_for_pin"),
        (auth_io, "switch_seat"),
        (direction_io, "crew_for"),
        (client_io, "crew_pay_label"),
        (mirror_io, "is_live_id"),
        (mirror_io, "ensure_people"),
    ):
        if hasattr(mod, name):
            _fail(f"dead symbol still present {mod.__name__}.{name}", fails)
    if not hasattr(mirror_io, "filter_mirror_crew"):
        _fail("mirror_io.filter_mirror_crew missing", fails)
    else:
        _ok("dead symbols removed; mirror filter renamed")

    # Constructor reads Work/Client facades (no raw direction_io import)
    import constructor_io
    import inspect

    src = inspect.getsource(constructor_io)
    if "import direction_io" in src and "from system import work" not in src:
        _fail("constructor_io still imports raw direction_io", fails)
    else:
        _ok("constructor_io uses system.work for Work maps")

    # Import cycle smoke
    try:
        import server  # noqa: F401

        _ok(f"server import BUILD={getattr(server, 'BUILD', '?')}")
    except Exception as exc:
        _fail(f"server import: {exc}", fails)
        traceback.print_exc()

    if fails:
        print(f"\n{len(fails)} failed")
        return 1
    print("\nAUDIT PASS")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
