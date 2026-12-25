#!/usr/bin/env python3
"""Prepaid SuperPlay DM packs: baseline cards stay billed; later cards consume the balance."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import finance_io
import owner_finance_io as ofi


def check(cond: bool, msg: str) -> None:
    if not cond:
        raise AssertionError(msg)
    print("ok:", msg)


def people() -> list[dict]:
    return [
        {"id": "manager", "name": "Анастасія", "role": "manager", "payOrder": 1, "fop": {"enabled": True}},
        {"id": "artdir2", "name": "Юля", "role": "art_director", "payOrder": 2, "fop": {"enabled": True}},
        {"id": "programmer1", "name": "Богдан", "role": "programmer", "payOrder": 3, "fop": {"enabled": True}},
        {"id": "artdir1", "name": "Анна", "role": "art_director", "payOrder": 4},
        {"id": "artdir3", "name": "Other AD", "role": "art_director", "payOrder": 5},
        {"id": "designer3", "name": "Сергій", "role": "designer", "payOrder": 6},
    ]


def dm_task(tid: str, month: str, *, created: str, ad: str = "artdir2", motion: bool = False) -> dict:
    task = {
        "id": tid,
        "name": f"DM-P-200_{tid}",
        "month": month,
        "clientId": "superplay",
        "department": "Playables",
        "line": "DM",
        "producerId": "manager",
        "assigneeId": ad,
        "programmerId": "programmer1",
        "hours": 8,
        "activity": [{"at": created, "text": "Created on the portal"}],
    }
    if motion:
        task["motionId"] = "designer3"
        task["motionHours"] = 2
    return task


def base_db() -> dict:
    return {
        "meta": {"month": "2026-12", "nbuRate": 40, "taxPct": 0.06, "clientRateUsd": 35},
        "people": people(),
        "tasks": [
            dm_task("base-1", "2026-11", created="2026-11-20T10:00:00Z"),
            dm_task("base-2", "2026-12", created="2026-12-02T10:00:00Z"),
        ],
    }


def main() -> None:
    db = base_db()
    before = finance_io.superplay_playable_fixed(db, "2026-12", nbu={"rate": 40, "source": "test"})
    check(before.get("prepaid", {}).get("active") is False, "no prepaid until seed")
    check(before.get("packCount") == 1 and before.get("clientIn") == 1100, "unseeded month still bills the card")

    check(finance_io.ensure_dm_prepaid(db) is True, "first seed writes baseline")
    prepaid = db["meta"]["dmPrepaid"]
    check(prepaid.get("packsTotal") == 5, "five prepaid packs")
    check(prepaid.get("baselineTaskIds") == ["base-1", "base-2"], "baseline is existing fixed cards")
    check(finance_io.ensure_dm_prepaid(db) is False, "second seed does not rewrite baseline")

    view = finance_io.dm_prepaid_view(db, fx=40)
    by_id = {row["id"]: row for row in view.get("people") or []}
    check(view.get("packsLeft") == 5, "all five packs still left")
    check(view.get("clientReceivedUsd") == 5500, "client advance $5500")
    check(by_id["manager"]["paidUsd"] == 530, "Anastasiia advance $530")
    check(by_id["artdir2"]["paidUsd"] == 636, "Yulia advance $636")
    check(by_id["programmer1"]["paidUsd"] == 848, "Bohdan advance $848")
    check(by_id["artdir1"]["paidUsd"] == 75, "Anna advance $75")
    check(view.get("peoplePaidUsd") == 2089, "people advance $2089")

    seeded = finance_io.superplay_playable_fixed(db, "2026-12", nbu={"rate": 40, "source": "test"})
    check(seeded.get("clientIn") == 1100, "baseline December card still bills $1100")
    nastya = next(row for row in seeded["payroll"] if row["id"] == "manager")
    check(nastya.get("payDueUsd") == 100, "baseline LP pay stays due")

    db["tasks"].append(dm_task("new-1", "2026-12", created="2026-12-20T10:00:00Z", motion=True))
    finance_io.ensure_dm_prepaid(db)
    after = finance_io.superplay_playable_fixed(db, "2026-12", nbu={"rate": 40, "source": "test"})
    prep = after.get("prepaid") or {}
    check(after.get("packCount") == 2, "new card is a delivered pack")
    check(after.get("coveredPackCount") == 1 and after.get("billablePackCount") == 1, "one pack consumed from prepaid")
    check(after.get("clientIn") == 1100, "covered pack does not bill client again")
    check(prep.get("packsLeft") == 4, "four prepaid packs left")
    check(prep.get("clientLeftUsd") == 4400, "client advance left $4400")
    by_pay = {row["id"]: row for row in after.get("payroll") or []}
    check(by_pay["manager"]["payUsd"] == 200 and by_pay["manager"]["payDueUsd"] == 100, "LP work counted, due only baseline")
    check(by_pay["artdir2"]["payDueUsd"] == 120, "AD due only baseline")
    check(by_pay["programmer1"]["payDueUsd"] == 160, "DEV due only baseline")
    check(by_pay["artdir1"]["payDueUsd"] == 15, "Sound due only baseline")
    check(by_pay["designer3"]["payDueUsd"] == 30, "MD extras stay due on a prepaid pack")
    check(after.get("empl") > after.get("emplDue"), "books keep work cost; payout due drops covered seats")

    snap = finance_io.snapshot(db, "2026-12", {"rate": 40, "source": "test"})
    books = (snap.get("spPlayableFixed") or {}).get("books") or {}
    check((snap.get("spPlayableFixed") or {}).get("prepaid", {}).get("packsLeft") == 4, "snapshot exposes prepaid left")
    check(books.get("clientIn") == 1100, "month books do not add the covered pack again")

    debt_db = {
        "meta": db["meta"],
        "people": db["people"],
        "tasks": db["tasks"],
    }
    debt = ofi.team_debt(debt_db, "2026-12", 40.0)
    due_fixed = {
        row.get("personId"): row
        for row in debt.get("people") or []
        if row.get("kind") == "fixed"
    }
    # Nov baseline LP $100 + Dec baseline LP $100. Covered Dec pack is not debt again.
    check(abs(float((due_fixed.get("manager") or {}).get("usd") or 0) - 200) < 0.01, "owner debt LP is unpaid due only")
    check(abs(float((due_fixed.get("designer3") or {}).get("usd") or 0) - 30) < 0.01, "owner debt keeps MD extras")

    db["tasks"].append(dm_task("new-other-ad", "2026-12", created="2026-12-21T10:00:00Z", ad="artdir3"))
    finance_io.ensure_dm_prepaid(db)
    other = finance_io.superplay_playable_fixed(db, "2026-12", nbu={"rate": 40, "source": "test"})
    other_pay = {row["id"]: row for row in other.get("payroll") or []}
    check(other_pay["artdir3"]["payDueUsd"] == 120, "unprepaid AD on a covered pack stays due")
    yulia = next(row for row in other["prepaid"]["people"] if row["id"] == "artdir2")
    check(yulia.get("packsLeft") == 4, "Yulia prepaid stays unused when she is not on the card")
    check(other["prepaid"]["packsLeft"] == 3, "pack slot still consumed")

    for i in range(3, 7):
        db["tasks"].append(dm_task(f"new-{i}", "2027-01", created=f"2027-01-0{i}T10:00:00Z"))
    finance_io.ensure_dm_prepaid(db)
    jan = finance_io.superplay_playable_fixed(db, "2027-01", nbu={"rate": 40, "source": "test"})
    check(jan.get("prepaid", {}).get("packsLeft") == 0, "five later cards empty the balance")
    check(jan.get("coveredPackCount") == 3 and jan.get("billablePackCount") == 1, "sixth later card bills as a normal pack")
    check(jan.get("clientIn") == 1100, "only the uncovered January card bills client")

    db["tasks"] = [task for task in db["tasks"] if task["id"] != "new-1"]
    finance_io.ensure_dm_prepaid(db)
    restored = finance_io.dm_prepaid_view(db)
    check(restored.get("packsLeft") == 0, "deleting a covered card lets the next card take that slot")
    check("new-6" in (restored.get("consumedTaskIds") or []), "the previously billable card is now prepaid")
    check("new-1" not in (restored.get("consumedTaskIds") or []), "deleted card leaves the consumed list")

    js = (ROOT / "public" / "assets" / "app.js").read_text(encoding="utf-8")
    check("Prepaid DM" in js and "dmPrepaidHtml" in js and "payDueUsd" in js, "desk shows prepaid balance and due pay")
    print("all prepaid checks passed")


if __name__ == "__main__":
    main()
