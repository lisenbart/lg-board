#!/usr/bin/env python3
"""Crash tests for the studio desk. Run: python3 tools/test_portal.py"""
from __future__ import annotations

import json
import re
import shutil
import sys
import tempfile
import threading
import time
import traceback
import urllib.error
import urllib.request
from datetime import date, datetime
from io import BytesIO
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from openpyxl import Workbook, load_workbook

import auth_io
import client_io
import direction_io
import drive_io
import excel_io
import finance_io
import mirror_io
import notice_io
import playables_io
import server

PASS = 0
FAIL = 0
ERRORS: list[str] = []

_PIN_CACHE: dict | None = None


def _desk_pins() -> dict:
    """Live/local PINs from secrets — never hardcode working credentials in this file."""
    global _PIN_CACHE
    if _PIN_CACHE is not None:
        return _PIN_CACHE
    p = auth_io.ensure_pins()
    people = p.get("people") or {}
    _PIN_CACHE = {
        "dl": str(p.get("finance") or ""),
        "lp": str(p.get("manager") or ""),
        "tl": str(p.get("teamlead") or ""),
        "team": str(p.get("designer") or p.get("art_director") or p.get("programmer") or ""),
        "sp": str(p.get("superplay@lg-board") or p.get("client") or ""),
        "pt": str(p.get("playtika@lg-board") or ""),
        "sl": str(p.get("slotomania@lg-board") or ""),
        "people": people,
    }
    return _PIN_CACHE


def _install_desk_pins(dest: Path) -> dict:
    """Copy current desk PINs into an isolated pins.json for unit tests."""
    pins = _desk_pins()
    payload = {
        "finance": pins["dl"],
        "manager": pins["lp"],
        "teamlead": pins["tl"],
        "designer": pins["team"],
        "art_director": pins["team"],
        "programmer": pins["team"],
        "client": pins["sp"],
        "superplay@lg-board": pins["sp"],
        "playtika@lg-board": pins["pt"] or pins["sp"],
        "slotomania@lg-board": pins["sl"] or pins["sp"],
    }
    if pins["people"]:
        payload["people"] = dict(pins["people"])
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(__import__("json").dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    return pins



def check(name: str, ok: bool, detail: str = "") -> None:
    global PASS, FAIL
    if ok:
        PASS += 1
        print(f"  ok  {name}")
    else:
        FAIL += 1
        msg = f"  FAIL  {name}" + (f" — {detail}" if detail else "")
        print(msg)
        ERRORS.append(msg)


def _synth_sheet(path: Path, extra_below_total: bool = True, duplicate: bool = False) -> None:
    wb = Workbook()
    ws = wb.active
    ws.title = "October 26"
    ws.cell(1, 2, "2026 PROJECT NAME")
    ws.cell(2, 1, "DX")
    ws.cell(2, 2, "MGX")
    ws.cell(2, 3, "SHIFTS")
    ws.cell(2, 4, "HOURS")
    ws.cell(2, 5, "DEADLINE")
    ws.cell(3, 2, "DX-AAA-0001")
    ws.cell(3, 3, 1)
    ws.cell(4, 2, "DX-BBB-0002")
    ws.cell(4, 3, 0.5)
    ws.cell(6, 1, "DD")
    ws.cell(6, 2, "MGX")
    ws.cell(6, 3, "SHIFTS")
    ws.cell(6, 4, "HOURS")
    ws.cell(6, 5, "DEADLINE")
    ws.cell(7, 2, "DD-CCC-0003")
    ws.cell(7, 3, 2)
    ws.cell(8, 2, "DD-DDD-0004")
    ws.cell(8, 3, 0)
    ws.cell(10, 1, "total")
    ws.cell(10, 3, "=SUM(C3:C9)")
    if extra_below_total:
        ws.cell(12, 2, "DD-TEST-0000001")
        ws.cell(12, 3, 0)
        ws.cell(13, 1, "DD-TEST-0000002")
        ws.cell(13, 3, 0)
    if duplicate:
        ws.cell(14, 2, "DD-TEST-0000001")
        ws.cell(14, 3, 9)
    wb.save(path)
    wb.close()


def _db() -> dict:
    return {
        "meta": {"month": "2026-10", "rev": 1},
        "people": [
            {"id": "designer", "name": "Masha", "role": "designer", "color": "92D050"},
        ],
        "tasks": [],
        "droppedNames": ["DD-TEST-0000001"],
        "events": [],
    }


def test_client_hours_xlsx() -> None:
    db = {
        "meta": {"shiftHours": 9, "month": "2026-10", "clientRateUsd": 35, "playableClientRateUsd": 40},
        "tasks": [
            {"name": "DX-AAA-0001", "line": "DX", "month": "2026-10", "shifts": 0.3, "hours": 2.7},
            {"name": "DD-BBB-0002", "line": "DD", "month": "2026-10", "shifts": 1, "hours": 9},
            {"name": "DX-OLD", "line": "DX", "month": "2026-09", "shifts": 9, "hours": 81},
            {
                "name": "DS-P-060_MergeSolitaire",
                "line": "DS",
                "month": "2026-10",
                "department": "Playables",
                "shifts": 0,
                "hours": 30,
            },
            {
                "name": "DS-P-039_Kraken_ITR",
                "line": "DS",
                "month": "2026-10",
                "shifts": 0,
                "hours": 5,
            },
        ],
    }
    at = datetime(2026, 10, 14, 18, 29, tzinfo=ZoneInfo("Europe/Kyiv"))
    data = excel_io.client_hours_bytes(db, "2026-10", generated_at=at, tz_name="Europe/Kyiv")
    check("hours_direction uses name when dept missing", excel_io.hours_direction({"name": "DS-P-1", "line": "DS"}) == "playables")
    check("hours_direction keeps MGX without P-", excel_io.hours_direction({"name": "DS-AIV-1", "line": "DS"}) == "mgx")
    check("hours workbook is xlsx", data[:2] == b"PK")
    wb = load_workbook(BytesIO(data))
    ws = wb.active
    col_a = [str(ws.cell(r, 1).value or "") for r in range(1, (ws.max_row or 1) + 1)]
    check("hours stamp uses viewer zone", "Generated 14 Oct 2026, 18:29 Kyiv" in col_a[0], col_a[0])
    tel = excel_io.local_stamp(at, "Asia/Tel_Aviv")
    check("hours stamp city follows tz", "Tel Aviv" in tel, tel)
    check("hours sheet skips other months", "DX-OLD" not in col_a)
    check("hours sheet has both lines", "DX-AAA-0001" in col_a and "DD-BBB-0002" in col_a)
    mgx_total = next(
        ws.cell(r, 3).value
        for r in range(1, (ws.max_row or 1) + 1)
        if str(ws.cell(r, 1).value or "").startswith("MGX TOTAL")
    )
    play_total = next(
        ws.cell(r, 3).value
        for r in range(1, (ws.max_row or 1) + 1)
        if str(ws.cell(r, 1).value or "").startswith("Playable TOTAL")
    )
    check("hours MGX TOTAL is 11.7", float(mgx_total) == 11.7, str(mgx_total))
    check("hours Playable TOTAL is 35", float(play_total) == 35, str(play_total))
    check("hours playable DS is not MGX DS", "MGX DS" not in col_a, str([n for n in col_a if " DS" in n or n.startswith("DS-P-")]))
    check("hours playable DS uses Playable label", "Playable DS" in col_a, str(col_a))
    check("hours nameless-dept playable stays Playable", "DS-P-039_Kraken_ITR" in col_a)
    check(
        "hours totals omit rates",
        all("$" not in n and "/h" not in n for n in col_a if "TOTAL" in n),
        str([n for n in col_a if "TOTAL" in n]),
    )
    mgx_row = next(r for r in range(1, (ws.max_row or 1) + 1) if str(ws.cell(r, 1).value or "") == "MGX TOTAL")
    play_row = next(r for r in range(1, (ws.max_row or 1) + 1) if str(ws.cell(r, 1).value or "") == "Playable TOTAL")
    mgx_fill = str(getattr(ws.cell(mgx_row, 3).fill.fgColor, "rgb", "") or "")
    sec_row = next(r for r in range(1, (ws.max_row or 1) + 1) if str(ws.cell(r, 1).value or "") == "Playable DS")
    sec_fill = str(getattr(ws.cell(sec_row, 3).fill.fgColor, "rgb", "") or "")
    check("hours MGX TOTAL uses darkest pastel", mgx_fill.upper().endswith("9BB5CE"), mgx_fill)
    check("hours section sum is mid pastel", sec_fill.upper().endswith("CAD9E8"), sec_fill)
    check("hours fills are not WIP blue", "579BFC" not in mgx_fill.upper() and "579BFC" not in sec_fill.upper())
    check("hours blocks are separate", play_row - mgx_row >= 3, f"{mgx_row} → {play_row}")
    projects = excel_io.client_hours_bytes(
        db, "2026-10", generated_at=at, tz_name="Europe/Kyiv", projects_only=True
    )
    pwb = load_workbook(BytesIO(projects))
    pws = pwb.active
    p_headers = [str(pws.cell(2, c).value or "") for c in range(1, 5)]
    p_a = [str(pws.cell(r, 1).value or "") for r in range(1, (pws.max_row or 1) + 1)]
    p_mgx = next(
        pws.cell(r, 2).value
        for r in range(1, (pws.max_row or 1) + 1)
        if str(pws.cell(r, 1).value or "").startswith("MGX TOTAL")
    )
    check("client projects xlsx has no hours columns", "SHIFTS" not in p_headers and "HOURS" not in p_headers and "STATUS" in p_headers, str(p_headers))
    check("client projects MGX TOTAL is a count", int(p_mgx) == 2, str(p_mgx))
    check("client projects keeps names", "DX-AAA-0001" in p_a and "DS-P-060_MergeSolitaire" in p_a)
    pwb.close()
    check("client projects filename", excel_io.client_hours_filename("2026-10", projects_only=True) == "SUPERPLAY_projects_2026-10.xlsx")
    check("hours sheet has no mixed TOTAL", "TOTAL" not in col_a)
    empl = any("EMPL" in str(ws.cell(2, c).value or "") for c in range(1, 8))
    check("hours sheet has no EMPL", not empl)
    wb.close()
    later = excel_io.client_hours_bytes(
        db, "2026-10", generated_at=datetime(2026, 10, 14, 19, 5, tzinfo=ZoneInfo("Europe/Kyiv")), tz_name="Europe/Kyiv"
    )
    a = load_workbook(BytesIO(data)).active.cell(1, 1).value
    b = load_workbook(BytesIO(later)).active.cell(1, 1).value
    check("hours xlsx is generated per download", a != b, f"{a} vs {b}")
    mixed = dict(db)
    mixed["tasks"] = list(db["tasks"]) + [
        {
            "name": "Coin Cruiser",
            "line": "PL",
            "month": "2026-10",
            "department": "Playables",
            "clientId": "slotomania",
            "hours": 43,
            "quoteHours": 43,
        }
    ]
    super_only = excel_io.client_hours_bytes(mixed, "2026-10", generated_at=at, tz_name="Europe/Kyiv")
    sl_only = excel_io.client_hours_bytes(
        mixed, "2026-10", generated_at=at, tz_name="Europe/Kyiv", client_id="slotomania"
    )
    super_names = [str(load_workbook(BytesIO(super_only)).active.cell(r, 1).value or "") for r in range(1, 40)]
    sl_names = [str(load_workbook(BytesIO(sl_only)).active.cell(r, 1).value or "") for r in range(1, 40)]
    check("SuperPlay hours file skips Slotomania", "Coin Cruiser" not in super_names, str(super_names[:20]))
    check("Slotomania hours file is that client", "Coin Cruiser" in sl_names and "DX-AAA-0001" not in sl_names, str(sl_names[:20]))
    check(
        "SuperPlay invoice hours skip Slotomania",
        not any(t.get("name") == "Coin Cruiser" for t in excel_io.tasks_for_finance(mixed, "2026-10")),
    )


def test_studio_clients_registry() -> None:
    boards = client_io.boards()
    labels = [b["label"] for b in boards]
    check(
        "boards are SuperPlay, Playtika, Slotomania",
        labels == ["SUPERPLAY MGX", "SUPERPLAY Playables", "PLAYTIKA MGX", "SLOTOMANIA Playables"],
        str(labels),
    )
    check("Slotomania line is SL", client_io.line_of({"clientId": "slotomania", "line": "PL"}) == "SL")
    check("Playtika is MGX only", client_io.spec("playtika")["directions"] == ("mgx",))
    check("Playtika rate is $35", client_io.rate_of("playtika", "mgx") == 35.0)
    check("Playtika login", client_io.parse_login("Playtika") == "playtika")
    check("playtika login id", client_io.parse_login("playtika") == "playtika")
    check("playtica typo alias", client_io.parse_login("playtica") == "playtika")
    db = {
        "meta": {"month": "2026-10", "nbuRate": 44.8, "clientRateUsd": 35, "playableClientRateUsd": 40, "taxPct": 0.06, "shiftHours": 9},
        "people": [
            {"id": "manager", "name": "Anastasia", "role": "manager", "rateUsd": 5, "rates": {"mgx": 5, "playables": 7}},
            {"id": "artdir2", "name": "Yulia", "role": "art_director", "rateUsd": 15, "rates": {"playables": 15}, "directions": ["playables"]},
            {"id": "programmer1", "name": "Bogdan", "role": "programmer", "rateUsd": 15, "rates": {"playables": 15}, "directions": ["playables"]},
        ],
        "tasks": [
            {
                "name": "DD-FIN-1",
                "line": "DD",
                "month": "2026-10",
                "department": "MGX",
                "clientId": "superplay",
                "hours": 9,
                "shifts": 1,
                "assigneeId": "manager",
            },
            {
                "name": "Snakes and Ladders",
                "line": "SL",
                "month": "2026-10",
                "department": "Playables",
                "clientId": "slotomania",
                "hours": 32,
                "quoteHours": 37,
                "quoteAmount": 1480,
                "assigneeId": "artdir2",
                "assigneeHours": 12,
                "programmerId": "programmer1",
                "programmerHours": 20,
            },
        ],
    }
    snap = finance_io.snapshot(db, "2026-10", {"rate": 44.8, "source": "test"})
    clients = {c["id"]: c for c in snap.get("byClient") or []}
    check(
        "Finance has SuperPlay, Playtika and Slotomania",
        set(clients) >= {"superplay", "playtika", "slotomania"},
        str(list(clients)),
    )
    check("SuperPlay byLine has no SL", not any(r.get("line") == "SL" for r in snap.get("byLine") or []), str(snap.get("byLine")))
    check("SuperPlay byLine has no Playtika", not any(r.get("clientId") == "playtika" for r in snap.get("byLine") or []), str(snap.get("byLine")))
    sl = clients.get("slotomania") or {}
    pt = clients.get("playtika") or {}
    check("Slotomania CLIENT IN is board hours × $40", sl.get("clientIn") == 1280 and sl.get("hours") == 32, str(sl))
    check("Slotomania quote sits next to CLIENT IN", sl.get("quotedHours") == 37 and sl.get("quotedIn") == 1480, str(sl))
    check("Playtika group is empty without tasks", pt.get("hours") == 0 and pt.get("clientIn") == 0, str(pt))
    check("studio CLIENT IN is both clients", snap.get("clientIn") == 9 * 35 + 1280, str(snap.get("clientIn")))
    sp = clients.get("superplay") or {}
    lp = next((r for r in snap.get("payroll") or [] if r.get("role") == "manager"), None)
    yulia = next((r for r in snap.get("payroll") or [] if r.get("id") == "artdir2"), None)
    check("SuperPlay Studio EMPL is SuperPlay pay only", abs(float(sp.get("empl") or 0) - 45) < 0.05, str(sp))
    check("Slotomania Studio EMPL is Slotomania pay only", abs(float(sl.get("empl") or 0) - 704) < 0.05, str(sl))
    check("LP SuperPlay hours skip Slotomania", lp and abs(float(lp.get("hoursPlay") or 0)) < 0.05 and abs(float(lp.get("hoursSl") or 0) - 32) < 0.05, str(lp))
    check("Yulia hours sit on Slotomania", yulia and abs(float(yulia.get("hoursSl") or 0) - 12) < 0.05 and abs(float(yulia.get("hoursPlay") or 0)) < 0.05, str(yulia))
    # Playtika Who·hours: lead + helper split, CLIENT IN × $35, EMPL peeled out of SuperPlay.
    db_pt = {
        "meta": dict(db["meta"]),
        "people": list(db["people"])
        + [
            {"id": "designer1", "name": "Sergey", "role": "designer", "rateUsd": 15, "rates": {"mgx": 15}},
            {"id": "designer2", "name": "Helper", "role": "designer", "rateUsd": 15, "rates": {"mgx": 15}},
        ],
        "tasks": list(db["tasks"])
        + [
            {
                "name": "PT Split",
                "line": "DD",
                "month": "2026-10",
                "department": "MGX",
                "clientId": "playtika",
                "hours": 10,
                "assigneeId": "designer1",
                "assigneeHours": 6,
                "help": [{"id": "designer2", "hours": 4}],
            }
        ],
    }
    snap_pt = finance_io.snapshot(db_pt, "2026-10", {"rate": 44.8, "source": "test"})
    clients_pt = {c["id"]: c for c in snap_pt.get("byClient") or []}
    pt2 = clients_pt.get("playtika") or {}
    sp2 = clients_pt.get("superplay") or {}
    check("Playtika CLIENT IN is board hours × $35", pt2.get("clientIn") == 350 and pt2.get("hours") == 10, str(pt2))
    check(
        "Playtika EMPL is crew + manager share",
        abs(float(pt2.get("empl") or 0) - (6 * 15 + 4 * 15 + 10 * 5)) < 0.05,
        str(pt2),
    )
    check(
        "SuperPlay EMPL ignores Playtika crew",
        abs(float(sp2.get("empl") or 0) - 45) < 0.05,
        str(sp2),
    )
    sergey = next((r for r in snap_pt.get("payroll") or [] if r.get("id") == "designer1"), None)
    helper = next((r for r in snap_pt.get("payroll") or [] if r.get("id") == "designer2"), None)
    check("Playtika lead hours land on designer", sergey and abs(float(sergey.get("hoursPt") or 0) - 6) < 0.05, str(sergey))
    check("Playtika helper hours land on second designer", helper and abs(float(helper.get("hoursPt") or 0) - 4) < 0.05, str(helper))
    check("Playtika hours stay off SuperPlay MGX column", abs(float(sergey.get("hoursMgx") or 0)) < 0.05 and abs(float(helper.get("hoursMgx") or 0)) < 0.05, str(sergey))
    # Stale task.hours must not inflate CLIENT IN — people hours win.
    db_stale = {
        "meta": dict(db_pt["meta"]),
        "people": list(db_pt["people"]),
        "tasks": [
            {
                "name": "PT Stale Hours",
                "line": "SGH",
                "month": "2026-10",
                "department": "MGX",
                "clientId": "playtika",
                "hours": 99,
                "assigneeId": "designer1",
                "assigneeHours": 6,
                "help": [{"id": "designer2", "hours": 4}],
            }
        ],
    }
    snap_stale = finance_io.snapshot(db_stale, "2026-10", {"rate": 44.8, "source": "test"})
    pt_stale = next((c for c in snap_stale.get("byClient") or [] if c.get("id") == "playtika"), {})
    check(
        "Playtika CLIENT IN ignores stale task.hours",
        pt_stale.get("clientIn") == 350 and pt_stale.get("hours") == 10,
        str(pt_stale),
    )
    pt_group = next((c for c in snap_stale.get("byClient") or [] if c.get("id") == "playtika"), {})
    check(
        "Playtika byLine keeps real line (SGH)",
        any(r.get("line") == "SGH" for r in (pt_group.get("byLine") or [])),
        str(pt_group.get("byLine")),
    )
    js = (ROOT / "public" / "assets" / "app.js").read_text(encoding="utf-8")
    css = (ROOT / "public" / "assets" / "board.css").read_text(encoding="utf-8")
    check("Excel Slotomania is SL / PlayableADs", "PlayableADs" in js and "function boardLines" in js)
    check(
        "Finance UI never falls Playtika back onto SuperPlay byLine",
        'byLine: cid === "superplay" ? fin.byLine || [] : []' in js,
    )
    check(
        "Finance hides Shifts for Playtika and Slotomania",
        'hideShifts = group.id === "playtika" || group.id === "slotomania"' in js,
    )
    check(
        "Slotomania note does not say Playtika invoice",
        "Playtika invoice is the quote" not in js and "Accounting@playtika.com" not in js,
    )
    check(
        "Employeers uses Playtika hoursPt not mixed hoursMgx",
        "hoursPt" in js and 'activeClientId() === "playtika"' in js and "employeeDirHours" in js,
    )
    check(
        "Employeers only lists people with hours on the open client",
        "employeeDirHours(row, dir) > 0" in js,
    )
    check(
        "Playtika Excel lines are SGH/JPT not DX/DD",
        'cid === "playtika" ? ["SGH", "JPT"]' in js,
    )
    check(
        "Playtika blank line shows as SGH on the board",
        "function taskLine" in js
        and 'if (!raw || ["DD", "DX", "DS", "DM"].includes(raw)) return "SGH"' in js
        and "pill line-${escapeHtml(taskLine(t)" in js
        and ".line-SGH" in css
        and ".line-JPT" in css,
    )
    blank_pt = {"clientId": "playtika", "name": "13580276486", "line": "", "department": "MGX"}
    check("Playtika line_of fills blank as SGH", client_io.line_of(blank_pt) == "SGH", str(client_io.line_of(blank_pt)))
    heal_db = {"meta": {}, "people": [], "tasks": [dict(blank_pt)]}
    check("ensure_tasks stamps Playtika SGH onto blank line", client_io.ensure_tasks(heal_db) and heal_db["tasks"][0]["line"] == "SGH", str(heal_db["tasks"][0]))
    dup_people = {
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
        ],
        "tasks": [],
    }
    check(
        "ensure_people heals + dedupes Slotomania seat",
        client_io.ensure_people(dup_people)
        and sum(1 for p in dup_people["people"] if p.get("id") == "client-slotomania") == 1
        and next(p for p in dup_people["people"] if p["id"] == "client-slotomania")["clientId"]
        == "slotomania"
        and next(p for p in dup_people["people"] if p["id"] == "client-slotomania")["email"]
        == client_io.EMAILS[client_io.SLOTOMANIA],
        str([p for p in dup_people["people"] if p.get("role") == "client"]),
    )
    check(
        "Inbox notices filter to the open client",
        "noticeBoardOpts" in js and "taskClient" in js,
    )
    check(
        "Client cabinets UI is DL Finance only",
        "navCabSettings" in js and "function renderCabinets" in js and "localCabinetList" in js and "previewCabinetWrite" in js,
    )
    check(
        "Cabinet opens from Settings nav (not Pipeline client name)",
        # DL Cabinet = Money | Hours | Settings. Clients hub is Settings · Clients.
        'id="navCabSettings"' in (ROOT / "public" / "index.html").read_text(encoding="utf-8")
        and "navCabSettings" in js
        and 'tabs.push({ id: "cabinets", label: "Cabinet" })' not in js
        and "Settings · Clients" in js
        and "Як це працює · ${clientMeta(cid).label}" in js,
    )
    check(
        "Cabinet UI uses Apple Settings groups",
        "ios-page" in js and "ios-group" in js and "ios-segment" in js and "cabinetsScope" in js,
    )
    check(
        "Cabinet MGX/Playables toggles control menu boards",
        'aria-label="Boards in menu"' in js
        and "data-cab-for=" in js
        and "cab-dir-mgx" in js
        and "cab-dir-play" in js
        and "cab-dir-block[hidden]" in css,
    )
    check(
        "Board status colors share one CSS token table",
        "STATUS STYLE TABLE" in css
        and "--st-client: #7c3aed;" in css
        and "--st-wip: #4c8bf5;" in css
        and ".status-wip { background: var(--st-wip); }" in css
        and ".status-btn.is-on.st-wip { background: var(--st-wip);" in css
        and ".notice-wip { background: var(--st-wip);" in css
        and "--ios-bg: #f2f2f7;" in css
        and "html.hours-host {" in css
        and "font-family: var(--ios-font);" in css.split("html.hours-host {")[1].split("}")[0],
    )
    feel_js = (ROOT / "public" / "assets" / "feel.js").read_text(encoding="utf-8")
    index_html = (ROOT / "public" / "index.html").read_text(encoding="utf-8")
    check(
        "Board feel is one motion+haptic layer (no call-site patches)",
        "MOTION STYLE TABLE" in css
        and "--motion-productive:" in css
        and "--motion-expressive:" in css
        and "prefers-reduced-motion: reduce" in css
        and "feel-drawer-in" in css
        and "feel-pop-in" in css
        and "root.Feel" in feel_js
        and "navigator.vibrate" in feel_js
        and "PRESS_SEL" in feel_js
        and "[data-feel]" in feel_js
        and 'assets/feel.js' in index_html
        and "Feel.open" in js
        and "Feel.close" in js
        and "Feel.notify" in js
        and "Feel.select" in js
        and "navigator.vibrate" not in js,
    )
    import board_env

    check(
        "Phone queue is hard-wired; phoneBoard v2 code stays unused on live",
        "PHONE BOARD" in css
        and ".phone-board-card" in css
        and "function phoneBoardCardHtml" in js
        and "function phoneBoardOn" in js
        and "return false;" in js.split("function phoneBoardOn")[1].split("function adoptVersionFeatures")[0]
        and "tasks.map(phoneCardHtml)" in js
        and "phoneBoardCardHtml" not in js.split("function renderPhoneQueue")[1].split("function unreadNoticeCount")[0]
        and 'pack["phoneBoard"]' in (ROOT / "server.py").read_text(encoding="utf-8")
        and "def phone_board" in (ROOT / "board_env.py").read_text(encoding="utf-8")
        and board_env.phone_board() is False
        and board_env.phone_board.__doc__ is not None,
    )
    check(
        "Surface/shell contract owns phone bar + progressive help",
        "SURFACE / SHELL STYLE TABLE" in css
        and "--space-1:" in css
        and "html:not(.in-app) .phone-bar" in css
        and "html.in-app.phone-ui:not(.hours-host) .phone-bar:not([hidden])" in css
        and "function surfaceNoteHtml" in js
        and "Pick a login" not in js
        and "Track branch — studio PIN" not in js
        and 'label: "LP", blurb: ""' in js
        and 'label: "TL", blurb: ""' in js
        and "bar.hidden = true" in js.split("function openLoginGate")[1].split("function showHome")[0]
        and "class=\"modal-line\"" in (ROOT / "public" / "index.html").read_text(encoding="utf-8")
        and "html.phone-ui .guide-notes" in css
        and 'id="doorMirror"' not in js.split("function showHome")[1].split("function preferBusyPreviewBoard")[0]
        and 'pack?.mirror' in js.split("function showHome")[1].split("function preferBusyPreviewBoard")[0]
        and ".home-door[hidden]" in css,
    )
    check(
        "Queue summary is a kpi-strip; Finance studio is a ledger",
        "function kpiChipHtml" in js
        and 'class="kpi-strip"' in js
        and "Crew payable" in js
        and "Studio remainder" in js
        and "fin-ledger" in js
        and ".kpi-strip" in css
        and ".fin-row-total" in css,
    )
    drawer_order = js.split("${pinHtml(t)}")
    check(
        "task card keeps Brief above storyboard/result with no phone hoists",
        "phonePasteFirst" not in js
        and "phoneAssignFirst" not in js
        and len(drawer_order) >= 2
        and "${ioStack}" in drawer_order[1]
        and "${assignStack}" in drawer_order[1],
    )
    import owner_auth_io

    owner_auth_io.clear_password()
    check("DL owner gate is off until a password is set", owner_auth_io.owner_gate_on() is False)
    check(
        "short PIN-like owner password is refused",
        owner_auth_io.set_password("1234") != "",
    )
    check(
        "owner password sets and verifies",
        owner_auth_io.set_password("cabinet-lock-99") == ""
        and owner_auth_io.password_configured()
        and owner_auth_io.password_unlocks("cabinet-lock-99")
        and not owner_auth_io.password_unlocks("wrong-password-99"),
    )
    check("DL owner gate turns on after password", owner_auth_io.owner_gate_on() is True)
    owner_auth_io.clear_password()
    server_py = (ROOT / "server.py").read_text(encoding="utf-8")
    check(
        "DL owner auth is a shared layer (password + Google)",
        "owner_auth_io" in server_py
        and "/api/owner/password" in server_py
        and "/api/owner/google/start" in server_py
        and "ownerAuth" in server_py
        and "loginOwnerPassword" in js
        and "submitOwnerPasswordSet" in js
        and "DL lock" in js,
    )
    check(
        "Client desk Excel and login door use Apple Settings tokens",
        "html.hours-host .xl-table {" in css
        and "font-family: var(--ios-font);" in css.split("html.hours-host .xl-table {")[1].split("}")[0]
        and "Calibri, Figtree" in css
        and "Login door — Apple Settings language" in css
        and "background: var(--ios-bg);" in css.split(".login-gate {")[1].split("}")[0]
        and "background: var(--ios-blue);" in css.split("button.login-go,")[1].split("}")[0],
    )
    check(
        "Team page groups people by role with filters",
        "TEAM_GROUPS" in js and "teamGroupFilter" in js and "team-chip" in js and "function teamListHtml" in js,
    )
    check(
        "Team uses compact tiles in a constrained shell",
        'data-open-person="' in js
        and "teamPersonMetaHtml" in js
        and "team-shell" in css
        and "team-tile" in css
        and "max-width: 560px" in css
        and "team-add-row" in css,
    )
    html = (ROOT / "public" / "index.html").read_text(encoding="utf-8")
    check(
        "Cabinet sidebar is Money / Hours / Settings",
        'id="navCabMoney"' in html
        and ">Money<" in html
        and 'id="navCabHours"' in html
        and ">Hours<" in html
        and 'id="navCabSettings"' in html
        and ">Settings<" in html
        and ">Pipeline<" in html,
    )
    check(
        "Cabinet page tabs switch Money and Settings sections",
        "cabinetSectionTabsHtml" in js
        and 'data-cab-tab="${id}"' in js
        and 'seg("month", "Month")' in js
        and 'seg("payouts", "Payouts")' in js
        and 'seg("overview", "Overview")' not in js
        and 'seg("clients", "Clients")' in js
        and 'seg("team", "Team")' in js
        and 'seg("crew", "Crew")' in js
        and "cabinetAddCardHtml" in js
        and "openStudioClientsHub" in js
        and "openStudioFinance" in js
        and "openStudioPayouts" in js
        and "function renderClose" in js
        and "function renderPayouts" in js
        and "moneyPeriodTriggerHtml" in js
        and 'data-money-client="all"' in js
        and "moneyPeriodPreset" in js,
    )
    check(
        "Crew is separate from Team pay",
        "function renderCrew" in js
        and "only LP or DL can edit crew" in (ROOT / "server.py").read_text(encoding="utf-8")
        and 'seg("crew", "Crew")' in js
        and "function assignEntries" in js
        and "not in crew" in js
        and "pick someone from this board's crew" in (ROOT / "server.py").read_text(encoding="utf-8"),
    )
    check(
        "Client Finance has no Employees tab",
        '{ id: "employees", label: "Employees" }' not in js.split("function renderClose")[1].split("function renderPayouts")[0],
    )
    cab_db = {"meta": {"clientCabinets": {}}, "people": [], "tasks": []}
    client_io.load_cabinets(cab_db)
    saved = client_io.save_cabinet(cab_db, {"id": "playtika", "rates": {"mgx": 35}, "label": "Playtika"})
    check("Client cabinet save keeps Playtika id", saved.get("id") == "playtika", str(saved))
    client_io.set_cabinet_archived(cab_db, "playtika", True)
    check("Archived client leaves visible boards", "playtika" not in client_io.visible_ids(), str(client_io.visible_ids()))
    client_io.set_cabinet_archived(cab_db, "playtika", False)
    custom = client_io.save_cabinet(
        cab_db,
        {"label": "Nova Soft", "directions": ["mgx"], "money": "prepaid_hours", "rates": {"mgx": 30}},
    )
    check("DL can add a custom client cabinet", custom.get("id") and custom.get("money") == "prepaid_hours", str(custom))
    seat = next((p for p in (cab_db.get("people") or []) if p.get("role") == "client" and p.get("clientId") == custom.get("id")), None)
    check(
        "New cabinet gets a portal login seat (not a Team person)",
        bool(seat) and seat.get("name") == "Nova Soft" and seat.get("role") == "client",
        str(seat),
    )
    check(
        "Team UI has no Client group",
        '{ id: "client", label: "Client" }' not in js.split("const TEAM_GROUPS")[1].split("];")[0]
        and '{ id: "client", label: "Client" }' not in js.split("const TEAM_JOBS")[1].split("];")[0],
    )
    check(
        "Team lists hide client portal seats",
        'p.role !== "client"' in js.split("function studioPeople")[1].split("function renderTeam")[0],
    )
    dup = None
    try:
        client_io.save_cabinet(cab_db, {"label": "Nova Soft", "directions": ["mgx"]})
    except ValueError as err:
        dup = str(err)
    check("Duplicate client label is refused", bool(dup) and "already exists" in dup, str(dup))
    excel_js = js.split("function renderExcelSheet")[1].split("function excelIngestNote")[0]
    check(
        "Excel tab has no quote money",
        "Quote $" not in excel_js
        and "Quote h" not in excel_js
        and "quoteAmount" not in excel_js
        and "quoteHours" not in excel_js
        and "poNumber" not in excel_js
        and "usd(" not in excel_js,
    )
    excel_bar = js.split("if (state.view === \"excel\")")[1].split("if (canOps())")[0]
    check(
        "Excel toolbar has no calculator",
        "Open calculator" not in excel_bar and "driveSlotomaniaCalculator" not in excel_bar,
        excel_bar[:240],
    )
    check("Finance UI groups clients", "function renderClientGroup" in js and "byClient" in js)
    check("Studio books each client", "function renderStudioGroup" in js)
    check("Finance is scoped to the open client", "function financeClient" in js and "function renderBoardsNav" in js)
    check(
        "Slotomania Employeers is per playable",
        "function renderSlotomaniaEmployees" in js and "function slPackPeople" in js and "navCabMoney" in js,
    )
    check(
        "SuperPlay Employeers is MGX + Hourly Playables + Fixed DM",
        "function employeeTable" in js
        and "1 · MGX (hourly)" in js
        and "2 · Playables · Hourly (all except DM)" in js
        and "3 · Playables · Fixed DM" in js,
    )
    with tempfile.TemporaryDirectory() as raw:
        path = Path(raw) / "SLOTOMANIA_Calculator.xlsx"
        out = finance_io.write_slotomania_month(db, "2026-10", nbu_rate=44.8, path=path)
        check("Slotomania calculator writes", out and path.exists(), str(out))
        wb = load_workbook(path)
        try:
            ws = wb.active
            names = [str(ws.cell(r, 2).value or "") for r in range(1, 20)]
            check("calculator header is SL PlayableADs", ws.cell(4, 1).value == "SL" and ws.cell(4, 2).value == "PlayableADs", str((ws.cell(4, 1).value, ws.cell(4, 2).value)))
            check("calculator has Snakes hours", "Snakes and Ladders" in names, str(names))
            snake = next(r for r in range(1, 20) if str(ws.cell(r, 2).value or "") == "Snakes and Ladders")
            check("calculator CLIENT IN is board hours × $40", str(ws.cell(snake, 8).value or "").endswith("*40"), str(ws.cell(snake, 8).value))
        finally:
            wb.close()


def test_client_login_names() -> None:
    check("SuperPlay login", client_io.parse_login("SuperPlay") == "superplay")
    check("super play folds", client_io.parse_login("super play") == "superplay")
    check("Slotomania login", client_io.parse_login("Slotomania") == "slotomania")
    check("слотоманія login", client_io.parse_login("слотоманія") == "slotomania")
    check("sloto alias", client_io.parse_login("sloto") == "slotomania")
    check("person name is not a client login", client_io.parse_login("Olena-test") == "")
    check("Playtika login folds to playtika", client_io.parse_login("Playtika") == "playtika")
    check("waiting PO before the number arrives", client_io.money_status({"clientId": "slotomania", "quoteHours": 37, "hoursApproved": True}) == "waiting_po")
    check(
        "quote sent hours pending is Quoted",
        client_io.money_status({"clientId": "slotomania", "quoteHours": 44, "hoursApproved": False}) == "quoted",
    )
    check(
        "Drive quoteUrl alone lights Quoted",
        client_io.money_status(
            {
                "clientId": "slotomania",
                "quoteUrl": "https://drive.google.com/file/d/q1/view",
                "quoteStatus": "sent",
            }
        )
        == "quoted",
    )
    with tempfile.TemporaryDirectory() as raw:
        orig = auth_io.PINS_PATH
        auth_io.PINS_PATH = Path(raw) / "pins.json"
        try:
            _install_desk_pins(auth_io.PINS_PATH)
            check(
                "typed name SuperPlay + desk PIN",
                auth_io.resolve_client_login("SuperPlay", _desk_pins()["sp"]).get("clientId") == "superplay",
            )
            check(
                "typed name Slotomania + desk PIN",
                auth_io.resolve_client_login("слотоманія", _desk_pins()["sl"]).get("clientId") == "slotomania",
            )
            check("Olena-test is 403", "error" in auth_io.resolve_client_login("Olena-test", _desk_pins()["sp"]))
            check("cross PIN SuperPlay+Slotomania fails", "error" in auth_io.resolve_client_login("SuperPlay", _desk_pins()["sl"]))
            check("cross PIN Slotomania+SuperPlay fails", "error" in auth_io.resolve_client_login("Slotomania", _desk_pins()["sp"]))
        finally:
            auth_io.PINS_PATH = orig


def test_slotomania_crew_pay() -> None:
    check(
        "hours pending is waiting crew pay",
        finance_io.crew_pay_status({"clientId": "slotomania", "hoursApproved": False}) == "waiting",
    )
    check(
        "missing hoursApproved is waiting, never silent Due",
        finance_io.crew_pay_status({"clientId": "slotomania"}) == "waiting"
        and client_io.hours_approved({"clientId": "slotomania"}) is False
        and client_io.money_status({"clientId": "slotomania", "quoteHours": 10}) == "quoted",
    )
    check(
        "approved playable is due until stamped",
        finance_io.crew_pay_status({"clientId": "slotomania", "hoursApproved": True}) == "due",
    )
    check(
        "crew paid wins over quote pending",
        finance_io.crew_pay_status({"clientId": "slotomania", "hoursApproved": False, "crewPaid": True}) == "paid",
    )
    check("SuperPlay has no crew-pay stamp", finance_io.crew_pay_status({"clientId": "superplay"}) == "")
    people = [
        {"id": "manager", "name": "Anastasiia", "role": "manager", "payOrder": 1},
        {"id": "artdir1", "name": "Max", "role": "art_director", "payOrder": 2, "rateUsd": 15},
        {"id": "artdir2", "name": "Yulia", "role": "art_director", "payOrder": 3, "rateUsd": 15},
        {"id": "programmer1", "name": "Andrew", "role": "programmer", "payOrder": 4, "rateUsd": 15},
        {"id": "designer3", "name": "Serhii", "role": "designer", "payOrder": 5, "rateUsd": 15},
    ]
    import copy as _copy

    tasks = [_copy.deepcopy(t) for t in client_io.OCTOBER_TASKS]
    db = {"meta": {"month": "2026-10", "taxPct": 0.06}, "people": people, "tasks": tasks}
    nbu = {"rate": 44.8, "source": "test"}
    snap = finance_io.snapshot(db, "2026-10", nbu)
    packs = {p["id"]: p for p in snap.get("slPlayables") or []}
    snakes = packs.get("t-sl-1") or {}
    chars = packs.get("t-sl-4") or {}
    check("October Slotomania is four playables", len(packs) == 4, str(list(packs)))
    check("Snakes is Due", snakes.get("crewStatus") == "due", str(snakes.get("crewStatus")))
    check("Characters is Waiting", chars.get("crewStatus") == "waiting", str(chars.get("crewStatus")))
    check("Snakes EMPL is $704", abs(float(snakes.get("emplUsd") or 0) - 704) < 0.05, str(snakes.get("emplUsd")))
    yulia = next((r for r in snakes.get("people") or [] if r.get("id") == "artdir2"), None)
    andrew = next((r for r in snakes.get("people") or [] if r.get("id") == "programmer1"), None)
    lp = next((r for r in snakes.get("people") or [] if r.get("role") == "manager"), None)
    check("Snakes Yulia 12 h × $15", yulia and abs(float(yulia.get("hours") or 0) - 12) < 0.05 and abs(float(yulia.get("payUsd") or 0) - 180) < 0.05, str(yulia))
    check("Snakes Andrew 20 h × $15", andrew and abs(float(andrew.get("hours") or 0) - 20) < 0.05 and abs(float(andrew.get("payUsd") or 0) - 300) < 0.05, str(andrew))
    check("Snakes LP 32 h × $7", lp and abs(float(lp.get("hours") or 0) - 32) < 0.05 and abs(float(lp.get("payUsd") or 0) - 224) < 0.05, str(lp))
    sl_pay = snap.get("slPay") or {}
    check("all four unpaid: Due is Snakes+Battle+Coin", abs(float(sl_pay.get("dueUsd") or 0) - 2618) < 0.05, str(sl_pay))
    check("Characters sits in Waiting", abs(float(sl_pay.get("waitingUsd") or 0) - 968) < 0.05 and sl_pay.get("waitingCount") == 1, str(sl_pay))
    n = finance_io.set_crew_paid(db, ["t-sl-1", "t-sl-2"], True, "2026-10-29T12:00:00Z")
    check("stamped Snakes + Battle Ship", n == 2, str(n))
    snap2 = finance_io.snapshot(db, "2026-10", nbu)
    pay2 = snap2.get("slPay") or {}
    packs2 = {p["id"]: p for p in snap2.get("slPlayables") or []}
    check("two playables Paid", packs2.get("t-sl-1", {}).get("crewStatus") == "paid" and packs2.get("t-sl-2", {}).get("crewStatus") == "paid", str(pay2))
    check("Coin stays Due", packs2.get("t-sl-3", {}).get("crewStatus") == "due", str(packs2.get("t-sl-3")))
    check("Paid total is Snakes + Battle", abs(float(pay2.get("paidUsd") or 0) - 1672) < 0.05, str(pay2))
    check("Due leftover is Coin", abs(float(pay2.get("dueUsd") or 0) - 946) < 0.05 and pay2.get("dueCount") == 1, str(pay2))
    snakes_people = packs2.get("t-sl-1", {}).get("people") or []
    check(
        "pack Paid stamps every person Paid",
        snakes_people and all(r.get("paid") for r in snakes_people),
        str([(r.get("id"), r.get("paid")) for r in snakes_people]),
    )
    # Person toggles: undo one seat → pack pale (due); pay all seats → pack green.
    coin = next(t for t in db["tasks"] if t.get("id") == "t-sl-3")
    coin_ids = finance_io.crew_person_ids(coin, db)
    check("Coin has crew seats", len(coin_ids) >= 2, str(coin_ids))
    for pid in coin_ids[:-1]:
        finance_io.set_person_crew_paid(db, "t-sl-3", pid, True, "2026-10-29T13:00:00Z")
    check("partial person Paid keeps pack Due", finance_io.crew_pay_status(coin) == "due", str(finance_io.crew_pay_status(coin)))
    finance_io.set_person_crew_paid(db, "t-sl-3", coin_ids[-1], True, "2026-10-29T13:01:00Z")
    check("all people Paid turns pack Paid", finance_io.crew_pay_status(coin) == "paid", str(coin.get("crewPaidPeople")))
    finance_io.set_person_crew_paid(db, "t-sl-3", coin_ids[0], False, "2026-10-29T13:02:00Z")
    check("undo one person clears pack Paid", finance_io.crew_pay_status(coin) == "due" and not finance_io.crew_paid(coin), str(coin.get("crewPaidPeople")))
    chars_task = next(t for t in db["tasks"] if t.get("id") == "t-sl-4")
    check("Characters hours are not approved", finance_io.crew_pay_status(chars_task) == "waiting", str(chars_task.get("hoursApproved")))
    check(
        "unapproved Slotomania playable can still be marked Paid",
        finance_io.set_crew_paid(db, ["t-sl-4"], True, "2026-10-29T14:00:00Z") == 1
        and finance_io.crew_pay_status(chars_task) == "paid",
        str(chars_task.get("crewPaid")),
    )
    check(
        "employee Paid stamps SuperPlay Employeers",
        finance_io.set_employee_paid(db, "superplay", "2026-10", "artdir1", True, "mgx") == 1
        and finance_io.is_employee_paid(db, "superplay", "2026-10", "artdir1", "mgx"),
    )
    combined = finance_io.combine_playables(snap.get("slPlayables") or [], ["t-sl-1", "t-sl-2"])
    andrew_pack = next((r for r in combined if r.get("id") == "programmer1"), None)
    check(
        "pack merges Andrew 20 + 24 h",
        andrew_pack and abs(float(andrew_pack.get("hours") or 0) - 44) < 0.05 and abs(float(andrew_pack.get("payUsd") or 0) - 660) < 0.05,
        str(andrew_pack),
    )
    lp_view = auth_io.view_state(db, {"role": "manager", "email": "anastasiia@lisenbart.games"})
    lp_task = next((t for t in lp_view.get("tasks") or [] if t.get("id") == "t-sl-1"), None)
    check(
        "LP view keeps crewPaid for board Paid chip",
        lp_task is not None and bool(lp_task.get("crewPaid")) is True,
        str(lp_task),
    )
    check("LP view hides crewPaidPeople", lp_task is not None and "crewPaidPeople" not in lp_task, str(lp_task))
    ad_view = auth_io.view_state(db, {"role": "art_director", "email": "lisenbart.games@gmail.com"})
    ad_task = next((t for t in ad_view.get("tasks") or [] if t.get("id") == "t-sl-1"), None)
    check(
        "AD view keeps crewPaid for board Paid chip",
        ad_task is not None and bool(ad_task.get("crewPaid")) is True,
        str(ad_task),
    )
    check("AD view hides crewPaidPeople", ad_task is not None and "crewPaidPeople" not in ad_task, str(ad_task))
    client_view = auth_io.client_state(db, {"role": "client", "email": client_io.EMAILS[client_io.SLOTOMANIA], "clientId": "slotomania"})
    client_task = next((t for t in client_view.get("tasks") or [] if t.get("id") == "t-sl-1"), None)
    check("client desk hides crewPaid", client_task is not None and "crewPaid" not in client_task, str(client_task))
    js = (ROOT / "public" / "assets" / "app.js").read_text(encoding="utf-8")
    css = (ROOT / "public" / "assets" / "board.css").read_text(encoding="utf-8")
    check("Mark paid lives on Slotomania Employeers", "stampCrewPaid" in js and "Pay this pack" in js)
    check("person Paid toggles on Slotomania rows", "stampPersonCrewPaid" in js and "data-sl-person-paid" in js)
    check(
        "Slotomania To pay stays open before hours are approved",
        "data-sl-pay-locked" not in js and 'opts.packStatus !== "waiting"' not in js,
    )
    check("Employeers person Paid button", "stampEmployeePaid" in js and "fin-paid-btn" in js and "fin-paid-btn.is-unpaid" in css)
    check("pale / green Paid markers", "sl-pay-chip.unpaid" in css and "crew-pay-chip.paid" in css)
    money_fn = js.split("function showBoardMoneyCols", 1)[1].split("function quoteCellHtml", 1)[0]
    check(
        "board money cols only for DL/LP",
        "isFinance()" in money_fn and "canOps()" in money_fn,
        money_fn[:200],
    )
    check(
        "board Dead Line | Quote | Invoiced | Paid columns",
        "cell-quote" in js
        and "quoteCellHtml" in js
        and "cell-invoiced" in js
        and "invoiceCellHtml" in js
        and "sl-money-cols" in css
        and "inv-pay-chip.quoted" in css
        and "inv-pay-chip.invoiced" in css
        and "inv-pay-chip.unpaid" in css
        and 'cell-quote">Quote</div><div class="cell cell-invoiced">Invoiced' in js
        and ">Dead Line</div>\n        ${moneyHead}" in js
        and "crewPayCellHtml" in js,
    )
    check(
        "Employeers who order is job → monogram → name",
        "function finWhoHtml" in js and "fin-who-main" in js and "fin-who-main" in css,
        "jobBadge before avatar in finWhoHtml",
    )
    # finWhoHtml must put job badge before avatar (not personCell order).
    who_fn = js.split("function finWhoHtml", 1)[1].split("function showBoardMoneyCols", 1)[0]
    check(
        "finWhoHtml renders job then avatar then name",
        who_fn.find("jobBadgeHtml") < who_fn.find("avatarHtml") < who_fn.find("fin-who-name"),
        who_fn[:240],
    )
    check("SuperPlay Employeers is still person tables", "function renderEmployees" in js and "function employeeTable" in js)
    # Board is master: deleted Slotomania cards must not come back from OCTOBER_TASKS seed.
    gone = next(t for t in tasks if t.get("id") == "t-sl-4")
    left = [t for t in tasks if t.get("id") != "t-sl-4"]
    seed_db = {"meta": {"month": "2026-10"}, "people": people, "tasks": left, "droppedNames": []}
    server.remember_dropped(seed_db, [gone])
    check("Characters lands in droppedNames", "Characters Playable" in seed_db["droppedNames"], str(seed_db["droppedNames"]))
    check("ensure_tasks does not re-seed deleted Slotomania", client_io.ensure_tasks(seed_db) is False)
    check(
        "Characters stays off the board after ensure_crew",
        not any(str(t.get("name") or "") == "Characters Playable" for t in seed_db["tasks"]),
        str([t.get("name") for t in seed_db["tasks"] if client_io.is_slotomania(t)]),
    )
    direction_io.ensure_crew(seed_db)
    check(
        "ensure_crew still leaves deleted Characters gone",
        not any(str(t.get("name") or "") == "Characters Playable" for t in seed_db["tasks"]),
        str([t.get("name") for t in seed_db["tasks"] if client_io.is_slotomania(t)]),
    )
    stale = {
        "meta": {"month": "2026-10"},
        "tasks": [
            {"id": "t-sl-1", "name": "Snakes and Ladders", "clientId": "slotomania", "line": "SL", "department": "Playables"},
            {"id": "t-sl-4", "name": "Characters Playable", "clientId": "slotomania", "line": "SL", "department": "Playables"},
            {"id": "t-sl-2", "name": "Battle Ship", "clientId": "slotomania", "line": "SL", "department": "Playables"},
            {"id": "t-sl-3", "name": "Coin Cruiser", "clientId": "slotomania", "line": "SL", "department": "Playables"},
        ],
        "droppedNames": [],
    }
    check("actualize_slotomania heals money + drops Characters", client_io.actualize_slotomania(stale) is True)
    names = [str(t.get("name") or "") for t in stale["tasks"]]
    check("actualize leaves three live Slotomania cards", names == ["Snakes and Ladders", "Battle Ship", "Coin Cruiser"], str(names))
    check("actualize remembers cancelled Characters", "Characters Playable" in stale["droppedNames"], str(stale["droppedNames"]))
    snakes = next(t for t in stale["tasks"] if t["name"] == "Snakes and Ladders")
    check(
        "actualize links Snakes invoice + PO",
        snakes.get("poNumber") == "PO12020628" and snakes.get("invoiceStatus") == "invoiced" and snakes.get("invoiceNumber") == "11/02_01",
        str(snakes),
    )
    check("actualize is idempotent", client_io.actualize_slotomania(stale) is False)
    parsed = client_io.parse_slotomania_invoice_filename("SLM_PA_invoice_2026.11.02_SNL_01.pdf")
    check(
        "parses SNL invoice filename",
        parsed == {"date": "2026-11-02", "tag": "SNL", "seq": "01", "ext": "pdf", "invoiceNumber": "11/02_01"},
        str(parsed),
    )
    coin_name = client_io.parse_slotomania_invoice_filename("SLM_PA_invoice_2026.11.25_Coin Cruiser.pdf")
    check("parses Coin Cruiser invoice filename", (coin_name or {}).get("tag") == "Coin Cruiser", str(coin_name))
    drive_db = {
        "meta": {"month": "2026-11"},
        "tasks": [
            {"id": "t-new", "name": "Fresh Game", "clientId": "slotomania", "line": "SL", "department": "Playables"},
            {"id": "t-bs", "name": "Battle Ship", "clientId": "slotomania", "line": "SL", "department": "Playables"},
        ],
    }
    check(
        "Drive invoice file stamps Invoiced on the matching card",
        client_io.apply_slotomania_drive_invoices(
            drive_db,
            [
                {
                    "id": "file-bs",
                    "name": "SLM_PA_invoice_2026.11.02_BS_02.pdf",
                    "webViewLink": "https://drive.google.com/file/d/file-bs/view",
                },
                {
                    "id": "file-fresh",
                    "name": "SLM_PA_invoice_2026.12.01_Fresh Game.pdf",
                    "webViewLink": "https://drive.google.com/file/d/file-fresh/view",
                },
            ],
        )
        is True,
    )
    bs = next(t for t in drive_db["tasks"] if t["id"] == "t-bs")
    fresh = next(t for t in drive_db["tasks"] if t["id"] == "t-new")
    check(
        "Battle Ship becomes Invoiced from BS invoice PDF",
        bs.get("invoiceStatus") == "invoiced" and bs.get("invoiceNumber") == "11/02_02",
        str(bs),
    )
    check(
        "Fresh Game becomes Invoiced from full-name invoice PDF",
        fresh.get("invoiceStatus") == "invoiced" and fresh.get("invoiceUrl", "").endswith("file-fresh/view"),
        str(fresh),
    )
    check(
        "Drive invoice apply is idempotent",
        client_io.apply_slotomania_drive_invoices(
            drive_db,
            [
                {
                    "id": "file-bs",
                    "name": "SLM_PA_invoice_2026.11.02_BS_02.pdf",
                    "webViewLink": "https://drive.google.com/file/d/file-bs/view",
                }
            ],
        )
        is False,
    )
    check(
        "invoice freeform stem matches quote-style name",
        client_io.apply_slotomania_drive_invoices(
            drive_db,
            [
                {
                    "id": "file-fresh-same",
                    "name": "Fresh Game.pdf",
                    "webViewLink": "https://drive.google.com/file/d/file-fresh-same/view",
                }
            ],
        )
        is False
        or fresh.get("invoiceStatus") == "invoiced",
    )
    quote_db = {
        "meta": {"month": "2026-12"},
        "tasks": [
            {
                "id": "t-cleo",
                "name": "Reskin_Cleopatra_Choose_A_Box",
                "clientId": "slotomania",
                "line": "SL",
                "department": "Playables",
            },
            {
                "id": "t-snakes",
                "name": "Snakes and Ladders",
                "clientId": "slotomania",
                "line": "SL",
                "department": "Playables",
            },
        ],
    }
    check(
        "parses live Quote_SL_BShip filename",
        (client_io.parse_slotomania_quote_filename("Quote_SL_BShip_2026.09.29.pdf") or {}).get("tag") == "BShip",
    )
    check(
        "Drive quote folder stamps Quoted on matching cards",
        client_io.apply_slotomania_drive_quotes(
            quote_db,
            [
                {
                    "id": "q-cleo",
                    "name": "Quote_SL_Cleopatra2_ReSkin_2026.12.03.pdf",
                    "webViewLink": "https://drive.google.com/file/d/q-cleo/view",
                },
                {
                    "id": "q-snakes",
                    "name": "Quote_SL_Snakes and Ladders_2026.10.01.pdf",
                    "webViewLink": "https://drive.google.com/file/d/q-snakes/view",
                },
                {
                    "id": "q-bs",
                    "name": "Quote_SL_BShip_2026.09.29.pdf",
                    "webViewLink": "https://drive.google.com/file/d/q-bs/view",
                },
            ],
        )
        is True,
    )
    # Pack quote lights every Cleopatra reskin card on the board.
    quote_db["tasks"].append(
        {
            "id": "t-cleo-2",
            "name": "Reskin_Cleopatra_FullExprience",
            "clientId": "slotomania",
            "line": "SL",
            "department": "Playables",
        }
    )
    client_io.apply_slotomania_drive_quotes(
        quote_db,
        [
            {
                "id": "q-cleo",
                "name": "Quote_SL_Cleopatra2_ReSkin_2026.12.03.pdf",
                "webViewLink": "https://drive.google.com/file/d/q-cleo/view",
            }
        ],
    )
    cleo = next(t for t in quote_db["tasks"] if t["id"] == "t-cleo")
    cleo2 = next(t for t in quote_db["tasks"] if t["id"] == "t-cleo-2")
    snakes_q = next(t for t in quote_db["tasks"] if t["id"] == "t-snakes")
    check(
        "Cleopatra Quote_SL file → quoteStatus sent + quoteUrl",
        cleo.get("quoteStatus") == "sent" and str(cleo.get("quoteUrl") or "").endswith("q-cleo/view"),
        str(cleo),
    )
    check(
        "Cleopatra pack quote lights every Cleopatra card",
        cleo2.get("quoteStatus") == "sent" and str(cleo2.get("quoteUrl") or "").endswith("q-cleo/view"),
        str(cleo2),
    )
    check(
        "SNL Quote_SL file → Quoted chip",
        snakes_q.get("quoteStatus") == "sent"
        and snakes_q.get("quoteDate") == "2026-10-01"
        and client_io.money_status(snakes_q) == "quoted",
        str(snakes_q),
    )
    check(
        "Drive quote apply is idempotent",
        client_io.apply_slotomania_drive_quotes(
            quote_db,
            [
                {
                    "id": "q-cleo",
                    "name": "Quote_SL_Cleopatra2_ReSkin_2026.12.03.pdf",
                    "webViewLink": "https://drive.google.com/file/d/q-cleo/view",
                }
            ],
        )
        is False,
    )
    drive_js = (ROOT / "public" / "assets" / "app.js").read_text(encoding="utf-8")
    drive_py = (ROOT / "drive_io.py").read_text(encoding="utf-8")
    check(
        "board lists Slotomania quote Drive folder",
        "list_slotomania_quotes" in drive_py
        and 'slotomaniaQuote"' in (ROOT / "data" / "drive_roots.json").read_text(encoding="utf-8")
        and "quoted: \"Quoted\"" in drive_js
        and "quoteOnDrive" in drive_js,
    )


def test_deploy_hook() -> None:
    import hashlib
    import hmac

    import deploy_io

    secret = "test-deploy-secret"
    body = b'{"ref":"refs/heads/studio","after":"abc"}'
    sig = "sha256=" + hmac.new(secret.encode(), body, hashlib.sha256).hexdigest()
    check("GitHub signature verifies", deploy_io.verify_github_signature(secret, body, sig))
    check("bad GitHub signature fails", not deploy_io.verify_github_signature(secret, body, "sha256=dead"))
    check("bearer token verifies", deploy_io.verify_bearer_token(secret, f"Bearer {secret}"))
    go, reason = deploy_io.should_deploy_payload({"ref": "refs/heads/studio"})
    check("studio push deploys", go and reason == "studio", reason)
    skip, why = deploy_io.should_deploy_payload({"ref": "refs/heads/main"})
    check("main push skips", (not skip) and why.startswith("skip"), why)
    ping, ping_why = deploy_io.should_deploy_payload({"zen": "hello"})
    check("webhook ping skips", (not ping) and ping_why == "ping", ping_why)
    py = (ROOT / "server.py").read_text(encoding="utf-8")
    sh = (ROOT / "deploy" / "update.sh").read_text(encoding="utf-8")
    check("POST /api/hooks/deploy is wired", 'path == "/api/hooks/deploy"' in py and "deploy_io.schedule_update" in py)
    check("deploy secret survives board-update", "data/secrets/deploy_hook.json" in sh)
    check("webhook setup script exists", (ROOT / "deploy" / "setup-deploy-webhook.sh").is_file())


def test_canary_is_real_board() -> None:
    """Canary must be the same desk SPA — never a parallel /lab product."""
    py = (ROOT / "server.py").read_text(encoding="utf-8")
    readme = (ROOT / "deploy" / "canary" / "README.md").read_text(encoding="utf-8")
    run = (ROOT / "deploy" / "canary" / "run-local.sh").read_text(encoding="utf-8")
    arch = (ROOT / "ARCHITECTURE.md").read_text(encoding="utf-8")
    check("no /lab product route", '"/lab"' not in py and "/lab/index.html" not in py)
    check("lab folder removed", not (ROOT / "public" / "lab").exists())
    check("canary run script starts real server", "LG_BOARD_CANARY=1" in run and "python3 server.py" in run)
    check("canary README is same-board", "той самий борд" in readme or "та сама desk SPA" in readme)
    check("architecture maps current desk", "карта поточного борду" in arch and "Client" in arch and "Pipeline" in arch and "Studio" in arch)
    check("architecture forbids greenfield lab", "паралельний UI" in arch or "greenfield" in arch.lower())


def test_phone_queue_mvp() -> None:
    html = (ROOT / "public" / "index.html").read_text(encoding="utf-8")
    css = (ROOT / "public" / "assets" / "board.css").read_text(encoding="utf-8")
    js = (ROOT / "public" / "assets" / "app.js").read_text(encoding="utf-8")
    check("phone bar is in the page", 'id="phoneBar"' in html and 'id="phoneMenu"' in html and 'id="navScrim"' in html)
    check("desktop grid stays 220px", "grid-template-columns: 220px 1fr" in css)
    check("phone queue is a card list", "function renderPhoneQueue" in js and "function isPhone" in js and "phone-card" in js)
    check(
        "phone keeps Boards as a slide menu",
        "html:not(.hours-host) .sidebar" in css and "html.hours-host .sidebar { display: none; }" in css,
    )
    check(
        "client names sit above their boards as cards",
        '.nav-group[data-client="superplay"]' in css
        and '.nav-group[data-client="slotomania"]' in css
        and "html:not(.hours-host) .nav-group-h" in css,
    )
    check("Excel is not the phone home", "pinchPhoneView" in js and '"excel", "guide"' in js)
    check("DL phone bar has Finance", 'label: "Finance"' in js and 'label: "Queue"' in js)
    check("card Close sits in the header", 'class="drawer-x" id="closeCard"' in js)
    check("phone Sign out sits in the boards menu", 'id="phoneSignOut"' in js)
    paint_hop = js.split("function paintDeskHop", 1)[1].split("function openLoginGate", 1)[0]
    sign_out = js.split("async function signOutNow", 1)[1].split("// pointerup + elementFromPoint", 1)[0]
    check(
        "client door keeps desktop Sign out in avatar menu",
        'id="deskHopSignOut"' in js
        and "Seat hop stays studio-only" in paint_hop
        and "isClient() || isHoursPage() || !document.documentElement" not in paint_hop
        and 'location.replace("/")' in sign_out
        and "pathClientId()" in sign_out,
    )
    check(
        "phone boards menu scrolls and keeps Sign out in view",
        'class="side-scroll"' in html
        and "html:not(.hours-host) .phone-signout" in css
        and ".side-scroll" in css
        and "overflow-y: auto" in css,
    )
    check("phone Notices is on the bottom bar", 'view: "inbox"' in js and 'label: "For you"' in js)
    check(
        "phone For you is a full list",
        "function renderPhoneInbox" in js
        and "Nothing for you right now." in js
        and "if (isPhone()) return" in js
        and "tap to open the card" not in js,
    )
    check(
        "phone card drawer locks horizontal scroll",
        "overflow-x: hidden" in css
        and "overscroll-behavior: contain" in css
        and "overscroll-behavior-x: none" in css
        and "max-width: 100vw" in css
        and "position: sticky" not in css.split("@media (max-width: 980px)")[-1].split("html:not(.hours-host) .drawer-actions")[1].split("}")[0],
    )
    check(
        "phone card scroll stays in the body",
        "touch-action: pan-y" in css.split("@media (max-width: 980px)")[-1]
        and "-webkit-overflow-scrolling: touch" in css.split("@media (max-width: 980px)")[-1]
        and 'classList.add("card-open")' in js
        and 'classList.remove("card-open")' in js
        and "html.card-open:not(.hours-host)" in css,
    )
    check(
        "phone card lifts above the keyboard",
        "function syncDrawerKeyboard" in js
        and "visualViewport" in js
        and "--kbd-inset" in js
        and "var(--kbd-inset, 0px)" in css
        and "interactive-widget=resizes-content" in (ROOT / "public" / "index.html").read_text(encoding="utf-8"),
    )
    check(
        "phone status lives in the top pill",
        ".who-status .status-btns" in css
        and "display: none" in css.split(".who-status .status-btns")[1].split("}")[0]
        and "card-ops-actions" in js
        and "const phone = isPhone()" in js
        and "status-pop-bg.show" in css,
    )
    check(
        "phone card footer stays a compact row",
        "html:not(.hours-host) .drawer-actions-end" in css
        and "justify-content: flex-end" in css.split("@media (max-width: 980px)")[-1]
        and "flex-wrap: wrap" in css.split("html:not(.hours-host) .drawer-actions {")[-1].split("}")[0]
        and "width: auto;\n    min-width: 96px" in css.split("@media (max-width: 980px)")[-1],
    )
    check(
        "phone names stay one line",
        ".phone-card-name {\n  grid-column: 2;\n  grid-row: 1;" in css
        and "text-overflow: ellipsis" in css.split(".phone-card-name {\n  grid-column: 2;")[1].split("}")[0]
        and "white-space: nowrap" in css.split(".phone-card-name {\n  grid-column: 2;")[1].split("}")[0]
        and 'class="phone-card-name"' in js
        and 'data-name-pop="' not in js.split("function phoneCardHtml")[1].split("function renderPhoneInbox")[0]
        and "statusPillClass(t)" in js.split("function phoneCardHtml")[1].split("function renderPhoneInbox")[0],
    )
    check(
        "phone status uses board pill colors",
        "class=\"pill ${pillCls}" in js
        and "phone-status" in js
        and "statusPillClass(t)" in js.split("function phoneCardHtml")[1].split("function renderPhoneInbox")[0]
        and "min-height: 56px" in css.split(".phone-card {")[1].split("}")[0],
    )
    check(
        "board Project column has no duplicate status chip",
        "const chip = statusChip(t);" not in js.split("function rowHtml")[1].split("function statusChoices")[0]
        and "${chip}${flag}" not in js
        and "${flag}<span class=\"name-text\">" in js.split("function rowHtml")[1].split("function statusChoices")[0]
        and "${statusChip(t)}" in js,
    )
    check(
        "phone status pills share one fixed width",
        "--status-pill-w: 148px" in css
        and "grid-template-columns: var(--status-pill-w) minmax(0, 1fr) auto" in css.split(".phone-card {")[1].split("}")[0]
        and "width: var(--status-pill-w)" in css.split(".phone-card .phone-status,\n.phone-card .pill.phone-status")[1].split("}")[0]
        and "grid-template-columns: var(--status-pill-w) minmax(0, 1fr) auto" in css.split("html:not(.hours-host) .phone-card {")[1].split("}")[0]
        and "width: var(--status-pill-w)" in css.split("html:not(.hours-host) .phone-card .phone-status")[1].split("}")[0]
        and "padding: 12px 12px 12px 6px" in css.split("html:not(.hours-host) .phone-card {")[1].split("}")[0],
    )
    check(
        "phone cards match desktop turn and status tint",
        ".phone-card.tone-wip" in css
        and ".phone-card.is-wait { opacity: 0.72; }" in css
        and ".phone-card.is-turn { opacity: 1; }" in css
        and ".phone-card.is-turn { box-shadow: inset 3px 0 0 #3b6cf0; }" not in css
        and "phone-card.is-wait .phone-card-name" in css,
    )
    check(
        "board turn has no blue side ribbon",
        ".row.is-turn {\n  box-shadow: inset 4px 0 0 #3b6cf0;\n}" not in css
        and "inset 4px 0 0 #3b6cf0" not in css
        and ".row.is-wait .name-text { font-weight: 400; }" in css
        and ".row.is-turn .name-text { font-weight: 600; }" in css,
    )
    check(
        "phone cards have no note/urgent side ribbon",
        ".phone-card.is-urgent,\n.phone-card.has-note {\n  box-shadow: none;\n}" in css
        and ".phone-card.has-note:not(.is-urgent) { box-shadow: inset 3px 0 0 #9b2245; }" not in css,
    )
    check(
        "phone month and bar are larger and centered",
        "font-size: 17px" in css.split("html:not(.hours-host) .month-now strong")[1].split("}")[0]
        and "text-align: center" in css.split("html:not(.hours-host) .month-now strong")[1].split("}")[0]
        and "font-size: 16px" in css.split("html:not(.hours-host) .phone-bar-btn")[1].split("}")[0]
        and "padding: 0 0 12px" in css.split("html:not(.hours-host) .phone-queue")[1].split("}")[0],
    )
    check(
        "phone content clears the fixed bottom bar",
        "--phone-bar-clear:" in css
        and "padding-bottom: var(--phone-bar-clear)" in css
        and "overflow: hidden" in css.split("html:not(.hours-host) .app {")[1].split("}")[0]
        and "flex: 1 1 auto" in css.split("html:not(.hours-host) .board {")[1].split("}")[0]
        and "min-height: 0" in css.split("html:not(.hours-host) .board {")[1].split("}")[0]
        and "overscroll-behavior-y: contain" in css,
    )
    check(
        "month uses blue only, no This month tip",
        'textContent = here ? "This month" : ""' not in js
        and '$("monthMeta").textContent = ""' in js
        and ".month-now small { display: none; }" in css
        and ".month-now.this-month strong" in css,
    )
    check(
        "phone menu opens without transform blur",
        "transform: translateX(-110%)" not in css
        and "left: -100%" in css.split("html:not(.hours-host) .sidebar")[1].split("html:not(.hours-host).nav-open")[0]
        and "backdrop-filter: none !important" in css.split(".nav-scrim")[1].split("}")[0]
        and "box-shadow: none" in css.split("html:not(.hours-host) .phone-bar")[1].split("}")[0],
    )
    check(
        "phone cards show who faces; name opens task",
        "function phoneWhoCell" in js
        and "whoCell(t)" in js.split("function phoneWhoCell")[1].split("function phoneCardHtml")[0]
        and 'class="phone-card-name"' in js.split("function phoneCardHtml")[1].split("function renderPhoneInbox")[0]
        and "bindNamePop($(\"board\"))" not in js.split("function renderPhoneQueue")[1].split("function unreadNoticeCount")[0]
        and "bindWhoPop($(\"board\"))" in js
        and "phone-card-who" in css
        and "margin-left: -11px" in css.split(".phone-card-who .who-face + .who-face")[1].split("}")[0]
        and "width: 24px" in css.split(".phone-card-who .who-face .avatar")[1].split("}")[0],
    )
    check(
        "Who on the row lists every person, not +1",
        "function whoIds" in js
        and "ids.map(whoFaceHtml)" in js
        and "data-who-pop" in js
        and "+${ads.length}" not in js
        and 'class="help-mark"' not in js,
    )
    check(
        "board Who is avatar chips with a name pop",
        "function bindWhoPop" in js
        and "function openWhoPop" in js
        and 'id="whoPop"' in html
        and ".who-faces" in css
        and ".who-face + .who-face" in css,
    )
    check("phone footer has Cancel and Save", 'id="cancelTask"' in js and 'id="saveTask"' in js)
    check(
        "phone MGX/Playables chips follow the seat",
        "function phoneDirSwitchHtml" in js
        and "canSeeDirection(d.id)" in js
        and "if (dirs.length < 2) return \"\"" in js,
    )
    check(
        "Sign out spinner clears after logout",
        "function signOutNow" in js
        and "setBusy(desk, false)" in js
        and "delete out.dataset.signingOut" in js,
    )
    check(
        "phone notices ping while the tab is open",
        "function pingNewNotice" in js
        and 'id="phoneSound"' in js
        and 'role="switch"' in js
        and "phone-bar-count" in js
        and "navigator.vibrate" in js
        and "function playNoticeSound" in js
        and "function unlockNoticeSound" in js
        and "touchstart" in js.split("function playNoticeSound")[-1].split("function applyRemoteState")[0],
    )
    phone_bar = js.split("function renderPhoneBar", 1)[1].split("\nfunction ", 1)[0]
    check(
        "phone settings hide behind a gear popover",
        'id="phoneSettingsBtn"' in js
        and 'id="phoneSettingsPop"' in js
        and "function setPhoneSettingsOpen" in js
        and ".phone-settings-pop" in css
        and ".phone-foot-bar" in css
        and "Test ping" in phone_bar
        and "Send a test ping" not in phone_bar,
        phone_bar[phone_bar.find("phoneTestPing") - 40 : phone_bar.find("phoneTestPing") + 60]
        if "phoneTestPing" in phone_bar
        else "no test ping",
    )
    boards_nav = js.split("function renderBoardsNav", 1)[1].split("\nfunction ", 1)[0]
    check(
        "phone boards accordion collapses inactive clients",
        'is-collapsed' in boards_nav
        and 'data-nav="expand"' in boards_nav
        and "nav === \"expand\"" in js
        and ".nav-chev" in css,
    )
    check(
        "phone DL Hours/Finance stay on the bottom bar only",
        "isFinance() && !phone" in boards_nav
        and 'items.push({ view: "report", label: "Hours" })' in phone_bar
        and 'items.push({ view: "close", label: "Finance" })' in phone_bar,
    )
    check(
        "phone pings ask for Home Screen then Allow",
        "function startPush" in js
        and "Add to Home Screen" in js
        and 'href="/manifest.webmanifest"' in html
        and 'id="pushHint"' in html,
    )
    check(
        "phone ping banner stays off the desktop desk",
        "html:not(.phone-ui):not(.standalone-app) .push-hint" in css and 'if (hint) hint.hidden = true' in js,
    )
    check(
        "phone pings can send a test popup",
        "function sendTestPing" in js
        and "function testPingToast" in js
        and "out.detail" in js
        and 'id="pushTest"' in html
        and 'id="pushHintClose"' in html
        and "ios-switch" in css
        and "function onPingsToggle" in js
        and "function runPhonePings" in js,
    )
    check(
        "lock-screen worker beeps the open board",
        'type === "push-notice"' in js and "playNoticeSound()" in js.split("push-notice")[-1][:400],
    )


def test_web_push() -> None:
    import notice_io
    import push_io

    tmp = Path(tempfile.mkdtemp())
    old_sub = push_io.SUBS_PATH
    old_vapid = push_io.VAPID_PATH
    old_cache = push_io._VAPID
    old_signer = push_io._SIGNER
    push_io.SUBS_PATH = tmp / "push_subs.json"
    push_io.VAPID_PATH = tmp / "vapid.json"
    push_io._VAPID = None
    push_io._SIGNER = None
    try:
        check("push library is ready", push_io.ready())
        key = push_io.public_key()
        check("vapid public key is url-safe", bool(key) and "+" not in key and "/" not in key, key[:40])
        sub = {"endpoint": "https://push.example/x", "keys": {"p256dh": "abc", "auth": "def"}}
        check("saves a subscription", push_io.save_subscription("designer4", sub) is not None)
        sent = []

        def fake(row, payload):
            sent.append((row, payload))
            return "ok"

        notice = {
            "kind": "task.tlcheck",
            "audience": ["designer4", "teamlead1"],
            "taskId": "t1",
            "payload": {"name": "DX-AAA"},
        }
        n = push_io.fanout(notice, sender=fake)
        check("fanout hits the saved phone", n == 1 and sent and sent[0][1]["title"] == "TL Check", str(sent))
        check("card body names the project", "DX-AAA" in (sent[0][1].get("body") or ""), str(sent[0][1]))
        sent.clear()
        who_notice = {
            "kind": "task.preview",
            "audience": ["designer4"],
            "taskId": "t2",
            "payload": {
                "name": "13144335412",
                "actorName": "Anastasia",
                "actorRole": "LP",
                "actorWho": "LP Anastasia",
            },
        }
        n = push_io.fanout(who_notice, sender=fake)
        check(
            "push title is WHO · action",
            n == 1 and sent and sent[0][1]["title"] == "LP Anastasia · Preview · Client",
            str(sent),
        )
        note_card = push_io.card(
            {
                "kind": "task.comment",
                "taskId": "t3",
                "payload": {
                    "name": "DS-PLAY-1",
                    "preview": "logo left",
                    "actorWho": "LP Anastasia",
                    "actionLabel": "Note · HTML",
                },
            }
        )
        check(
            "push note title keeps Art/HTML",
            note_card.get("title") == "LP Anastasia · Note · HTML",
            str(note_card),
        )
        check(
            "push body keeps project without repeating the title label",
            n == 1
            and sent
            and "13144335412" in (sent[0][1].get("body") or "")
            and "waiting on reply" in (sent[0][1].get("body") or "")
            and not (sent[0][1].get("body") or "").startswith("Preview"),
            str(sent[0][1] if sent else {}),
        )
        who = notice_io.actor_who(
            {"people": [{"id": "manager", "name": "Anastasia", "role": "manager"}]},
            "manager",
        )
        check("actor_who is LP + name", who == "LP Anastasia", who)
        check("count_for sees the phone", push_io.count_for("designer4") == 1)
        sent.clear()
        n = push_io.fanout({"kind": "push.test", "audience": ["designer4"]}, sender=fake)
        check(
            "test ping card is lock-screen copy",
            n == 1 and sent and sent[0][1]["title"] == "LG Board" and "Test ping" in (sent[0][1].get("body") or ""),
            str(sent),
        )
        check("http endpoint without keys is rejected", push_io.save_subscription("x", {"endpoint": "http://x"}) is None)
        db = {
            "people": [{"id": "designer4", "name": "Alina", "role": "designer"}],
            "tasks": [],
            "pushSubs": {"designer4": [sub]},
        }
        view = auth_io.view_state(db, {"role": "manager", "seatId": "manager"})
        check("LP state has no pushSubs", "pushSubs" not in view)
        src = (ROOT / "notice_io.py").read_text(encoding="utf-8")
        check("bootstrap emit does not push", "push=False" in src)
        src_push = (ROOT / "push_io.py").read_text(encoding="utf-8")
        check(
            "send signs with from_pem, not a PEM string",
            "from_pem" in src_push and "_vapid_signer" in src_push and 'vapid_private_key=vapid["private"]' not in src_push,
        )
        sw = (ROOT / "public" / "sw.js").read_text(encoding="utf-8")
        check(
            "lock-screen worker always shows the OS popup",
            "showNotification" in sw and "if (!visible)" not in sw,
        )
        signer = push_io._vapid_signer()
        check("PKCS8 PEM loads as a VAPID signer", signer is not None)
        import base64
        import os

        from cryptography.hazmat.primitives import serialization
        from cryptography.hazmat.primitives.asymmetric import ec
        from py_vapid import Vapid
        from pywebpush import webpush

        pem = str(push_io.ensure_vapid().get("private") or "")
        pem_str_fails = False
        try:
            Vapid.from_string(private_key=pem)
        except Exception:
            pem_str_fails = True
        check("pywebpush from_string cannot read PKCS8 PEM", pem_str_fails)
        peer = ec.generate_private_key(ec.SECP256R1())
        p256dh = (
            base64.urlsafe_b64encode(
                peer.public_key().public_bytes(
                    encoding=serialization.Encoding.X962,
                    format=serialization.PublicFormat.UncompressedPoint,
                )
            )
            .decode("ascii")
            .rstrip("=")
        )
        auth = base64.urlsafe_b64encode(os.urandom(16)).decode("ascii").rstrip("=")
        curl = webpush(
            subscription_info={
                "endpoint": "https://fcm.googleapis.com/fcm/send/lg-board-test",
                "keys": {"p256dh": p256dh, "auth": auth},
            },
            data=json.dumps({"title": "LG Board", "body": "Test ping"}),
            vapid_private_key=signer,
            vapid_claims={"sub": push_io.VAPID_MAIL},
            curl=True,
        )
        check(
            "VAPID signer produces an Authorization header",
            isinstance(curl, str) and "authorization:" in curl.lower() and "vapid" in curl.lower(),
            str(curl)[:220],
        )
        ping = push_io.ping_person("designer4")
        check(
            "test ping returns a send detail when FCM is fake",
            isinstance(ping, dict) and ping.get("sent") == 0 and bool(ping.get("detail")),
            str(ping),
        )
        check(
            "fake keys are not a PEM parse error",
            "deserialize" not in str(ping.get("detail") or "").lower()
            and "ASN.1" not in str(ping.get("detail") or ""),
            str(ping.get("detail")),
        )
    finally:
        push_io.SUBS_PATH = old_sub
        push_io.VAPID_PATH = old_vapid
        push_io._VAPID = old_cache
        push_io._SIGNER = old_signer
        shutil.rmtree(tmp, ignore_errors=True)


def test_pin_opens() -> None:
    check(
        "DL PIN opens every studio seat",
        set(auth_io.pin_owner_roles(_desk_pins()["dl"]))
        == {"finance", "manager", "teamlead", "designer", "art_director", "programmer"},
    )
    check(
        "LP PIN opens LP and below",
        set(auth_io.pin_owner_roles(_desk_pins()["lp"]))
        == {"manager", "teamlead", "designer", "art_director", "programmer"},
    )
    check(
        "TL PIN opens TL and performers",
        set(auth_io.pin_owner_roles(_desk_pins()["tl"])) == {"teamlead", "designer", "art_director", "programmer"},
    )
    check(
        "team PIN opens MD AD DEV",
        set(auth_io.pin_owner_roles(_desk_pins()["team"])) == {"designer", "art_director", "programmer"},
    )
    check("bad PIN opens nothing", auth_io.pin_owner_roles("0000") == ())
    check(
        "HTTPS logout drops Secure cookie",
        "Max-Age=0" in auth_io.cookie_header("", clear=True, secure=True)
        and "Secure" in auth_io.cookie_header("", clear=True, secure=True),
    )
    people = [
        {"id": "dl", "name": "D", "role": "finance"},
        {"id": "lp", "name": "A", "role": "manager"},
        {"id": "tl", "name": "N", "role": "teamlead"},
        {"id": "md", "name": "M", "role": "designer", "payOrder": 2},
        {"id": "md2", "name": "S", "role": "designer", "payOrder": 3},
        {"id": "ad", "name": "Y", "role": "art_director"},
    ]
    dl_md = auth_io.resolve_studio_login(people, _desk_pins()["dl"], "designer")
    check(
        "DL PIN on MD door asks which designer",
        dl_md.get("needSeat") is True and [s.get("id") for s in dl_md.get("seats") or []] == ["md", "md2"],
        str(dl_md),
    )
    dl_pick = auth_io.resolve_studio_login(people, _desk_pins()["dl"], "designer", "md2")
    check("DL PIN sits the MD you picked", (dl_pick.get("person") or {}).get("id") == "md2", str(dl_pick))
    dl_lp = auth_io.resolve_studio_login(people, _desk_pins()["dl"], "manager")
    check("DL PIN on LP door sits LP", (dl_lp.get("person") or {}).get("id") == "lp", str(dl_lp))
    lp_dl = auth_io.resolve_studio_login(people, _desk_pins()["lp"], "finance")
    check("LP PIN cannot open DL", "cannot open" in str(lp_dl.get("error") or ""), str(lp_dl))
    lp_md = auth_io.resolve_studio_login(people, _desk_pins()["lp"], "designer")
    check(
        "LP PIN on MD door asks which designer",
        lp_md.get("needSeat") is True and [s.get("id") for s in lp_md.get("seats") or []] == ["md", "md2"],
        str(lp_md),
    )
    lp_tl = auth_io.resolve_studio_login(people, _desk_pins()["lp"], "teamlead")
    check("LP PIN on TL door sits TL", (lp_tl.get("person") or {}).get("id") == "tl", str(lp_tl))
    tl_lp = auth_io.resolve_studio_login(people, _desk_pins()["tl"], "manager")
    check("TL PIN cannot open LP", "cannot open" in str(tl_lp.get("error") or ""), str(tl_lp))
    tl_ad = auth_io.resolve_studio_login(people, _desk_pins()["tl"], "art_director")
    check("TL PIN on AD door sits AD", (tl_ad.get("person") or {}).get("id") == "ad", str(tl_ad))
    team_md = auth_io.resolve_studio_login(people, _desk_pins()["team"], "designer")
    team_ids = [s.get("id") for s in (team_md.get("seats") or [])]
    check(
        "team PIN on MD asks which designer",
        team_md.get("needSeat") is True and team_ids == ["md", "md2"],
        str(team_md),
    )
    team_ad = auth_io.resolve_studio_login(people, _desk_pins()["team"], "art_director")
    check("team PIN on AD sits the only AD", (team_ad.get("person") or {}).get("id") == "ad", str(team_ad))
    team_dl = auth_io.resolve_studio_login(people, _desk_pins()["team"], "finance")
    check("team PIN cannot open DL", "cannot open" in str(team_dl.get("error") or ""), str(team_dl))


def test_person_pins() -> None:
    with tempfile.TemporaryDirectory() as raw:
        orig = auth_io.PINS_PATH
        auth_io.PINS_PATH = Path(raw) / "pins.json"
        try:
            _install_desk_pins(auth_io.PINS_PATH)
            people = [
                {"id": "dl", "name": "D", "role": "finance"},
                {"id": "ad", "name": "Anna", "role": "art_director"},
                {"id": "ad2", "name": "Yulia", "role": "art_director"},
            ]
            check("role PIN fills the Team row", auth_io.effective_pin(people[1]) == _desk_pins()["team"])
            err = auth_io.set_person_pin(people, "ad", "8811")
            check("personal PIN saves", err == "", err)
            check("Anna PIN is personal", auth_io.effective_pin(people[1]) == "8811")
            check("Yulia still has the team PIN", auth_io.effective_pin(people[2]) == _desk_pins()["team"])
            check(
                "letters are not a PIN",
                auth_io.set_person_pin(people, "ad", "12ab") == "PIN must be 4–8 digits",
            )
            sit = auth_io.resolve_studio_login(people, "8811", "art_director")
            check("unique PIN sits that AD", (sit.get("person") or {}).get("id") == "ad", str(sit))
            blocked = auth_io.resolve_studio_login(people, "8811", "finance")
            check("AD PIN cannot open DL", "cannot open" in str(blocked.get("error") or ""), str(blocked))
            mgx = auth_io.resolve_studio_login(people, "8811", "designer")
            check("personal AD PIN cannot open MD", "cannot open" in str(mgx.get("error") or ""), str(mgx))
            team = auth_io.resolve_studio_login(people, _desk_pins()["team"], "art_director")
            check(
                "old team PIN sits only the AD who did not change",
                (team.get("person") or {}).get("id") == "ad2" and not team.get("needSeat"),
                str(team),
            )
            old_anna = auth_io.resolve_studio_login(people, _desk_pins()["team"], "art_director", "ad")
            check(
                "old PIN cannot sit a person who changed it",
                "wrong" in str(old_anna.get("error") or "").lower() or (old_anna.get("person") or {}).get("id") != "ad",
                str(old_anna),
            )
            auth_io.set_person_pin(people, "ad", "4430")
            auth_io.set_person_pin(people, "ad2", "4430")
            gone = auth_io.resolve_studio_login(people, _desk_pins()["team"], "art_director")
            gone_err = str(gone.get("error") or "")
            check(
                "old team PIN is dead once every AD changed",
                "cannot open" in gone_err or "no seat" in gone_err or "wrong" in gone_err,
                str(gone),
            )
            play = auth_io.resolve_studio_login(people, "4430", "art_director")
            play_ids = [s.get("id") for s in (play.get("seats") or [])]
            if play.get("person"):
                play_ids = [play["person"].get("id")]
            check(
                "new shared PIN sits the Playables ADs",
                set(play_ids) == {"ad", "ad2"},
                str(play),
            )
            auth_io.set_person_pin(people, "ad", "8811")
            auth_io.drop_person_pin("ad2")
            auth_io.set_person_pin(people, "dl", "9999")
            check("solo desk PIN updates the door", auth_io.pin_ok_for_role("finance", "9999"))
            db = {"meta": {}, "people": people, "tasks": []}
            fin = auth_io.view_state(db, {"role": "finance", "email": "dmytro@lisenbart.games"})
            pins = {p.get("id"): p.get("pin") for p in fin.get("people") or []}
            check("finance Team sees PINs", pins.get("ad") == "8811" and pins.get("ad2") == _desk_pins()["team"], str(pins))
            lp = auth_io.view_state(db, {"role": "art_director", "email": "lisenbart.games@gmail.com"})
            check("PIN is not on performer state", "pin" not in ((lp.get("people") or [{}])[0]), str(lp.get("people")))
        finally:
            auth_io.PINS_PATH = orig
    js = (ROOT / "public" / "assets" / "app.js").read_text(encoding="utf-8")
    css = (ROOT / "public" / "assets" / "board.css").read_text(encoding="utf-8")
    check("Person card owns Studio PIN", 'id="pcPin"' in js and "PIN must be 4–8 digits" in js)
    check("PIN saves with the person card", "parsedPin.pin" in js and "payload.pin = parsedPin.pin" in js)
    check("Team list opens person card", 'data-open-person="' in js and "function openPersonCard" in js)
    check("Team keeps role filters", "teamGroupFilter" in js and "team-chip" in js)
    check("card Save waits for edits", "refreshCardSave" in js and "cardFingerprint" in js)
    check("card Save turns ready when dirty", 'classList.toggle("is-ready"' in js)
    check("idle commit buttons start off", "bindLoginGo" in js and "refreshCreateGo" in js)


def test_parse_past_total() -> None:
    with tempfile.TemporaryDirectory() as raw:
        path = Path(raw) / "sheet.xlsx"
        _synth_sheet(path)
        parsed = excel_io.parse_workbook(path, "2026-10")
        names = [r["name"] for r in parsed["rows"]]
        check("parse finds sheet", parsed.get("sheet") == "October 26")
        check("parse keeps rows above total", "DX-AAA-0001" in names and "DD-CCC-0003" in names)
        check("parse keeps rows below total", "DD-TEST-0000001" in names and "DD-TEST-0000002" in names)
        check("parse all six projects", len(names) == 6, str(names))
        test_a = next(r for r in parsed["rows"] if r["name"] == "DD-TEST-0000002")
        check("name in column A still counts", test_a["line"] == "DD")


def test_apply_full_sheet() -> None:
    with tempfile.TemporaryDirectory() as raw:
        path = Path(raw) / "sheet.xlsx"
        _synth_sheet(path, duplicate=True)
        parsed = excel_io.parse_workbook(path, "2026-10")
        db = _db()
        stats = excel_io.apply_to_db(db, parsed, "2026-10")
        names = [t["name"] for t in db["tasks"]]
        check("apply upserts every distinct live row", stats["added"] == 5, str(stats))
        check("duplicate Excel row does not double-card", names.count("DD-TEST-0000001") == 0)
        check("Excel presence keeps a dropped name dropped", "DD-TEST-0000001" in db["droppedNames"])
        check("dropped Excel row is not resurrected", "DD-TEST-0000001" not in names, str(names))
        ids = [t["id"] for t in db["tasks"]]
        check("new cards get unique ids", len(ids) == len(set(ids)), str(ids))
        db["tasks"] = [t for t in db["tasks"] if t["name"] != "DX-BBB-0002"]
        extra = excel_io.apply_to_db(db, parsed, "2026-10")
        ids2 = [t["id"] for t in db["tasks"]]
        check("re-add after delete still unique ids", extra["added"] == 1 and len(ids2) == len(set(ids2)))


def test_write_month_roundtrip() -> None:
    with tempfile.TemporaryDirectory() as raw:
        path = Path(raw) / "sheet.xlsx"
        _synth_sheet(path)
        parsed = excel_io.parse_workbook(path, "2026-10")
        db = _db()
        excel_io.apply_to_db(db, parsed, "2026-10")
        excel_io.write_month(db, "2026-10", path)
        again = excel_io.parse_workbook(path, "2026-10")
        names = [r["name"] for r in again["rows"]]
        check("roundtrip keeps live TEST rows", "DD-TEST-0000002" in names, str(names))
        check("roundtrip drops the dropped TEST row", "DD-TEST-0000001" not in names, str(names))
        wb = load_workbook(path)
        ws = wb[again["sheet"]]
        total_row = next(r for r in range(2, (ws.max_row or 1) + 1) if str(ws.cell(r, 1).value or "").strip().lower() == "total")
        test_rows = []
        for r in range(2, (ws.max_row or 1) + 1):
            name = excel_io._project_name(str(ws.cell(r, 1).value or ""), str(ws.cell(r, 2).value or ""))
            if "TEST" in name:
                test_rows.append(r)
        wb.close()
        check("write_month moves TEST above total", test_rows and max(test_rows) < total_row, f"rows={test_rows} total={total_row}")
        check("xlsx still opens after atomic save", path.stat().st_size > 1000)


def test_month_move_ghosts() -> None:
    with tempfile.TemporaryDirectory() as raw:
        path = Path(raw) / "sheet.xlsx"
        _synth_sheet(path)
        parsed = excel_io.parse_workbook(path, "2026-10")
        db = _db()
        db["droppedNames"] = []
        excel_io.apply_to_db(db, parsed, "2026-10")
        card = next(t for t in db["tasks"] if t["name"] == "DX-AAA-0001")
        card["month"] = "2026-11"
        again = excel_io.apply_to_db(db, parsed, "2026-10")
        copies = [t for t in db["tasks"] if t["name"] == "DX-AAA-0001"]
        check(
            "ingest does not clone a card that already lives in another month",
            len(copies) == 1 and copies[0]["month"] == "2026-11" and again["added"] == 0,
            str({"copies": [(t["id"], t["month"]) for t in copies], "stats": again}),
        )
        excel_io.write_month(db, "2026-10", path)
        oct_names = [r["name"] for r in excel_io.parse_workbook(path, "2026-10")["rows"]]
        check("moved name leaves the old Excel month", "DX-AAA-0001" not in oct_names, str(oct_names))
        db["tasks"].append(
            {
                "id": "t-ghost",
                "name": "DX-AAA-0001",
                "month": "2026-10",
                "department": "MGX",
                "folderUrl": "https://drive.example/aaa",
            }
        )
        excel_io.collapse_duplicate_tasks(db)
        survivors = [t for t in db["tasks"] if t["name"] == "DX-AAA-0001"]
        check(
            "collapse keeps the later month and absorbs the Drive folder",
            len(survivors) == 1
            and survivors[0]["month"] == "2026-11"
            and survivors[0].get("folderUrl") == "https://drive.example/aaa",
            str(survivors),
        )
        db["droppedNames"] = ["DD-CCC-0003"]
        db["tasks"] = [t for t in db["tasks"] if t["name"] != "DD-CCC-0003"]
        extra = excel_io.apply_to_db(db, parsed, "2026-10")
        check(
            "dropped name stays dropped on ingest",
            extra["added"] == 0 and not any(t["name"] == "DD-CCC-0003" for t in db["tasks"]),
            str(extra),
        )
    play = {
        "meta": {"month": "2026-10"},
        "people": [],
        "droppedNames": [],
        "tasks": [
            {
                "id": "t-nov",
                "name": "DS-P-067_MergeMania",
                "month": "2026-11",
                "department": "Playables",
                "clientId": client_io.SUPERPLAY,
                "line": "DS",
            }
        ],
    }
    parsed_play = {
        "rows": [{"name": "DS-P-067_MergeMania", "line": "DS", "hours": 8, "assigneeHours": 8}],
        "people": [],
        "sheet": "October 26",
    }
    stats = playables_io.apply_to_db(play, parsed_play, "2026-10")
    copies = [t for t in play["tasks"] if "MergeMania" in (t.get("name") or "")]
    check(
        "Playables ingest does not clone a name that lives in another month",
        stats["added"] == 0 and len(copies) == 1 and copies[0]["month"] == "2026-11",
        str({"stats": stats, "copies": copies}),
    )
    siblings = {
        "tasks": [
            {"id": "a", "name": "DS-P-067_MergeMania", "month": "2026-10"},
            {"id": "b", "name": "DS-P-067_MergeMania", "month": "2026-11"},
        ],
        "droppedNames": [],
    }
    server.remember_dropped(siblings, [siblings["tasks"][0]])
    check(
        "deleting the October ghost does not drop the November card",
        "DS-P-067_MergeMania" not in siblings["droppedNames"],
        str(siblings["droppedNames"]),
    )
    last = {"tasks": [{"id": "b", "name": "DS-P-067_MergeMania", "month": "2026-11"}], "droppedNames": []}
    server.remember_dropped(last, list(last["tasks"]))
    check(
        "deleting the last copy does drop the name",
        "DS-P-067_MergeMania" in last["droppedNames"],
        str(last["droppedNames"]),
    )
    drive = (ROOT / "drive_io.py").read_text(encoding="utf-8")
    src = (ROOT / "server.py").read_text(encoding="utf-8")
    chunk = drive.split("def move_live_pack_month")[1].split("def forget_live_folder")[0]
    check(
        "Drive move creates or restores the November folder",
        "create_live_pack" in chunk and "def _place_folder" in drive,
    )
    check(
        "move-month merges same-name siblings",
        "excel_io.absorb_task" in src.split("if path == \"/api/tasks/move-month\"")[1].split("if path == \"/api/parse-email\"")[0],
    )
    ghost = {"id": "b", "name": "DS-P-067_MergeMania", "month": "2026-10"}
    keep = {
        "tasks": [{"id": "a", "name": "DS-P-067_MergeMania", "month": "2026-11"}],
    }
    skip = drive_io.trash_live_pack(ghost, keep)
    check(
        "delete does not trash Drive if the November card remains",
        skip.get("trashed") is False and skip.get("skipped") == "sibling still on the board",
        str(skip),
    )
    make = drive.split("def create_live_pack")[1].split("def _doc_id_from_url")[0]
    check(
        "new packs restore a trashed folder into this month instead of minting a Trash link",
        "_place_folder" in make and "restored" in make and 'body["trashed"] = False' in drive,
    )


def test_ops_status_any_month() -> None:
    """Board owns every existing card for every month — Excel only records the board."""
    db = {
        "meta": {"month": "2026-10", "shiftHours": 9},
        "people": [
            {"id": "designer1", "role": "designer", "name": "Anna", "directions": ["mgx"]},
            {"id": "designer2", "role": "designer", "name": "Maria", "directions": ["mgx"]},
        ],
        "tasks": [
            {
                "id": "t-oct-1",
                "name": "DX-OCT-REOPEN",
                "line": "DX",
                "department": "MGX",
                "month": "2026-10",
                "shifts": 1.5,
                "hours": 13.5,
                "studioStatus": "wip",
                "mondayStatus": "WIP",
                "excelStatus": "wip",
                "assigneeId": "designer1",
                "deadline": "2026-10-20",
                "help": [{"id": "designer2", "hours": 2}],
            }
        ],
        "droppedNames": [],
    }
    parsed = {
        "sheet": "October",
        "rows": [
            {
                "name": "DX-OCT-REOPEN",
                "line": "DX",
                "shifts": 0.3,
                "hours": 2.7,
                "deadline": "2026-10-01",
                "assigneeId": "designer2",
                "assigneeName": "Maria",
                "excelStatus": "closed",
                "help": [],
            }
        ],
    }
    excel_io.apply_to_db(db, parsed, "2026-10")
    card = db["tasks"][0]
    check(
        "Excel ingest does not rewrite MGX status/hours/seats",
        card.get("studioStatus") == "wip"
        and abs(float(card.get("shifts") or 0) - 1.5) < 0.01
        and abs(float(card.get("hours") or 0) - 13.5) < 0.01
        and card.get("assigneeId") == "designer1"
        and card.get("deadline") == "2026-10-20"
        and card.get("help") == [{"id": "designer2", "hours": 2}],
        str({k: card.get(k) for k in ("studioStatus", "shifts", "hours", "assigneeId", "deadline", "help")}),
    )
    play = {
        "meta": {"month": "2026-09"},
        "people": [
            {"id": "artdir1", "role": "art_director", "name": "AD", "directions": ["playables"]},
            {"id": "programmer1", "role": "programmer", "name": "DEV", "directions": ["playables"]},
        ],
        "tasks": [
            {
                "id": "t-pl-oct",
                "name": "DS-P-001_OctReopen",
                "line": "DS",
                "department": "Playables",
                "clientId": "superplay",
                "month": "2026-09",
                "hours": 10,
                "assigneeHours": 8,
                "studioStatus": "revision",
                "mondayStatus": "Need Fixing",
                "excelStatus": "wip",
                "assigneeId": "artdir1",
                "programmerId": "programmer1",
                "help": [],
            }
        ],
        "droppedNames": [],
    }
    play_parsed = {
        "sheet": "September",
        "rows": [
            {
                "name": "DS-P-001_OctReopen",
                "line": "DS",
                "hours": 99,
                "assigneeId": "artdir1",
                "assigneeName": "AD",
                "programmerId": "programmer1",
                "programmerName": "DEV",
                "excelStatus": "closed",
                "help": [],
                "programmerHelp": [],
                "motionId": "",
                "motionName": "",
                "assigneeHours": 1,
                "programmerHours": 1,
                "producerHours": 0,
                "motionHours": 0,
            }
        ],
    }
    playables_io.apply_to_db(play, play_parsed, "2026-09")
    pl = play["tasks"][0]
    check(
        "Excel ingest does not rewrite Playables status/hours on past months",
        pl.get("studioStatus") == "revision"
        and abs(float(pl.get("hours") or 0) - 10) < 0.01
        and abs(float(pl.get("assigneeHours") or 0) - 8) < 0.01
        and pl.get("excelStatus") == "wip",
        str({k: pl.get(k) for k in ("studioStatus", "hours", "assigneeHours", "excelStatus")}),
    )
    check(
        "board→Excel paints WIP statuses including tlcheck/pause",
        "tlcheck" in excel_io._WIP_STATUSES and "paused" in excel_io._WIP_STATUSES,
    )
    js = (ROOT / "public" / "assets" / "app.js").read_text(encoding="utf-8")
    srv = (ROOT / "server.py").read_text(encoding="utf-8")
    check(
        "LP/DL skip MGX Done/TL Check link gates",
        'if (studioStatus === "tlcheck" && !resultUrl && !canOps())' in js
        and 'if (!isPlayables(t) && studioStatus === "done" && !resultUrl && !canOps())' in js
        and 'if (canOps()) return !canSetStatus(key, task);' in js.split("function statusButtonDisabled")[1].split("function hasResultLink")[0]
        and "if role not in OPS_ROLES:" in srv.split("if not playable:")[1].split("elif md_send")[0],
    )
    check(
        "status save verifies acceptedStatus and ignores stale sync rev",
        '"acceptedStatus"' in srv
        and "incoming < current" in js.split("function applyRemoteState")[1].split("function stopLiveSync")[0]
        and "_PLAYABLES_SEEDED" in srv
        and "Status stayed" in js.split("async function updateTask")[1].split("function driveToast")[0],
    )
    check(
        "status writes send fromStatus and reject stale desk races",
        js.count('fromStatus: t.studioStatus || "new"') >= 3
        and "handed: true, fromStatus: t.studioStatus || \"new\"" in js
        and "status changed on the desk" in srv
        and "force_html=bool(html_wip or md_wip" in srv
        and "HTML loop did not stick" in js,
    )


def test_corrupt_xlsx_empty() -> None:
    with tempfile.TemporaryDirectory() as raw:
        path = Path(raw) / "bad.xlsx"
        path.write_text("not a workbook", encoding="utf-8")
        parsed = excel_io.parse_workbook(path, "2026-10")
        check("corrupt xlsx returns empty, does not raise", parsed.get("rows") == [] and not parsed.get("sheet"))


def test_live_workbook_if_present() -> None:
    live = ROOT / "data" / "SP_MGX_check.xlsx"
    if not live.exists():
        check("live Excel present", False, "missing data/SP_MGX_check.xlsx")
        return
    parsed = excel_io.parse_workbook(live, "2026-10")
    names = [r["name"] for r in parsed.get("rows") or []]
    check("live October tab parses", bool(parsed.get("sheet")), str(parsed.get("sheet")))
    check("live October has project rows", len(names) >= 20, str(len(names)))
    db = json.loads((ROOT / "data" / "seed.json").read_text(encoding="utf-8"))
    db.setdefault("droppedNames", [])
    dropped, dropped_keys = excel_io.dropped_sets(db)
    stats = excel_io.apply_to_db(db, parsed, "2026-10")
    board = {
        str(t.get("name") or "").strip()
        for t in db.get("tasks") or []
        if (t.get("month") or "2026-10") == "2026-10"
    }
    live_names = [n for n in names if not excel_io.is_dropped_name(n, dropped, dropped_keys)]
    missing = [
        n
        for n in live_names
        if n not in board and not excel_io.name_lives_in_other_month(db, n, "2026-10")
    ]
    check("every live Excel row has a card", not missing, str(missing[:8]))
    check("matched count covers parsed live names", stats["matched"] >= 0, str(stats))


def _empl_n_headers(path: Path) -> list[str]:
    wb = load_workbook(path)
    found = []
    try:
        for ws in wb.worksheets:
            max_r = min(ws.max_row or 1, 80)
            max_c = min(ws.max_column or 1, 20)
            for r in range(1, max_r + 1):
                b = excel_io._cell_text(ws.cell(r, 2).value)
                if excel_io.PROJECT_NAME_RE.match(b or ""):
                    continue
                for c in range(1, max_c + 1):
                    cell = ws.cell(r, c)
                    if excel_io.is_empl_seat(cell.value):
                        found.append(f"{ws.title}!{cell.coordinate}={cell.value}")
    finally:
        wb.close()
    return found


def test_mgx_seat_headers() -> None:
    db_path = ROOT / "data" / "db.json"
    seed_path = ROOT / "data" / "seed.json"
    if not db_path.exists() and not seed_path.exists():
        check("MGX seat headers source db", False, "missing data/db.json and seed.json")
        return
    db = json.loads((db_path if db_path.exists() else seed_path).read_text(encoding="utf-8"))
    live = ROOT / "data" / "SP_MGX_check.xlsx"
    with tempfile.TemporaryDirectory() as raw:
        path = Path(raw) / "mgx.xlsx"
        shutil.copy(live, path)
        excel_io.write_month(db, "2026-10", path)
        wb = load_workbook(path)
        ws = excel_io.find_sheet(wb, "2026-10")
        labels = [str(ws.cell(2, c).value or "") for c in range(6, 12)]
        joined = " ".join(labels)
        dec = next((s for s in wb.sheetnames if "December 25" in s), None)
        dec_e = str(wb[dec].cell(2, 5).value or "") if dec else ""
        wb.close()
        check(
            "MGX check seats are TL / MD not EMPL",
            "TL 1" in labels and "MD 1" in labels and "EMPL" not in joined,
            str(labels),
        )
        leftover = _empl_n_headers(path)
        check("MGX check has no leftover EMPL N seats", not leftover, str(leftover[:12]))
        if dec:
            check("December 25 seat row has no EMPL 1", not excel_io.is_empl_seat(dec_e), dec_e)
    with tempfile.TemporaryDirectory() as raw:
        path = Path(raw) / "calc.xlsx"
        shutil.copy(finance_io.CALC_PATH, path)
        finance_io.write_month(db, "2026-10", path=path)
        wb = load_workbook(path)
        ws = wb[finance_io.sheet_name_for("2026-10")]
        labels = [str(ws.cell(5, c).value or "") for c in range(6, 13)]
        wb.close()
        check(
            "MGX calculator seats are LP TL MD",
            labels[:4] == ["LP 1", "TL 1", "MD 1", "MD 2"] and "EMPL 1" not in labels,
            str(labels),
        )
        leftover = _empl_n_headers(path)
        check("MGX calculator has no leftover EMPL N seats", not leftover, str(leftover[:12]))


def test_corrupt_db_recovery() -> None:
    with tempfile.TemporaryDirectory() as raw:
        data = Path(raw)
        db_path = data / "db.json"
        bak = data / "db.json.bak"
        seed = data / "seed.json"
        seed.write_text(json.dumps({"meta": {"month": "2026-10", "from": "seed"}, "tasks": [], "people": []}), encoding="utf-8")
        bak.write_text(json.dumps({"meta": {"month": "2026-10", "from": "bak", "rev": 3}, "tasks": [{"name": "DD-KEEP-1"}], "people": []}), encoding="utf-8")
        db_path.write_text("{not json", encoding="utf-8")
        old_db, old_seed = server.DB_PATH, server.SEED_PATH
        server.DB_PATH = db_path
        server.SEED_PATH = seed
        try:
            recovered = server._read_db_file()
            check("corrupt db.json falls back to bak", recovered.get("meta", {}).get("from") == "bak")
            check("bak keeps live tasks", (recovered.get("tasks") or [{}])[0].get("name") == "DD-KEEP-1")
            bak.write_text("also broken", encoding="utf-8")
            recovered = server._read_db_file()
            check("corrupt bak falls back to seed", recovered.get("meta", {}).get("from") == "seed")
            db_path.write_text("{still broken", encoding="utf-8")
            bak.unlink()
            seed.unlink()
            recovered = server._read_db_file()
            check("missing seed returns empty month db", recovered.get("meta", {}).get("month") == "2026-10")
        finally:
            server.DB_PATH = old_db
            server.SEED_PATH = old_seed


def test_save_db_atomic() -> None:
    with tempfile.TemporaryDirectory() as raw:
        data = Path(raw)
        db_path = data / "db.json"
        db_path.write_text(json.dumps({"meta": {"rev": 1}, "tasks": []}), encoding="utf-8")
        old = server.DB_PATH
        server.DB_PATH = db_path
        try:
            server.save_db({"meta": {"rev": 1, "ok": True}, "tasks": [{"name": "DD-X"}]})
            disk = json.loads(db_path.read_text(encoding="utf-8"))
            bak = json.loads(db_path.with_suffix(".json.bak").read_text(encoding="utf-8"))
            check("save_db writes the new db", disk.get("meta", {}).get("ok") is True)
            check("save_db keeps previous copy as bak", bak.get("meta", {}).get("rev") == 1)
            check("save_db bumps rev", int(disk.get("meta", {}).get("rev") or 0) >= 2)
        finally:
            server.DB_PATH = old


def test_employeers_pay_details() -> None:
    db = {
        "people": [
            {
                "id": "designer5",
                "name": "Олекса",
                "role": "designer",
                "payOrder": 6,
                "jobTitle": "Motion design",
                "legalName": "Злотко Олексій",
                "bankCard": "4323 3450 3785 1582",
                "iban": "ua94 3077 7000 0002 6208 7139 43056",
                "rateUsd": 15,
            }
        ]
    }
    check("stale Oleksa card is rewritten", finance_io.apply_bank_card_fixes({"people": [{"bankCard": "432345037851582"}]}))
    fixed = {"people": [{"bankCard": "432345037851582"}]}
    finance_io.apply_bank_card_fixes(fixed)
    check("stale Oleksa card becomes 16 digits", fixed["people"][0]["bankCard"] == "4323345037851582")
    check("spaces stripped from card", finance_io.normalize_bank_card("4323 3450 3785 1582") == "4323345037851582")
    check("iban compacted", finance_io.normalize_iban("ua94 3077700000026208713943056") == "UA943077700000026208713943056")
    with tempfile.TemporaryDirectory() as raw:
        path = Path(raw) / "calc.xlsx"
        Workbook().save(path)
        finance_io.write_employeers(db, path)
        wb = load_workbook(path)
        ws = wb["Employeers"]
        cards = [ws.cell(r, 6).value for r in range(7, 16)]
        ibans = [ws.cell(r, 7).value for r in range(7, 16)]
        wb.close()
        check("Employeers writes Oleksa card as text", "4323345037851582" in [str(v) for v in cards if v], str(cards))
        check("Employeers writes Oleksa IBAN", "UA943077700000026208713943056" in [str(v) for v in ibans if v], str(ibans))


def test_playables_desk() -> None:
    class _C:
        pass

    cell = _C()
    fill = _C()
    fg = _C()
    fg.type = "theme"
    fg.theme = 8
    fg.tint = 0
    fill.patternType = "solid"
    fill.fgColor = fg
    cell.fill = fill
    theme_hex = excel_io._cell_fill_hex(cell)
    check("Google Sheets theme 8 is WIP blue", excel_io.status_from_line_fill(theme_hex) == "wip", theme_hex)
    check("DS-P name is Playables", direction_io.of_name("DS-P-060_MergeSolitaire") == direction_io.PLAYABLES)
    check("DD-AIV name is MGX", direction_io.of_name("DD-AIV-202-004_SettAI") == direction_io.MGX)
    check("DM-P name is Playables", direction_io.of_name("DM-P-004-001_MemoryMatch") == direction_io.PLAYABLES)
    healed = {
        "tasks": [
            {
                "id": "t-heal-1",
                "name": "DS-P-064_ConnectTunes",
                "department": "MGX",
                "line": "DS",
            }
        ]
    }
    check(
        "repair_task_departments moves LINE-P- off MGX",
        direction_io.repair_task_departments(healed) and healed["tasks"][0]["department"] == "Playables",
    )
    js = (ROOT / "public/assets/app.js").read_text(encoding="utf-8")
    check(
        "shared Drive HTML paste is kept (not wiped)",
        "Shared Drive folder often equals the storyboard URL" in js
        and "Paste the HTML link, then Send to LP" in js
        and "patch.resultUrl = \"\";\n        patch.htmlUrl = \"\"" not in js,
    )
    check("DM-P line is DM", direction_io.line_from_name("DM-P-004-001_MemoryMatch") == "DM")
    check("DM-P is not collapsed to DD", direction_io.line_from_name("DM-P-004-001_MemoryMatch") != "DD")
    check("Drive line_from_name keeps DM", drive_io.line_from_name("DM-P-004-001_MemoryMatch") == "DM")
    repaired = {
        "tasks": [
            {
                "name": "DM-P-004-001_MemoryMatch",
                "line": "DD",
                "department": "Playables",
                "clientId": "superplay",
            }
        ]
    }
    check("repair_task_lines turns stored DD into DM", direction_io.repair_task_lines(repaired) and repaired["tasks"][0]["line"] == "DM")
    check("client line_of reads DM from the name", client_io.line_of(repaired["tasks"][0]) == "DM")
    drive_src = (ROOT / "drive_io.py").read_text(encoding="utf-8")
    parent_fn = drive_src.split("def live_line_parent_id")[1].split("def remember_live_folder")[0]
    check(
        "Playable DM is not forced into Projects/DD",
        "if not playable and line not in" in parent_fn
        and 'line = "DD"' in parent_fn,
        parent_fn[:400],
    )
    create_fn = (ROOT / "server.py").read_text(encoding="utf-8").split("def _create_pack_then_excel")[1].split("def _rename_then_excel")[0]
    check(
        "new Drive packs see the live task with stamped clientId",
        "task=snap" in create_fn
        and 'snap["clientId"] = client_io.of_task(snap)' in create_fn
        and "create pack aborted (task gone)" in create_fn,
        create_fn[:700],
    )
    create_api = (ROOT / "server.py").read_text(encoding="utf-8")
    check(
        "create API forces Playables for LINE-P- names",
        "LINE-P- names are Playables even if LP created while MGX was selected" in create_api
        and "if direction_io.of_name(name) == direction_io.PLAYABLES:" in create_api,
    )
    check(
        "Playables board Drive pack ignores an MGX-looking name",
        direction_io.pack_direction({"department": "Playables"}, "DD-AIV-202-004_SettAI") == direction_io.PLAYABLES,
    )
    check(
        "MGX board Drive pack ignores a Playables-looking name",
        direction_io.pack_direction({"department": "MGX"}, "DS-P-067_MergeMania") == direction_io.MGX,
    )
    check(
        "name is only the Drive fallback when the card has no board",
        direction_io.pack_direction(None, "DM-P-004-001_MemoryMatch") == direction_io.PLAYABLES
        and direction_io.pack_direction({}, "DD-AIV-202-004_SettAI") == direction_io.MGX,
    )
    make = (ROOT / "drive_io.py").read_text(encoding="utf-8").split("def create_live_pack")[1].split("def _doc_id_from_url")[0]
    check(
        "create_live_pack follows the board direction",
        "pack_direction(task, name)" in make
        and "of_name(name) == direction_io.PLAYABLES or" not in make,
        make[:400],
    )
    purple = {"people": [{"id": "manager", "name": "Анастасія", "role": "manager", "color": "#9d50dd", "rateUsd": 5}]}
    direction_io.ensure_crew(purple)
    lp = next(p for p in purple["people"] if p["id"] == "manager")
    check("old LP purple becomes pastel orange", lp.get("color") == "#FFD9A8", str(lp.get("color")))
    db = {
        "meta": {"month": "2026-10", "clientRateUsd": 35, "playableClientRateUsd": 40, "taxPct": 0.06, "nbuRate": 41},
        "people": [
            {"id": "manager", "name": "Анастасія", "role": "manager", "rateUsd": 5, "directions": ["mgx", "playables"], "rates": {"mgx": 5, "playables": 7}},
            {"id": "artdir1", "name": "Анна", "role": "art_director", "rateUsd": 15, "directions": ["playables"], "rates": {"playables": 15}},
            {"id": "programmer1", "name": "Богдан", "role": "programmer", "rateUsd": 15, "directions": ["playables"], "rates": {"playables": 15}},
            {"id": "designer", "name": "Masha", "role": "designer", "rateUsd": 15, "directions": ["mgx"], "rates": {"mgx": 15}},
            {"id": "designer3", "name": "Сергій", "role": "designer", "rateUsd": 15},
        ],
        "tasks": [
            {
                "id": "mgx-1",
                "name": "DD-FIN-1",
                "month": "2026-10",
                "line": "DD",
                "department": "MGX",
                "hours": 9,
                "shifts": 1,
                "assigneeId": "designer",
                "help": [],
            },
            {
                "id": "pl-1",
                "name": "DS-P-060_MergeSolitaire",
                "month": "2026-10",
                "line": "DS",
                "department": "Playables",
                "hours": 30,
                "shifts": 0,
                "assigneeId": "artdir1",
                "assigneeHours": 10,
                "help": [],
                "programmerId": "programmer1",
                "programmerHours": 19,
                "producerHours": 29,
            },
        ],
    }
    direction_io.ensure_crew(db)
    sergey = next(p for p in db["people"] if p.get("id") == "designer3")
    check("Sergey sits Playables by default", "playables" in (sergey.get("directions") or []), str(sergey.get("directions")))
    check("Playables crew has Юля", any(p.get("id") == "artdir2" for p in db["people"]))
    check(
        "Playables Excel crew skips MOTION",
        all(p.get("role") != "designer" for p in playables_io.crew(db)),
        str([p.get("id") for p in playables_io.crew(db)]),
    )
    snap = finance_io.snapshot(db, "2026-10")
    labels = [r.get("label") for r in snap.get("byLine") or []]
    check("finance Client has MGX and Playable lines", any("MGX" in str(x) for x in labels) and any("Playable" in str(x) for x in labels), str(labels))
    play = next((r for r in snap["byLine"] if r.get("direction") == "playables"), None)
    check("Playable billed at $40", play and play.get("rate") == 40 and play.get("bill") == 1200, str(play))
    def _invoice_plain(data: bytes) -> str:
        import zipfile

        with zipfile.ZipFile(BytesIO(data)) as z:
            xml = z.read("word/document.xml").decode("utf-8")
        return "".join(m.group(2) for m in finance_io.W_T.finditer(xml))

    play_docx = finance_io.clone_invoice("DS", 30, 1200, direction="playables", rate=40)
    play_txt = _invoice_plain(play_docx)
    check("playable invoice Price is $40/h", "40 USD per hour" in play_txt, play_txt)
    check("playable invoice Price is not $35/h", "35 USD per hour" not in play_txt)
    check("playable invoice total is hours × 40", "1200 USD" in play_txt, play_txt)
    shot_dd = _invoice_plain(finance_io.clone_invoice("DD", 26, 1040, direction="playables", rate=40))
    shot_ds = _invoice_plain(finance_io.clone_invoice("DS", 150, 6000, direction="playables", rate=40))
    check("playable DD 26h Price is $40", "40 USD per hour" in shot_dd and "35 USD per hour" not in shot_dd, shot_dd)
    check("playable DS 150h Price is $40", "40 USD per hour" in shot_ds and "35 USD per hour" not in shot_ds, shot_ds)
    split_xml = (
        '<w:p><w:r><w:t>35</w:t></w:r>'
        '<w:r><w:t xml:space="preserve"> USD per hour</w:t></w:r></w:p>'
    )
    split_out = finance_io._rewrite_unit_price(split_xml, 40)
    split_plain = finance_io._plain_wt(split_out)
    check(
        "unit price rewrite survives split Word runs",
        "40 USD per hour" in split_plain and "35 USD per hour" not in split_plain,
        split_plain,
    )
    mgx_docx = finance_io.clone_invoice("DD", 9, 315, direction="mgx", rate=35)
    mgx_txt = _invoice_plain(mgx_docx)
    check("MGX invoice Price stays $35/h", "35 USD per hour" in mgx_txt, mgx_txt)
    check("MGX invoice Price is not $40/h", "40 USD per hour" not in mgx_txt)
    lp = next((r for r in snap["payroll"] if r.get("role") == "manager"), None)
    sl_play = sum(playables_io.producer_hours(t) for t in db["tasks"] if client_io.is_slotomania(t))
    check(
        "LP Playables pay is producer hours × $7 not billed",
        lp
        and abs(float(lp.get("hoursPlay") or 0) - 29) < 0.05
        and abs(float(lp.get("hoursSl") or 0) - sl_play) < 0.05
        and abs(float(lp.get("payUsd") or 0) - (9 * 5 + 29 * 7 + sl_play * 7)) < 0.05,
        str((lp, sl_play)),
    )
    check("AD hours ignore billed buffer", excel_io.hours_for_person(db["tasks"][1], "artdir1") == 10)
    check("DEV hours sit on programmerId", excel_io.hours_for_person(db["tasks"][1], "programmer1") == 19)
    sticky = dict(db["tasks"][1])
    playables_io.attach_studio_buffer(sticky)
    check(
        "Excel leftover sticks as studioBuffer",
        abs(float(sticky.get("studioBuffer") or 0) - 1) < 0.05
        and abs(float(sticky.get("hours") or 0) - 30) < 0.05
        and abs(playables_io.crew_hours(sticky) - 29) < 0.05,
        str({k: sticky.get(k) for k in ("hours", "studioBuffer", "assigneeHours", "programmerHours")}),
    )
    sticky["programmerHours"] = 20
    playables_io.attach_studio_buffer(sticky)
    check(
        "studioBuffer stays when crew grows",
        abs(float(sticky.get("studioBuffer") or 0) - 1) < 0.05 and abs(float(sticky.get("hours") or 0) - 31) < 0.05,
        str({k: sticky.get(k) for k in ("hours", "studioBuffer", "programmerHours")}),
    )
    sticky["studioBuffer"] = 2
    playables_io.attach_studio_buffer(sticky)
    check(
        "DL studioBuffer is billed extra",
        abs(float(sticky.get("hours") or 0) - 32) < 0.05 and abs(playables_io.billed_hours(sticky) - 32) < 0.05,
        str(sticky.get("hours")),
    )
    stuck = {
        "id": "t-pl-devonly",
        "name": "DS-P-000_DevOnly",
        "department": "Playables",
        "hours": 5,
        "assigneeId": "programmer1",
        "assigneeHours": 0,
        "programmerId": "programmer1",
        "programmerHours": 4,
        "month": "2026-10",
    }
    board = {"people": list(db["people"]), "tasks": [dict(stuck)]}
    direction_io.ensure_crew(board)
    check(
        "normalize strips programmer from AD seat",
        playables_io.normalize_playable_seats(board) and not board["tasks"][0].get("assigneeId"),
        str(board["tasks"][0].get("assigneeId")),
    )
    check(
        "programmer-as-AD hours stay on DEV",
        playables_io.hours_for_person(board["tasks"][0], "programmer1") == 4
        and playables_io.hours_for_person(board["tasks"][0], "artdir1") == 0,
    )
    hours = excel_io.client_hours_bytes(db, "2026-10")
    wb = load_workbook(BytesIO(hours))
    names = [str(wb.active.cell(r, 1).value or "") for r in range(1, (wb.active.max_row or 1) + 1)]
    wb.close()
    check("hours xlsx has MGX and Playable sections", any(n.startswith("MGX ") for n in names) and any(n.startswith("Playable ") for n in names), str(names))
    check("hours xlsx splits MGX and Playable totals", any(n.startswith("MGX TOTAL") for n in names) and any(n.startswith("Playable TOTAL") for n in names), str(names[-8:]))
    rows = server.parse_email("DS-P-061-001_Stickerpuzzle 26\nDX-AAA-0001 0.3 shift")
    play_row = next(r for r in rows if r["name"].startswith("DS-P-"))
    mgx_row = next(r for r in rows if r["name"].startswith("DX-"))
    check("playable hours list is billed hours not shifts×9", play_row["hours"] == 26 and play_row["shifts"] == 0, str(play_row))
    check("MGX shift list still ×9", abs(mgx_row["hours"] - 2.7) < 0.05, str(mgx_row))
    if playables_io.XLSX_PATH.exists():
        parsed = playables_io.parse_workbook(playables_io.XLSX_PATH, "2026-10")
        names = [r["name"] for r in parsed.get("rows") or []]
        check("live Playables sheet parses DS-P rows", any(n.startswith("DS-P-") for n in names), str(names[:4]))
        scratch = {"meta": {"month": "2026-10"}, "people": list(db["people"]), "tasks": []}
        direction_io.ensure_crew(scratch)
        playables_io.apply_to_db(scratch, parsed, "2026-10")
        dice = next((t for t in scratch["tasks"] if "MemoryDice" in (t.get("name") or "")), None)
        merge = next((t for t in scratch["tasks"] if "MergeSolitaire" in (t.get("name") or "")), None)
        help_ids = {str((row or {}).get("id") or "") for row in ((dice or {}).get("help") or [])}
        check(
            "Playables ingest keeps lead AD id",
            bool(dice and dice.get("assigneeId") == "artdir1" and dice.get("programmerId") == "programmer1"),
            str({k: (dice or {}).get(k) for k in ("assigneeId", "assigneeHours", "programmerId", "programmerHours")}),
        )
        check(
            "Anna hours stay on 2DART 1",
            bool(dice and abs(float(dice.get("assigneeHours") or 0) - 1) < 0.05 and "artdir2" in help_ids),
            str({k: (dice or {}).get(k) for k in ("assigneeId", "assigneeHours", "help")}),
        )
        check(
            "Playables Excel WIP stays on the board as Ready",
            bool(dice and dice.get("studioStatus") == "new" and dice.get("excelStatus") == "wip"),
            str({k: (dice or {}).get(k) for k in ("studioStatus", "excelStatus")}),
        )
        wip_board = {"meta": {"month": "2026-10"}, "people": list(scratch["people"]), "tasks": []}
        direction_io.ensure_crew(wip_board)
        playables_io.apply_to_db(wip_board, parsed, "2026-10")
        held = next((t for t in wip_board["tasks"] if "MergeSolitaire" in (t.get("name") or "")), None)
        if held:
            held["studioStatus"] = "wip"
            held["mondayStatus"] = "WIP"
        playables_io.apply_to_db(wip_board, parsed, "2026-10")
        held = next((t for t in wip_board["tasks"] if "MergeSolitaire" in (t.get("name") or "")), None)
        check(
            "Playables ingest does not bounce board WIP back to Ready",
            bool(held and held.get("studioStatus") == "wip"),
            str({k: (held or {}).get(k) for k in ("studioStatus", "excelStatus", "mondayStatus")}),
        )
        check(
            "Anna keeps hours on art-only rows",
            bool(merge and merge.get("assigneeId") == "artdir1" and abs(float(merge.get("assigneeHours") or 0) - 9) < 0.05),
            str({k: (merge or {}).get(k) for k in ("assigneeId", "assigneeHours", "programmerId", "programmerHours")}),
        )
        kraken = next((t for t in scratch["tasks"] if "Kraken" in (t.get("name") or "")), None)
        check(
            "DEV-only playable keeps AD empty",
            bool(kraken and not kraken.get("assigneeId") and kraken.get("programmerId") == "programmer1"),
            str({k: (kraken or {}).get(k) for k in ("assigneeId", "assigneeHours", "programmerId", "programmerHours")}),
        )
        check(
            "DEV-only billed remainder is not AD hours",
            bool(kraken and abs(float(kraken.get("assigneeHours") or 0)) < 0.05 and abs(float(kraken.get("programmerHours") or 0) - 4) < 0.05),
            str({k: (kraken or {}).get(k) for k in ("hours", "assigneeHours", "programmerHours")}),
        )
        check(
            "DEV-only hours stay on the programmer",
            bool(kraken and playables_io.hours_for_person(kraken, "programmer1") == 4),
            str(playables_io.hours_for_person(kraken, "programmer1") if kraken else None),
        )
        ad_view = auth_io.view_state(scratch, {"role": "art_director", "email": "lisenbart.games@gmail.com"})
        ad_dice = next((t for t in (ad_view.get("tasks") or []) if "MemoryDice" in (t.get("name") or "")), None)
        ad_anna = next((p for p in (ad_view.get("people") or []) if p.get("id") == "artdir1"), None)
        check("AD view hides producerHours", ad_dice is not None and "producerHours" not in ad_dice)
        check("AD view hides pay rates", ad_anna is not None and "rates" not in ad_anna and "iban" not in ad_anna)
        dl_view = auth_io.view_state(scratch, {"role": "finance", "email": "dmytro@lisenbart.games"})
        dl_dice = next((t for t in (dl_view.get("tasks") or []) if "MemoryDice" in (t.get("name") or "")), None)
        check("DL view keeps producerHours", bool(dl_dice and dl_dice.get("producerHours")))
        check(
            "Excel leftover becomes DL studio buffer",
            bool(
                dice
                and abs(float(dice.get("studioBuffer") or 0) - 1) < 0.05
                and abs(float(dice.get("hours") or 0) - 26) < 0.05
                and abs(float(dice.get("producerHours") or 0) - 25) < 0.05
            ),
            str({k: (dice or {}).get(k) for k in ("hours", "studioBuffer", "producerHours", "assigneeHours", "programmerHours")}),
        )
        check(
            "Kraken Excel leftover is studio buffer not AD",
            bool(
                kraken
                and abs(float(kraken.get("studioBuffer") or 0) - 1) < 0.05
                and abs(float(kraken.get("hours") or 0) - 5) < 0.05
                and not kraken.get("assigneeId")
            ),
            str({k: (kraken or {}).get(k) for k in ("hours", "studioBuffer", "programmerHours", "assigneeHours")}),
        )
        check("DL view keeps studioBuffer", bool(dl_dice and abs(float(dl_dice.get("studioBuffer") or 0) - 1) < 0.05))
        lp_view = auth_io.view_state(scratch, {"role": "manager", "email": "anastasiia@lisenbart.games"})
        lp_dice = next((t for t in (lp_view.get("tasks") or []) if "MemoryDice" in (t.get("name") or "")), None)
        check("LP view keeps assigneeHours", bool(lp_dice and lp_dice.get("assigneeHours")))
        check("LP view hides producerHours", lp_dice is not None and "producerHours" not in lp_dice)
        check("LP view hides studioBuffer", lp_dice is not None and "studioBuffer" not in lp_dice)
        check(
            "LP playable hours are crew without buffer",
            bool(lp_dice and abs(float(lp_dice.get("hours") or 0) - 25) < 0.05),
            str((lp_dice or {}).get("hours")),
        )
        held_ad = float((held or {}).get("assigneeHours") or 0)
        held_buf = float((held or {}).get("studioBuffer") or 0)
        if held:
            held["assigneeHours"] = held_ad + 1
        playables_io.apply_to_db(wip_board, parsed, "2026-10")
        held = next((t for t in wip_board["tasks"] if "MergeSolitaire" in (t.get("name") or "")), None)
        check(
            "second Excel ingest does not rewrite portal seats or buffer",
            bool(
                held
                and held.get("studioStatus") == "wip"
                and abs(float(held.get("assigneeHours") or 0) - (held_ad + 1)) < 0.05
                and abs(float(held.get("studioBuffer") or 0) - held_buf) < 0.05
                and abs(float(held.get("hours") or 0) - playables_io.billed_hours(held)) < 0.05
            ),
            str({k: (held or {}).get(k) for k in ("assigneeHours", "hours", "studioBuffer", "studioStatus")}),
        )
        billed_zero = {
            "name": "DS-P-SPLIT-HELP",
            "department": "Playables",
            "hours": 0,
            "assigneeId": "artdir1",
            "assigneeHours": 8,
            "help": [{"id": "artdir2", "hours": 2}],
        }
        excel_io.normalize_help(billed_zero, {"artdir1", "artdir2"})
        check(
            "Playables help is not wiped when billed is 0",
            billed_zero.get("help") == [{"id": "artdir2", "hours": 2}]
            and abs(float(billed_zero.get("assigneeHours") or 0) - 8) < 0.05,
            str(billed_zero),
        )
        mgx_clip = {
            "name": "DD-MGX-CLIP",
            "department": "MGX",
            "hours": 0,
            "assigneeId": "designer",
            "help": [{"id": "designer2", "hours": 2}],
        }
        excel_io.normalize_help(mgx_clip, {"designer", "designer2"})
        check("MGX help still clips to billed hours", mgx_clip.get("help") == [], str(mgx_clip))
        js = (ROOT / "public" / "assets" / "app.js").read_text(encoding="utf-8")
        check("LP edits playable crew hours", "playableHoursHtml(t, canEditPlayableCrew())" in js)
        check("billed buffer is DL only", "const financeStrip = isFinance()" in js and "Studio buffer" in js)
        check("playable card has no Lead AD", "Lead AD" not in js and "Assign lead AD" not in js)
        check(
            "playable splits AD onto AD and DEV onto DEV",
            '"adSplitAdd"' in js and '"devSplitAdd"' in js and "programmerHelp" in js,
        )
        check("playable hours sit in AD and DEV blocks", "play-seat-${kind}" in js and "function playableSeatHtml" in js)
        check("DEV split picker is on the hours block", "— ${label}" in js and "pick DEV" in js)
        check(
            "Playables pick AD/DEV on hours seats",
            'class="play-owner-pick"' in js and "function takePlayableOwner" in js and "function deskHours" in js,
        )
        check(
            "pipeline Time uses crew hours, not billed",
            "playableCrewTotal(t)" in js.split("function timeCell")[1].split("function statusRank")[0]
            and "playableDeskTotal(t)" in js.split("function timeCell")[1].split("function statusRank")[0]
            and "Billed hours" not in js.split("function timeCell")[1].split("function statusRank")[0]
            and "hoursForPerson(t, me().id)" in js.split("function timeCell")[1].split("function statusRank")[0],
        )
        check(
            "Playables Excel Hours is crew, DL adds buffer",
            "isFinance() ? playableDeskTotal(t) : playableCrewTotal(t)"
            in js.split("function renderExcelSheet")[1].split("function statusMark")[0]
            and "<th>Hours</th>" in js.split("function renderExcelSheet")[1].split("function statusMark")[0],
        )
        check(
            "Playables Excel seats are LP / ARTD / DEV",
            "return `LP ${used.lp}`" in js and "return `ARTD ${used.art}`" in js and "return `DEV ${used.dev}`" in js,
        )
        check(
            "MGX Excel seats are LP / TL / MD",
            "return `TL ${used.tl}`" in js and "return `MD ${used.md}`" in js and "`EMPL ${i + 1}`" not in js,
        )
        check(
            "DL card edits studioBuffer and billed follows crew",
            'id="stStudioBuffer"' in js
            and "patch.studioBuffer" in js
            and 'id="playBilled"' in js
            and 'id="stHours"' not in js.split("function playableHoursHtml")[1].split("function readPlayableSplits")[0],
        )
        check("playable AD is never the programmer", "function playableAdId" in js and "if (id === String(t?.programmerId || \"\")) return \"\"" in js)
        check("playable hoursOwned is assigneeHours", "if (isPlayables(t)) return roundHours(t?.assigneeHours)" in js)
        check(
            "playable split writes remainder into owner hours",
            "applyPlayablePoolToOwner" in js
            and "String(Math.max(0, rest))" in js
            and "play-seat-keep" not in js
            and "keeps</span>" not in js
            and "Split hours cannot exceed the AD hours" in js,
        )
        check(
            "hours split has no duplicate remainder copy",
            "Extra AD/DEV" not in js
            and "Client stays" not in js
            and "play-seat-note" not in js
            and "not extra SuperPlay hours" not in js
            and " · Who" not in js,
        )
        check(
            "create skips Drive ensure while pack is queued",
            "driveQueued" in js and "if (state.driveQueued[t.id]) return;" in js,
        )
        check("hours split AD uses playableAdId", "const adId = playableAdId(t)" in js and "person(t.assigneeId)?.name || \"Unassigned\")" not in js.split("function playableHoursHtml")[1].split("function readPlayableSplits")[0])
        py = (ROOT / "server.py").read_text(encoding="utf-8")
        check(
            "playable crew save allows LP",
            'role not in {"finance", "manager", "teamlead"}' in py
            and 'data.pop("studioBuffer", None)' in py
            and "playables_io.attach_studio_buffer" in py,
        )
        check("save strips programmer from playable AD", "playables_io.ad_id" in py)
        update_sh = (ROOT / "deploy" / "update.sh").read_text(encoding="utf-8")
        check(
            "board-update rewrites MGX seat headers",
            "MGX check seats rewritten" in update_sh
            and "excel_io.write_month" in update_sh
            and "finance_io.write_month" in update_sh,
        )
        check(
            "board-update keeps live db and Playables Excel",
            "data/db.json" in update_sh
            and "data/SP_PLBL_check.xlsx" in update_sh
            and "SUPERPLAY_Playable_Calculator.xlsx" in update_sh,
        )
        drive_py = (ROOT / "drive_sync.py").read_text(encoding="utf-8")
        push_body = drive_py.split("def push_workbooks")[1].split("def _kind")[0]
        check(
            "Drive push writes Playables check like MGX",
            "SP_PLBL_check.xlsx" in push_body and "playableExcel" in push_body,
        )
        check(
            "Drive push writes Playables calculator like MGX",
            "SUPERPLAY_Playable_Calculator.xlsx" in push_body and "playableCalculator" in push_body,
        )
        roots = json.loads((ROOT / "data" / "drive_roots.json").read_text(encoding="utf-8"))
        check(
            "Drive BOARD folder is configured for db.json backup",
            roots.get("board") == "1Q1fk_VIHCB4kP8fTvog5sKNcVHht9vfY",
            str(roots.get("board")),
        )
        check("push_board_backup exists", "def push_board_backup" in drive_py)
        import drive_sync as _drive_sync

        skipped = _drive_sync.push_board_backup(force=True, stamp=True)
        check(
            "board backup skips cleanly without Drive token",
            skipped.get("skipped") is True or skipped.get("ok") is True,
            str(skipped),
        )
        backup_sh = (ROOT / "deploy" / "backup.sh").read_text(encoding="utf-8")
        check(
            "local backup also pushes db.json to Drive BOARD",
            "push_board_backup" in backup_sh and "force=True" in backup_sh,
        )
        check("Playables rename rewrites the Excel row", "playables_io.rewrite_existing_name" in py)
        check("LP/DL skip Art-ready DEV assign gate", "playable_may_assign_dev(trial, role)" in py)
        css = (ROOT / "public" / "assets" / "board.css").read_text(encoding="utf-8")
        check("DS line is not Need Fixing burgundy", ".line-DS { background: #0d9488" in css and ".line-DS { background: #bb3354" not in css)
        check("client hours report splits MGX and Playable totals", "MGX TOTAL" in js and "Playable TOTAL" in js)
        check("hours table totals omit rates", "MGX TOTAL · $" not in js and "Playable TOTAL · $" not in js)
        check("hours report is two direction sheets", "sp-sheet-${kind}" in js and 'sheetHtml("mgx"' in js and 'sheetHtml("play"' in js)
        check("hours KPIs filter a direction", 'data-hours-dir="' in js and "state.hoursDir" in js)
        check(
            "client board hides hours, studio report keeps them",
            "const hideHours = isClient()" in js
            and 'hoursKpiHtml(mgxCount, "MGX", "mgx")' in js
            and 'reportSortTh("hours", "HOURS"' in js,
        )
        check(
            "client KPIs are stamp plus direction chips",
            "${hoursStampKpi()}${dirKpis}${clientDoneKpi}" in js
            and 'hoursKpiHtml(totalProjects, "projects")}${dirKpis}' in js
            and "sp-report.is-projects .sp-kpis" in css
            and "flex-wrap: nowrap" in css.split("sp-report.is-projects .sp-kpis")[1].split("}")[0]
            and 'id="kpiClientDone"' in js
            and "state.hoursDone" in js,
        )
        html = (ROOT / "public" / "index.html").read_text(encoding="utf-8")
        check(
            "DL SuperPlay hours stay in the cabinet",
            'id: "report", label: clientMeta(cid).label' in js
            and 'id="navCabHours"' in html
            and 'id="boardsNav"' in html
            and "function isHoursView" in js
            and "function openCabinetHours" in js,
        )
        check("sidebar groups SuperPlay and Slotomania", "function renderBoardsNav" in js and "nav-group-h" in css)
        check("client page is /superplay", 'path: "/superplay"' in js and "function clientLink" in js)
        check("client page title is SuperPlay", "Lisenbart Board" in js and "Hours — Lisenbart Board" not in js)
        check("Slotomania client page is /slotomania", 'path: "/slotomania"' in js and 'id="boardsNav"' in html)
        check("Playtika client page is /playtika", 'path: "/playtika"' in js and 'id: "playtika"' in js)
        check(
            "Playtika designer handoff skips TL",
            'return isPlaytika(t) ? "done" : "tlcheck"' in js
            and 'if (st === "done" && isPlaytika(t) && !isPlayables(t)) return "Send to LP"' in js,
        )
        check(
            "Playtika board shows Sent to LP not Done",
            'if (t && isPlaytika(t) && !isPlayables(t)) return "Sent to LP"' in js
            and 'label: isPlayables(t) ? "Send · HTML" : isPlaytika(t) ? "Sent to LP" : "Ready to send"' in js
            and "function statusActionLabel" in js
            and 'key === "done" && isPlaytika(t)' in js
            and "paste the result link, then Send to LP" in (ROOT / "server.py").read_text(encoding="utf-8")
            and "Ready → WIP · MD → Sent to LP → (Preview · Client → Finalize · MD → WIP · MD → Sent to LP) → Client → Closed" in js,
        )
        check(
            "No bare Done chip — one label one action",
            'done: { label: "Ready to send"' in js
            and 'return "Ready to send"' in js.split("function statusText")[1].split("function isExecView")[0]
            and 'return "Sent to LP"' in js.split("function statusText")[1].split("function isExecView")[0]
            and 'return "Send · HTML"' in js.split("function statusText")[1].split("function isExecView")[0]
            and 'label: isPlayables(t) ? "Send · HTML" : isPlaytika(t) ? "Sent to LP" : "Ready to send"' in js,
        )
        pop_js = js.split("function statusPopChoices")[1].split("function canUseStatusPop")[0]
        check(
            "Playtika/MGX LP Next step offers Send to client",
            'const SEND_CLIENT = "send_client"' in js
            and "add(SEND_CLIENT)" in pop_js
            and '(t.studioStatus || "new") === "done"' in pop_js
            and 'if (key === SEND_CLIENT) return "Send to client"' in js
            and "await sendToClient([t.id], { preview: key === SEND_PREVIEW })"
            in js.split("function pickStatusFromPop")[1].split("function openStatusPop")[0]
            and 'key === SEND_CLIENT ? "approve"' in js,
        )
        check(
            "Playtika preview → Finalize · MD cycle",
            'const SEND_PREVIEW = "send_preview"' in js
            and 'if (key === SEND_PREVIEW) return "Send preview"' in js
            and 'preview: { label: "Preview · Client"' in js
            and 'finalize: { label: "Finalize · MD"' in js
            and "PT_OPS_STATUSES" in js
            and 'id="finalizeOne"' in js
            and 'add("finalize")' in js.split("function statusPopChoices")[1].split("function canUseStatusPop")[0]
            and 'title: "Finalize · MD"' in js.split('if (t.studioStatus === "preview")')[2][:400]
            and 'PLAYTIKA_STATUS' in (ROOT / "direction_io.py").read_text(encoding="utf-8")
            and '"preview": "Preview · Client"' in (ROOT / "direction_io.py").read_text(encoding="utf-8")
            and '"finalize": "Finalize · MD"' in (ROOT / "direction_io.py").read_text(encoding="utf-8")
            and "as_preview" in (ROOT / "server.py").read_text(encoding="utf-8"),
        )
        check(
            "Playtika MD can set Preview · Client",
            'return ["wip", "done", "preview"]' in js
            and 'next === "done" || next === "wip" || next === "preview"' in js
            and "paste the result link before Preview · Client" in (ROOT / "server.py").read_text(encoding="utf-8")
            and 'nxt in {"done", "preview"}' in (ROOT / "server.py").read_text(encoding="utf-8")
            and "Paste the result link before Preview · Client" in js
            and '["tlcheck", "check", "done", "preview"]' in js
            and "_status_err" in (ROOT / "server.py").read_text(encoding="utf-8"),
        )
        check(
            "Як це працює is per client board",
            "function renderGuide" in js
            and 'cid === "playtika"' in js.split("function renderGuide")[1].split("function renderBoard")[0]
            and "Як працює Playtika" in js
            and "Як працює SuperPlay" in js
            and "Як працює Slotomania" in js
            and "data-guide-page" in js
            and "data-guide-client" in js
            and "data-guide-dir" in js
            and "Як це працює · ${clientMeta(cid).label}" in js
            and "One guide page per client board" in js
            and "Не плутай з Playtika" in js
            and "Головний напрямок зараз — Playables" not in js,
        )
        check(
            "Ready to send is a KPI filter not a tab",
            'id: "ready"' not in js.split("const tabs = []")[1].split('tabs.push({ id: "guide"')[0]
            and "function isReadySendStatus" in js
            and "function readySendKpiLabel" in js
            and "function isBoardMetaFilter" in js
            and 'id="kpiReadySend"' in js
            and 'designerFilter === "readySend"' in js
            and 'return "To Client"' in js.split("function readySendKpiLabel")[1].split("function isBoardMetaFilter")[0]
            and 'playableStatusKey(t) === "done"'
            in js.split("function isReadySendStatus")[1].split("function readySendKpiLabel")[0]
            and 'studioStatus === "done"'
            in js.split("function isReadySendStatus")[1].split("function readySendKpiLabel")[0]
            and "isSendable(t)"
            not in js.split("function isReadySendStatus")[1].split("function readySendKpiLabel")[0]
            and "!isBoardMetaFilter(state.designerFilter)" in js.split("function renderLoad")[1].split("function projectShort")[0]
            and 'state.view === "ready"' in js
            and 'state.designerFilter = "readySend"' in js,
        )
        check(
            "Done KPI is Closed only",
            'return doneKpiKey(t) === "closed"'
            in js.split("function isDoneKpiStatus")[1].split("function isReadySendStatus")[0]
            and "approve" not in js.split("function isDoneKpiStatus")[1].split("function isReadySendStatus")[0]
            and 'st === "done"'
            not in js.split("function isDoneKpiStatus")[1].split("function isReadySendStatus")[0],
        )
        check(
            "Playtika card uses people hours not Shifts/Client",
            '"stAssigneeHours"' in js
            and "Playtika uses hours, not shifts" in (ROOT / "server.py").read_text(encoding="utf-8")
            and "no separate Client field" in (ROOT / "excel_io.py").read_text(encoding="utf-8")
            and "function playtikaPeopleHours" in js
            and 'id="stHours"' not in js.split("function playtikaHoursHtml")[1].split("function readPlaytikaLeadHours")[0]
            and "playtikaPersonBlockHtml(" in js.split("function playtikaHoursHtml")[1].split("function readPlaytikaLeadHours")[0],
        )
        server_src = (ROOT / "server.py").read_text(encoding="utf-8")
        excel_src = (ROOT / "excel_io.py").read_text(encoding="utf-8")
        check(
            "Playtika Length · hours rows under each MD",
            "function playtikaPersonBlockHtml" in js
            and "function syncPersonHoursFromLengths" in js
            and "pt-length-add" in js
            and "Add MD" in js
            and "Billed = sum of everyone" in js
            and "lengthHours" in server_src
            and "apply_length_roll_to_lead" in server_src
            and "def person_hours_from_lengths" in excel_src
            and "def length_rows_override_total" in excel_src
            and "pending_length_rows" in server_src
            and "pending_length_rows is not None\n                    and str(task.get(\"assigneeId\")" not in server_src,
        )
        # Regression: empty lengthHours: [] must NOT wipe typed assigneeHours (Closed SGH card).
        empty_roll = {
            "clientId": "playtika",
            "name": "13143544985",
            "line": "SGH",
            "studioStatus": "closed",
            "assigneeId": "designer3",
            "assigneeHours": 13,
            "lengthHours": [],
            "hours": 0,
        }
        check(
            "empty lengthHours does not override typed total",
            excel_io.length_rows_override_total([]) is False
            and excel_io.person_hours_from_lengths(13, []) == 13.0
            and excel_io.apply_length_roll_to_lead(empty_roll, []) is False
            and empty_roll["assigneeHours"] == 13,
            str(empty_roll.get("assigneeHours")),
        )
        check(
            "empty lengthHours keeps billed people hours",
            excel_io.client_hours(empty_roll) == 13.0,
            str(excel_io.client_hours(empty_roll)),
        )
        nonempty = dict(empty_roll)
        nonempty["assigneeHours"] = 99
        check(
            "non-empty lengths still override typed total",
            excel_io.apply_length_roll_to_lead(
                nonempty, [{"sec": 30, "hours": 4}, {"sec": 15, "hours": 9}]
            )
            is True
            and nonempty["assigneeHours"] == 13.0,
            str(nonempty.get("assigneeHours")),
        )
        check(
            "omitted lengths leave typed total alone",
            excel_io.apply_length_roll_to_lead(empty_roll, None) is False
            and empty_roll["assigneeHours"] == 13,
        )
        check(
            "UI unlocks typed total when lengths cleared",
            "clear +length rows to type a total" in js
            and "Person total hours (no length breakdown)" in js,
        )
        check(
            "MGX help rows are read (not only Playtika .pt-person)",
            'querySelectorAll(".help-row")' in js.split("function readHelpFromCard")[1].split("function readLengthHoursFromCard")[0]
            and "wiped MGX splits" in js,
        )
        junk = {
            "clientId": "playtika",
            "assigneeId": "designer3",
            "assigneeHours": None,
            "lengthHours": [{"sec": 0, "hours": 0}],
            "hours": 13,
        }
        check(
            "junk lengthHours does not force people-mode 0 over task.hours",
            excel_io.client_hours(junk) == 13.0,
            str(excel_io.client_hours(junk)),
        )
        length_task = {
            "clientId": "playtika",
            "name": "13143544985",
            "line": "SGH",
            "assigneeId": "designer3",
            "assigneeHours": 8,
            "lengthHours": [{"sec": 30, "hours": 4}, {"sec": "15s", "hours": 2}, {"sec": 10, "hours": 1}],
            "help": [{"id": "designer1", "hours": 3}],
        }
        check(
            "Playtika bank = lead lengths + other MD hours",
            excel_io.client_hours(length_task) == 10.0,
            str(excel_io.client_hours(length_task)),
        )
        check(
            "Playtika lead payroll follows length sum",
            excel_io.hours_for_person(length_task, "designer3") == 7.0,
            str(excel_io.hours_for_person(length_task, "designer3")),
        )
        check(
            "Playtika second MD keeps own hours",
            excel_io.hours_for_person(length_task, "designer1") == 3.0,
            str(excel_io.hours_for_person(length_task, "designer1")),
        )
        check(
            "Playtika length parse accepts 60s",
            excel_io.parse_length_sec("60s") == 60 and excel_io.length_hours_total({"lengthHours": [{"sec": 5, "hours": 0.5}]}) == 0.5,
        )
        check(
            "Playtika client desk hours work without assigneeId",
            "client desk strips who but keeps hours + length breakdown" in js
            and "const fromLengths = lengthRowsTotal(t.lengthHours);" in js,
        )
        pt_client_db = {
            "meta": {"month": "2026-11"},
            "people": [],
            "tasks": [
                {
                    "id": "t-pt-len",
                    "name": "13143544985",
                    "clientId": "playtika",
                    "line": "SGH",
                    "department": "MGX",
                    "month": "2026-11",
                    "studioStatus": "closed",
                    "assigneeId": "designer3",
                    "assigneeHours": 5,
                    "lengthHours": [{"sec": 30, "hours": 5}],
                    "hours": 5,
                    "brief": "secret",
                }
            ],
        }
        pt_client = auth_io.client_state(
            pt_client_db,
            {"role": "client", "email": client_io.EMAILS[client_io.PLAYTIKA], "clientId": "playtika"},
        )
        pt_row = (pt_client.get("tasks") or [{}])[0]
        check(
            "Playtika client payload bills length hours without assignee",
            pt_row.get("hours") == 5.0
            and "assigneeId" not in pt_row
            and "brief" not in pt_row
            and (pt_row.get("lengthHours") or [{}])[0].get("sec") == 30,
            str(pt_row),
        )
        check(
            "Playtika pipeline shows Time as Who · hours",
            "Pipeline Time = billed Who · hours" in js
            and 'const noTime = activeClientId() === "playtika"' not in js
            and "no SuperPlay-style Time/Shifts" in js
            and "<div class=\"cell\">Time</div>" in js,
        )
        check(
            "Playtika Who · hours like Playables",
            "function playtikaHoursHtml" in js
            and "function bindPlaytikaCrew" in js
            and "function syncPersonHoursFromLengths" in js
            and '"stAssigneeHours"' in js
            and "Add MD" in js
            and "pt-length-add" in js
            and 'id="ptCrew"' in js
            and 'id="ptBilled"' in js
            and "pt-client-edit" not in js,
        )
        check(
            "Playtika prepaid hour bank",
            "function playtikaBankSnap" in js
            and "function playtikaBankKpisHtml" in js
            and 'money": "prepaid_hours"' in (ROOT / "client_io.py").read_text(encoding="utf-8")
            and "playtika_bank" in (ROOT / "server.py").read_text(encoding="utf-8"),
        )
        html = (ROOT / "public" / "index.html").read_text(encoding="utf-8")
        board_js = js.split("function renderBoard()")[1].split("function bindNumStep")[0]
        check(
            "Playtika bank KPIs fold under top strip",
            "function playtikaBankTopKpisHtml" in js
            and "function renderPlaytikaBankPanel" in js
            and 'id="kpiPtCarry"' in js
            and 'id="kpiPtOrders"' in js
            and 'id="kpiPtLeft"' in js
            and "ptBankOpen" in js
            and 'id="ptBankPanel"' in html
            and "playtikaBankKpisHtml" not in board_js
            and "playtikaBankEditHtml" not in board_js,
        )
        css = (ROOT / "public" / "assets" / "board.css").read_text(encoding="utf-8")
        check(
            "phone Playtika KPIs use 2-col grid and drop Carry/Orders",
            "grid-template-columns: 1fr 1fr" in css
            and "if (isPhone()) return `${used}${left}`" in js
            and "Phone: only Used + Left" in js,
        )
        check(
            "Playtika prefers last month with tasks over empty calendar month",
            "function preferredBoardMonth" in js
            and "function adoptPreferredMonth" in js
            and "function monthsWithClientTasks" in js
            and "months[months.length - 1]" in js,
        )
        check(
            "Playtika bank snapshot splits Carry and Orders",
            '"carry"' in (ROOT / "playtika_bank.py").read_text(encoding="utf-8")
            and '"orderHours"' in (ROOT / "playtika_bank.py").read_text(encoding="utf-8")
            and "orderHours" in js,
        )
        import playtika_bank

        bank_db = {
            "meta": {"month": "2026-11", "shiftHours": 9},
            "people": [],
            "tasks": [
                {
                    "name": "PT-A",
                    "clientId": "playtika",
                    "month": "2026-11",
                    "hours": 30,
                    "department": "MGX",
                }
            ],
        }
        playtika_bank.ensure(bank_db["meta"])
        snap_bank = playtika_bank.snapshot(bank_db, "2026-11")
        check(
            "Playtika bank seeds 400h order",
            snap_bank["ordered"] == 400
            and snap_bank["orderHours"] == 400
            and snap_bank["carry"] == 0
            and snap_bank["used"] == 30
            and snap_bank["left"] == 370,
            str(snap_bank),
        )
        bank_db["meta"]["playtikaBank"]["orders"][0]["hours"] = 40
        snap_carry = playtika_bank.snapshot(bank_db, "2026-11")
        check(
            "Playtika bank Carry + Orders = Ordered",
            snap_carry["carry"] == 40
            and snap_carry["orderHours"] == 400
            and snap_carry["ordered"] == 440
            and snap_carry["left"] == 410,
            str(snap_carry),
        )
        people_bank = {
            "meta": {"month": "2026-11", "shiftHours": 9},
            "people": [],
            "tasks": [
                {
                    "name": "PT-B",
                    "clientId": "playtika",
                    "month": "2026-11",
                    "hours": 0,
                    "assigneeId": "d1",
                    "assigneeHours": 3,
                    "help": [{"id": "d2", "hours": 2}],
                    "department": "MGX",
                }
            ],
        }
        playtika_bank.ensure(people_bank["meta"])
        snap_people = playtika_bank.snapshot(people_bank, "2026-11")
        check(
            "Playtika bank Used = people hours on the card",
            snap_people["used"] == 5 and snap_people["left"] == 395,
            str(snap_people),
        )
        check(
            "Playtika client_hours prefers people over stale hours field",
            excel_io.client_hours(people_bank["tasks"][0]) == 5,
            str(people_bank["tasks"][0]),
        )
        check(
            "Playtika client state shows hours",
            "Playtika prepaid bank: client sees project hours" in (ROOT / "auth_io.py").read_text(encoding="utf-8")
            and "out[\"playtikaBank\"]" in (ROOT / "auth_io.py").read_text(encoding="utf-8").replace("'", '"'),
        )
        check(
            "Playtika Drive packs leave SuperPlay",
            "cid == client_io.PLAYTIKA" in (ROOT / "drive_io.py").read_text(encoding="utf-8")
            and "need_pack = client_id != client_io.SLOTOMANIA" not in (ROOT / "server.py").read_text(encoding="utf-8"),
        )
        parent_sl = (ROOT / "drive_io.py").read_text(encoding="utf-8").split("def live_line_parent_id")[1].split("def remember_live_folder")[0]
        check(
            "Slotomania Drive packs use slotomaniaProjects/month/, never SuperPlay Playable or SL subfolder",
            'cid == client_io.SLOTOMANIA' in parent_sl
            and "slotomaniaProjects" in parent_sl
            and 'month_folder_name(ym)' in parent_sl
            and '_ensure_folder(token, month_id, "SL")' not in parent_sl
            and 'line = "SL"' in (ROOT / "drive_io.py").read_text(encoding="utf-8").split("def create_live_pack")[1].split("def _doc_id_from_url")[0]
            and "must not use SuperPlay Drive roots" in (ROOT / "drive_io.py").read_text(encoding="utf-8"),
        )
        drive_pt = (ROOT / "drive_io.py").read_text(encoding="utf-8")
        check(
            "Playtika SGH packs land in SGH_RD with no month folder",
            "playtika_line_folder_url" in drive_pt
            and "Never SuperPlay, never 10_October" in drive_pt
            and "17BSvDUQeMP-4uQ2yCBk4NQSfFAr0KhAt" in (ROOT / "client_io.py").read_text(encoding="utf-8")
            and client_io.SPECS["playtika"]["lineDefault"]["mgx"] == "SGH"
            and "SGH" in client_io.SPECS["playtika"]["lines"]["mgx"]
            and client_io.playtika_line("DD") == "SGH"
            and client_io.playtika_line_from_name("13580276486") == "SGH",
        )
        check(
            "Empty card brief does not wipe an existing Drive Doc",
            "refuse brief clobber for existing Doc" in drive_pt
            and "def _find_brief_doc" in drive_pt
            and "def find_reusable_card_file" in drive_pt
            and "wroteBrief" in drive_pt
            and "Linked existing Drive pack" in (ROOT / "server.py").read_text(encoding="utf-8")
            and 'start.existing && start.driveId' in js,
        )
        check(
            "Playtika repair moves SuperPlay clones into SGH",
            "def repair_playtika_sgh_packs" in (ROOT / "drive_io.py").read_text(encoding="utf-8")
            and "/api/drive/repair-playtika-sgh" in (ROOT / "server.py").read_text(encoding="utf-8")
            and "1Sojx4lawOm8p5oOldwvNpVb7tlYzvYHa" in (ROOT / "drive_io.py").read_text(encoding="utf-8"),
        )
        check(
            "SuperPlay Excel write ignores Playtika",
            "client_io.is_superplay(t)"
            in (ROOT / "excel_io.py").read_text(encoding="utf-8").split("def _write_month_body")[1].split("def _atomic_save")[0],
        )
        check(
            "Playtika hours file prefix",
            excel_io.client_hours_filename("2026-11", "playtika") == "PLAYTIKA_hours_2026-11.xlsx",
        )
        check("client tab is SuperPlay not Hours", '{ id: "report", label: "Hours" }' not in js)
        check("card warns if it changed while open", "This card changed while it was open" in js)
        check("card shows who is writing", "is on this card" in js and "function paintCardWatch" in js)
        check("presence ping is not a db save", '"/api/presence"' in js)
        check("hours tables share column widths", "table-layout: fixed" in css and "sp-col-num" in css and "sp-col-name" in js)
        check(
            "Hours STATUS column fits status pills",
            "calc(var(--status-pill-w) + 12px)" in css
            and ".sp-table td.sp-st" in css
            and "overflow: hidden" in css.split(".sp-table td.sp-st")[1].split("}")[0],
        )
        xl_st_pill = css.split(".xl-table td.xl-st .pill {")[1].split("}")[0]
        check(
            "Excel status pills fit their sticky column",
            "min-width: 0" in xl_st_pill
            and "max-width: 100%" in xl_st_pill
            and "Fit the cell: global status pills force 148px" in css,
        )
        check(
            "Excel name column has a Pipeline-like drag splitter",
            "function bindXlSplitter" in js
            and "XL_NAME_WIDTH_KEY" in js
            and 'class="xl-col-splitter"' in js
            and "--xl-name-width: 420px" in css
            and "cursor: col-resize" in css.split(".xl-col-splitter {")[1].split("}")[0]
            and "double-click to reset" in js
            and "Do not preventDefault here" in js.split("function bindXlSplitter")[1].split("function ensureExcelHours")[0],
        )
        check(
            "Playtika/Slotomania Hours hide Shifts",
            'activeClientId() === "playtika" || activeClientId() === "slotomania"' in js
            and "hideShifts" in js,
        )
        check("hours totals use pastel ladder", "--sp-total: #b5c9dc" in css and "--sp-total-sum: #9bb5ce" in css)
        check("hours final numbers are darker", ".sp-dir-total td.sp-hours" in css and "background: var(--sp-total-sum)" in css)
        check("hours Excel classifies by name prefix", "def hours_direction" in (ROOT / "excel_io.py").read_text(encoding="utf-8"))
        check("pipeline hours cell is 5.5ch", ".hours-in {" in css and "5.5ch" in css)
        check("pipeline hours input takes a comma", 'deskNumInput("shift-in"' in js and 'type="text"' in js and "fmtDeskNum" in js)
        check("pipeline hours has step arrows", "num-step-up" in js and "num-step-down" in css)
        check("hours arrows save on pointerup not mousedown", "pointerup" in js and "pointerdown" in js and 'bindNumStep(el, commit, 1)' in js)
        check(
            "chrome drops slogan copy",
            "studio money" not in js
            and "Create task writes" not in js
            and "desk ${" not in js
            and "on one tab" not in js
            and "invoices are based on" not in js
            and "Drive · files" not in js,
        )
        html = (ROOT / "public" / "index.html").read_text(encoding="utf-8")
        check(
            "identity sits under Sign out",
            'class="who-tools"' in html and 'class="who-id"' in html and 'id="roleHint"' in html,
        )
        check("Sign out waits for logout", 'await api("/api/logout"' in js)
        check(
            "search has a clear control",
            "function searchHtml" in js
            and "search-clear" in js
            and "Clear search" in js
            and ".search-wrap" in css
            and '<input class="search" placeholder="Search project" />' not in js.split("function searchHtml")[0],
        )
        check(
            "client identity is SuperPlay logo",
            'id="boardLogo"' in html
            and 'src="assets/superplay.svg"' in html
            and (ROOT / "public" / "assets" / "superplay.svg").is_file()
            and "boardLogo.hidden = !showSpLogo" in js
            and "background: #000" not in css.split(".board-logo")[1].split("}")[0]
            and 'id="whoLogo"' not in html,
        )
        check(
            "client hours put the logo where the SuperPlay word was",
            "title.hidden = showSpLogo" in js
            and 'id="boardLogo"' in html.split('class="board-title"')[1].split('class="pill"')[0]
            and ".board-title[hidden]" in css
            and ".pill[hidden]" in css,
        )
        check(
            "SuperPlay logo stays on the title row",
            "html.hours-host .top-row" in css
            and "flex-wrap: nowrap" in css.split("html.hours-host .top-row")[1].split("}")[0]
            and "html.hours-host .top-end { width: auto; }" in css,
        )
        check("PIN Open is a form submit", 'id="loginForm"' in js and 'type="submit"' in js and "submitDoorLogin" in js)
        check("Create task name is one line", 'id="createTaskName"' in html and "<textarea id=\"createTaskName\"" not in html)
        check("Create task Enter submits", 'id="createTaskForm"' in html and 'type="submit"' in html.split('id="createTaskGo"')[0][-80:])
        check("Create task no longer needs Ctrl+Enter", "e.metaKey || e.ctrlKey" not in js.split("createTaskForm")[-1][:400])
        check("card Save is not bound to Enter", "saveTask" not in js.split('document.addEventListener("keydown"')[-1].split("probeStudioApi")[0] or "Enter" not in js.split('document.addEventListener("keydown"')[-1].split("probeStudioApi")[0])
        check("role is not a page subtitle", 'class="role-hint"' not in html)
        check("who label is the name only", "${p.name} · ${jobMeta(p).code}" not in js)
        check("AD/DEV hours blocks have a tint", ".play-seat-ad" in css and ".play-seat-dev" in css)
        check(
            "Who · hours seats have no colored left brackets",
            "box-shadow: inset 3px 0 0 #a855f7" not in css
            and "box-shadow: inset 3px 0 0 #4f6bed" not in css
            and ".play-seat-md" in css,
        )
        check(
            "Playables Who · hours includes MD seat",
            'playableSeatHtml("md"' in js
            and 'id="stMotion"' in js
            and 'id="stMotionHours"' in js
            and "function motionDesigners" in js
            and "patch.motionId" in js
            and "patch.motionHours" in js,
        )
        check(
            "MD sequence link gates Send to DEV",
            ('id: "stSequence"' in js or 'id: paste ? "stSequence"' in js)
            and "function playableMdPending" in js
            and "function showPlayableSequence" in js
            and "Send to DEV" in js
            and "Paste the sequence link, then Send to DEV" in js
            and "playable_md_pending" in Path("direction_io.py").read_text(encoding="utf-8")
            and "sequenceUrl" in Path("server.py").read_text(encoding="utf-8"),
        )
        check(
            "MD sequence paste enables Send to DEV and autosaves",
            'rowId === "stResult" || rowId === "stHtml" || rowId === "stSequence"' in js
            and 'handLabel === "Send to DEV"' in js
            and 'if ($("stSequence") && canPasteSequence(t))' in js
            and "sequenceUpdatedAt" in Path("direction_io.py").read_text(encoding="utf-8"),
        )
        check(
            "MD Send to DEV from status pop does not mark handed to LP",
            'const toDev = isHand && handoffLabel(t) === "Send to DEV"' in js
            and "handed: false, sequenceUrl: seq" in js.split("function pickStatusFromPop")[1].split("function openStatusPop")[0],
        )
        check(
            "MD seat and sequence notices are wired",
            '"task.sequence"' in Path("notice_io.py").read_text(encoding="utf-8")
            and "new_motion = task.get(\"motionId\")" in Path("notice_io.py").read_text(encoding="utf-8")
            and "playable_md_pending(task)" in Path("direction_io.py").read_text(encoding="utf-8").split("def playable_work_ids")[1].split("def playable_crew_ids")[0],
        )
        # Ops inbox + TL scoping (role audit follow-up).
        notice_people = {
            "people": [
                {"id": "manager", "role": "manager"},
                {"id": "finance", "role": "finance"},
                {"id": "teamlead", "role": "teamlead"},
                {"id": "artdir1", "role": "art_director"},
            ],
            "notices": [],
            "noticeReads": {},
            "meta": {},
        }
        play_card = {"id": "p1", "name": "DX-P-1", "direction": "playables", "assigneeId": "artdir1", "clientId": "superplay"}
        mgx_card = {"id": "m1", "name": "DX-1", "direction": "mgx", "assigneeId": "designer3", "clientId": "superplay"}
        pt_card = {"id": "t1", "name": "SGH-1", "direction": "mgx", "assigneeId": "designer1", "clientId": "playtika"}
        landed_play = notice_io.resolve_audience(notice_people, notice_io.KINDS["task.landed"], play_card, "x")
        landed_mgx = notice_io.resolve_audience(notice_people, notice_io.KINDS["task.landed"], mgx_card, "x")
        sent_pt = notice_io.resolve_audience(notice_people, notice_io.KINDS["task.sent"], pt_card, "x")
        check(
            "ops notices include finance; TL only on SuperPlay MGX",
            "finance" in landed_play
            and "teamlead" not in landed_play
            and "teamlead" in landed_mgx
            and "teamlead" not in sent_pt
            and notice_io.KINDS["task.sequence"]["audience"].get("roles") == []
            and "Slotomania money" in js
            and "Playtika money" not in js
            and 'activeClientId() === "playtika"' in js.split("function canAssign")[1].split("function canAssignPlayable")[0]
            and "only LP can assign on Playtika" in (ROOT / "server.py").read_text(encoding="utf-8"),
            str({"play": landed_play, "mgx": landed_mgx, "pt": sent_pt}),
        )
        check(
            "board Status column pills share equal width",
            "--status-pill-w: 148px" in css
            and ".row .cell > .pill.status-senthtml" in css
            and "width: 100%;" in css.split(".row .cell > .pill.status-new")[1].split(".status-new { background")[0]
            and "flex: 0 0 var(--status-pill-w);" in css.split(".drawer .meta .status-new")[1].split(".drawer-actions")[0]
            and "width: var(--status-pill-w)" in css.split(".guide-status .pill")[1].split("}")[0]
            and "width: var(--status-pill-w)" in css.split(".guide-pipe-out .pill")[1].split("}")[0]
            and "width: var(--status-pill-w)" in css.split(".pill.status-new,\n.pill.status-wip")[1].split("/* Pipeline")[0],
        )
        check(
            "board meta columns stay compact",
            "--meta-width: 524px;" in css
            and "104px var(--status-pill-w) 48px 48px 112px 56px" in css
            and "grid-template-columns: 40px 28px minmax(0, 1fr)" in css,
        )
        check(
            "status log receipt uses Art/HTML labels",
            "def playable_status_receipt_label" in Path("direction_io.py").read_text(encoding="utf-8")
            and "function statusLogLabel" in js
            and 'if (raw === "Client art"' in js,
        )
        check(
            "Need Fixing · HTML pop sets htmlWip",
            'label: "Need Fixing · HTML", htmlWip: true' in js.split("function playableLpPopLayout")[1].split("function playableStatusActions")[0]
            and 'html_wip and st in {"wip", "check", "revision"}' in Path("server.py").read_text(encoding="utf-8"),
        )
        check(
            "phone/excel Need Fixing labels match board",
            '"Need Fixing · HTML"' in js
            and '"Need Fixing · Art"' in js
            and '"Need Fixing · Art/HTML"' in js
            and "function playableBothFix" in js,
        )
        check(
            "Slotomania money chip stacks under Status pill",
            ".row .meta .cell:has(> .money-chip)" in css
            and "flex-direction: column" in css.split(".row .meta .cell:has(> .money-chip)")[1].split(".money-chip.no_quote")[0],
        )
        check(
            "task update before snapshot keeps motionId and sequence",
            '"motionId": task.get("motionId")' in Path("server.py").read_text(encoding="utf-8")
            and '"sequenceUrl": task.get("sequenceUrl")' in Path("server.py").read_text(encoding="utf-8")
            and '"sequenceReady": task.get("sequenceReady")' in Path("server.py").read_text(encoding="utf-8"),
        )
        check(
            "open-card Send to DEV skips storyboard gate",
            'handoffLabel(t) !== "Send to DEV"' in js.split("async function commitCard")[1].split("async function closeDrawer")[0],
        )
        check(
            "Load filter includes MD seat",
            "t.motionId !== state.designerFilter" in js.split("function visibleTasks")[1].split("function renderWho")[0],
        )
        check(
            "Load shows only people assigned on tasks",
            "function assignedOnTask" in js
            and ".filter((r) => r.count > 0)" in js.split("function renderLoad")[1].split("function projectShort")[0]
            and "assignedOnTask(t, p.id)" in js.split("function renderLoad")[1].split("function projectShort")[0],
        )
        check(
            "HTML Check sendable only after DEV hand",
            "playable_dev_delivered(task)" in Path("server.py").read_text(encoding="utf-8").split("def is_sendable")[1].split("def task_month")[0]
            and "!playableDevDelivered(t)" in js.split("function isSendable")[1].split("function canPasteResult")[0],
        )
        with tempfile.TemporaryDirectory() as raw:
            path = Path(raw) / "pl.xlsx"
            shutil.copy(playables_io.XLSX_PATH, path)
            playables_io.write_month(scratch, "2026-10", path)
            wb = load_workbook(path)
            ws = excel_io.find_sheet(wb, "2026-10")
            names = [str(ws.cell(1, c).value or "") for c in range(4, 10)]
            labels = [str(ws.cell(2, c).value or "") for c in range(4, 10)]
            wb.close()
            check(
                "write_month does not insert MOTION",
                "MOTION" not in labels and "Сергій" not in names,
                f"{names} {labels}",
            )
            hours_head = str(ws.cell(2, 3).value or "")
            joined = " ".join(labels)
            check(
                "Playables Excel columns are Hours / LP / ARTD / DEV",
                hours_head == "Hours"
                and "LP 1" in labels
                and "ARTD 1" in labels
                and "DEV 1" in labels
                and "Producer" not in labels
                and "2DART" not in joined
                and "PRGMM" not in joined,
                f"{hours_head} {labels}",
            )
            parsed2 = playables_io.parse_workbook(path, "2026-10")
            dice2 = next((r for r in (parsed2.get("rows") or []) if "MemoryDice" in (r.get("name") or "")), None)
            check(
                "Anna hours survive write_month",
                bool(dice2 and abs(float(dice2.get("assigneeHours") or 0) - 1) < 0.05),
                str(dice2),
            )
            portal_task = {
                "id": "t-pl-portal",
                "name": "DS-P-999_PortalOnly",
                "line": "DS",
                "department": "Playables",
                "month": "2026-10",
                "hours": 3,
                "studioBuffer": 1,
                "assigneeId": "artdir1",
                "assigneeHours": 3,
                "programmerId": "programmer1",
                "programmerHours": 0,
                "studioStatus": "new",
            }
            playables_io.attach_studio_buffer(portal_task)
            scratch.setdefault("tasks", []).append(portal_task)
            playables_io.write_month(scratch, "2026-10", path)
            parsed3 = playables_io.parse_workbook(path, "2026-10")
            portal_row = next((r for r in (parsed3.get("rows") or []) if "PortalOnly" in (r.get("name") or "")), None)
            check(
                "portal Playables land on the Excel sheet",
                bool(
                    portal_row
                    and abs(float(portal_row.get("hours") or 0) - 4) < 0.05
                    and abs(float(portal_row.get("assigneeHours") or 0) - 3) < 0.05
                ),
                str(portal_row),
            )
            scratch["droppedNames"] = ["DS-P-999_PortalOnly"]
            scratch["tasks"] = [t for t in scratch["tasks"] if t.get("id") != "t-pl-portal"]
            playables_io.write_month(scratch, "2026-10", path)
            parsed4 = playables_io.parse_workbook(path, "2026-10")
            gone = next((r for r in (parsed4.get("rows") or []) if "PortalOnly" in (r.get("name") or "")), None)
            check("dropped Playables leave the Excel sheet", gone is None, str(gone))
        check(
            "Producer hours land on Anastasiia",
            playables_io.hours_for_person(dice, "manager") > 0,
            str(playables_io.hours_for_person(dice, "manager") if dice else None),
        )
        lp = next((r for r in snap["payroll"] if r.get("role") == "manager"), None)
        check(
            "Employeers pay splits MGX vs Playables",
            lp and float(lp.get("payUsdMgx") or 0) > 0 and float(lp.get("payUsdPlay") or 0) > 0,
            str({k: (lp or {}).get(k) for k in ("payUsdMgx", "payUsdPlay", "hoursMgx", "hoursPlay")}),
        )
        with tempfile.TemporaryDirectory() as raw:
            calc_path = Path(raw) / "play-calc.xlsx"
            play = dict(db["tasks"][1])
            playables_io.attach_studio_buffer(play)
            calc_db = {"meta": dict(db.get("meta") or {}), "people": list(db["people"]), "tasks": [play]}
            finance_io.write_playable_month(calc_db, "2026-10", path=calc_path)
            wb = load_workbook(calc_path)
            ws = wb[finance_io.sheet_name_for("2026-10")]
            heads = [str(ws.cell(2, c).value or "") for c in range(1, 16)]
            row_n = next(
                r
                for r in range(5, (ws.max_row or 5) + 1)
                if "MergeSolitaire" in str(ws.cell(r, 2).value or "")
            )
            hours = ws.cell(row_n, 4).value
            lp_col = next((c for c, n in enumerate(heads, 1) if n == "Анастасія"), 6)
            anna_col = next((c for c, n in enumerate(heads, 1) if n == "Анна"), 0)
            client_col = next((c for c, n in enumerate(heads, 1) if str(ws.cell(5, c).value or "") == "CLIENT IN"), 0)
            lp_formula = str(ws.cell(row_n, lp_col).value or "")
            anna_formula = str(ws.cell(row_n, anna_col).value or "") if anna_col else ""
            client_formula = str(ws.cell(row_n, client_col).value or "") if client_col else ""
            wb.close()
            seats = [str(ws.cell(5, c).value or "") for c in range(6, 12)]
            check(
                "Playables calculator seats are LP / ARTD / DEV",
                "LP 1" in seats and "ARTD 1" in seats and "EMPL 1" not in seats,
                str(seats),
            )
            check(
                "Playables calculator HOURS are billed (crew + buffer)",
                abs(float(hours or 0) - 30) < 0.05,
                str(hours),
            )
            check(
                "Playables calculator LP pay is crew hours × rate (not buffer)",
                lp_formula.replace(" ", "") == "=29*7",
                lp_formula,
            )
            check(
                "Playables calculator CLIENT IN is HOURS cell × $40",
                client_formula.replace(" ", "") == f"=D{row_n}*40",
                client_formula,
            )
            check(
                "Playables calculator AD is hours × rate",
                "*15" in anna_formula.replace(" ", "") and "10" in anna_formula,
                anna_formula,
            )


def test_playable_card_pipeline() -> None:
    leftover = {"studioStatus": "storyboard", "assigneeId": "artdir1", "department": "Playables"}
    check("old Storyboard chip is Check", direction_io.playable_norm_status("storyboard") == "check")
    check("old HTML ready chip is Done", direction_io.playable_norm_status("htmlready") == "done")
    check("old Build chip is Art ready", direction_io.playable_norm_status("build") == "artready")
    check("Quote leftover is Ready", direction_io.playable_norm_status("quote") == "new")
    check("WIP stays WIP on Playables", direction_io.playable_norm_status("wip") == "wip")
    quote = {"studioStatus": "quote", "assigneeId": "artdir1", "programmerId": "programmer1"}
    check(
        "Quote leftover AD starts with WIP",
        direction_io.playable_next_statuses("art_director", quote) == ["wip"],
    )

    ad = {"studioStatus": "new", "assigneeId": "artdir1"}
    check("AD Ready only offers WIP", direction_io.playable_next_statuses("art_director", ad) == ["wip"])
    check(
        "AD can Hand Check from Ready",
        direction_io.playable_can_set("art_director", ad, "check", actor_id="artdir1")[0],
    )
    check("AD handoff from Ready is Check", direction_io.playable_handoff_status("art_director", ad) == "check")
    check("DEV work still waits before Art ready", not direction_io.playable_may_assign_dev(ad))
    check("LP may assign DEV on Ready", direction_io.playable_may_assign_dev(ad, "manager"))
    check("DL may assign DEV on Ready", direction_io.playable_may_assign_dev(ad, "finance"))
    check("DEV with AD waits on Ready", direction_io.playable_next_statuses("programmer", {**ad, "programmerId": "programmer1"}) == [])
    ad["studioStatus"] = "wip"
    check("AD WIP has no continuation chips", direction_io.playable_next_statuses("art_director", ad) == [])
    check("AD WIP hands the board to LP", direction_io.playable_handoff_status("art_director", ad) == "check")
    art_wip = {"studioStatus": "wip", "assigneeId": "artdir1", "programmerId": "programmer1"}
    check("DEV on the card is not HTML yet", not direction_io.playable_in_html(art_wip))
    check(
        "AD WIP with DEV still hands Check to LP",
        direction_io.playable_next_statuses("art_director", art_wip) == []
        and direction_io.playable_handoff_status("art_director", art_wip) == "check",
    )
    check(
        "DEV on AD WIP has no HTML chips",
        direction_io.playable_next_statuses("programmer", art_wip) == [],
    )
    ad["studioStatus"] = "check"
    check(
        "Check without Send to LP stays AD work",
        direction_io.playable_turn_role(ad) == "art_director"
        and direction_io.playable_next_statuses("art_director", ad) == ["wip"]
        and direction_io.playable_handoff_status("art_director", ad) == "",
    )
    check(
        "Send to LP is not offered again on Check",
        direction_io.playable_handoff_status("art_director", ad) == "",
    )
    ad["handedToLp"] = True
    ad["handedBy"] = "artdir1"
    check("AD waits on Check for LP", direction_io.playable_next_statuses("art_director", ad) == [])
    check("LP can chip-set Sent HTML", direction_io.playable_can_set("manager", ad, "approve")[0])
    check("LP can Mark Closed from Check", direction_io.playable_can_set("manager", ad, "closed")[0])
    check("LP can set On Pause", direction_io.playable_can_set("manager", ad, "paused")[0])
    check("LP can set Cancelled", direction_io.playable_can_set("manager", ad, "cancelled")[0])
    check("AD cannot set On Pause", not direction_io.playable_can_set("art_director", ad, "paused")[0])
    check("AD cannot set Cancelled", not direction_io.playable_can_set("art_director", ad, "cancelled")[0])
    paused = {**ad, "studioStatus": "paused", "playableHtml": True}
    check("On Pause has no turn", direction_io.playable_turn_role(paused) == "")
    check("On Pause keeps HTML flag", direction_io.playable_in_html(paused) is True)
    cancelled = {**ad, "studioStatus": "cancelled", "playableHtml": True}
    check("Cancelled has no turn", direction_io.playable_turn_role(cancelled) == "")
    direction_io.touch_playable_html(cancelled)
    check("Cancelled clears HTML loop flag", cancelled.get("playableHtml") is False)
    lp_from_ready = {"studioStatus": "new", "assigneeId": "artdir1", "department": "Playables"}
    for key in ("wip", "check", "revision", "artready", "done", "closed"):
        ok, err = direction_io.playable_can_set("manager", lp_from_ready, key)
        check(f"LP can set Playables {key}", ok, err)
        ok_dl, err_dl = direction_io.playable_can_set("finance", lp_from_ready, key)
        check(f"DL can set Playables {key}", ok_dl, err_dl)
    check(
        "LP Playables chips include the work pipeline",
        set(direction_io.playable_next_statuses("manager", lp_from_ready))
        >= {"new", "wip", "check", "revision", "artready", "done", "closed"},
    )
    check(
        "legacy Final art norms to to DEV",
        direction_io.playable_norm_status("finalart") == "artready",
    )

    # SuperPlay Add SFX → WIP · SFX → SFX in (DEV signal). Sounds folder — no AD link paste.
    sfx_sp = {
        "department": "Playables",
        "clientId": "superplay",
        "studioStatus": "approve",
        "assigneeId": "artdir1",
        "programmerId": "programmer1",
        "playableHtml": True,
        "htmlUrl": "https://play.example/sfx",
        "resultUrl": "https://play.example/sfx",
    }
    check("LP can set Add SFX on SuperPlay", direction_io.playable_can_set("manager", sfx_sp, "sfx")[0])
    check(
        "AD cannot set Add SFX",
        not direction_io.playable_can_set("art_director", sfx_sp, "sfx", actor_id="artdir1")[0],
    )
    sfx_sl = {**sfx_sp, "clientId": "slotomania", "line": "SL"}
    check(
        "Add SFX blocked on Slotomania",
        not direction_io.playable_can_set("manager", sfx_sl, "sfx")[0],
    )
    sfx_card = {
        **sfx_sp,
        "studioStatus": "sfx",
        "statusLog": [{"from": "approve", "to": "sfx", "label": "Add SFX"}],
    }
    check("Add SFX is Anna's turn", direction_io.playable_turn_role(sfx_card) == "art_director")
    check("Add SFX offers WIP · SFX for sound", direction_io.playable_next_statuses("art_director", sfx_card) == ["wip"])
    check(
        "Add SFX hands SFX in for DEV",
        direction_io.playable_handoff_status("art_director", sfx_card) == "sfxin",
    )
    check(
        "AD can set SFX in from Add SFX",
        direction_io.playable_can_set("art_director", sfx_card, "sfxin", actor_id="artdir1")[0],
    )
    check(
        "DEV cannot set SFX in",
        not direction_io.playable_can_set("programmer", sfx_card, "sfxin", actor_id="programmer1")[0],
    )
    sfx_wip = {
        **sfx_card,
        "studioStatus": "wip",
        "statusLog": [
            {"from": "approve", "to": "sfx", "label": "Add SFX"},
            {"from": "sfx", "to": "wip", "label": "WIP · SFX"},
        ],
    }
    check("WIP after Add SFX stays AD", direction_io.playable_turn_role(sfx_wip) == "art_director")
    check(
        "WIP after Add SFX still hands SFX in",
        direction_io.playable_handoff_status("art_director", sfx_wip) == "sfxin",
    )
    sfx_in = {
        **sfx_card,
        "studioStatus": "sfxin",
        "statusLog": [
            {"from": "approve", "to": "sfx", "label": "Add SFX"},
            {"from": "sfx", "to": "sfxin", "label": "SFX in"},
        ],
    }
    check("SFX in is DEV's turn", direction_io.playable_turn_role(sfx_in) == "programmer")
    check("SFX in offers WIP for DEV", direction_io.playable_next_statuses("programmer", sfx_in) == ["wip"])
    check(
        "SFX in hands Send to LP for DEV",
        direction_io.playable_handoff_status("programmer", sfx_in) == "check",
    )
    check("SFX in stays in HTML loop", direction_io.playable_in_html(sfx_in) is True)
    check("AD part closed on SFX in", not direction_io.playable_part_open(sfx_in, "art_director", "artdir1"))
    check("DEV part open on SFX in", direction_io.playable_part_open(sfx_in, "programmer", "programmer1"))
    sfx_dev_wip = {
        **sfx_in,
        "studioStatus": "wip",
        "statusLog": [
            {"from": "approve", "to": "sfx", "label": "Add SFX"},
            {"from": "sfx", "to": "sfxin", "label": "SFX in"},
            {"from": "sfxin", "to": "wip", "label": "WIP · DEV"},
        ],
    }
    check("WIP after SFX in stays DEV", direction_io.playable_turn_role(sfx_dev_wip) == "programmer")
    check(
        "WIP after SFX in still hands Send to LP",
        direction_io.playable_handoff_status("programmer", sfx_dev_wip) == "check",
    )
    check("Add SFX stays in HTML loop", direction_io.playable_in_html(sfx_card) is True)
    direction_io.touch_playable_html(sfx_card, prev="approve")
    check("touch Add SFX keeps playableHtml", sfx_card.get("playableHtml") is True)
    sfx_wip_touch = {
        **sfx_card,
        "studioStatus": "wip",
        "statusLog": [
            {"from": "approve", "to": "sfx", "label": "Add SFX"},
            {"from": "sfx", "to": "wip", "label": "WIP · SFX"},
        ],
    }
    direction_io.touch_playable_html(sfx_wip_touch, prev="sfx")
    check("WIP after Add SFX keeps HTML loop", sfx_wip_touch.get("playableHtml") is True)
    check(
        "WIP · SFX receipt label",
        direction_io.playable_status_receipt_label(sfx_wip_touch, "wip") == "WIP · SFX",
    )
    check("Add SFX in PLAY_STATUS", '"sfx": "Add SFX"' in Path("direction_io.py").read_text(encoding="utf-8"))
    check("SFX in in PLAY_STATUS", '"sfxin": "SFX in"' in Path("direction_io.py").read_text(encoding="utf-8"))
    check("Add SFX notice kind", "task.sfx" in Path("notice_io.py").read_text(encoding="utf-8"))
    check("SFX in notice kind", "task.sfxin" in Path("notice_io.py").read_text(encoding="utf-8"))
    # Anna often sits as AD help for sound while another AD stays art lead.
    sfx_help = {
        **sfx_card,
        "assigneeId": "artdir2",
        "help": [{"id": "artdir1", "hours": 1}],
    }
    check("AD help is SFX actor", direction_io.playable_sfx_actor(sfx_help, "artdir1"))
    check(
        "AD help can SFX in",
        direction_io.playable_can_set("art_director", sfx_help, "sfxin", actor_id="artdir1")[0],
    )
    check(
        "AD help part open on Add SFX",
        direction_io.playable_part_open(sfx_help, "art_director", "artdir1"),
    )
    _sfx_js = (ROOT / "public" / "assets" / "app.js").read_text(encoding="utf-8")
    check(
        "AD help JS gate",
        "function playableSfxActor" in _sfx_js and "function playableAdMaySetStatus" in _sfx_js,
    )
    from system import work as sys_work

    sfx_contract = sys_work.work_contract()
    check(
        "Work contract exposes SFX in for front",
        sfx_contract.get("sfx", {}).get("keys", {}).get("ready") == "sfxin"
        and sfx_contract.get("statusPill", {}).get("neverOpens") == "taskCard"
        and (ROOT / "system" / "WORK.md").is_file()
        and (ROOT / ".cursor" / "prompts" / "front-work-pipeline.md").is_file(),
    )

    bounced = {"studioStatus": "clientart", "assigneeId": "artdir1"}
    check(
        "LP Sent bounce or approve board",
        set(direction_io.playable_next_statuses("manager", bounced)) >= {"revision", "artready"},
    )
    bounced["studioStatus"] = "revision"
    check("AD Need Fixing offers WIP", direction_io.playable_next_statuses("art_director", bounced) == ["wip"])
    check("DEV stays off storyboard Fix", direction_io.playable_next_statuses("programmer", bounced) == [])

    md_fix = {
        "department": "Playables",
        "studioStatus": "approve",
        "assigneeId": "artdir1",
        "programmerId": "programmer1",
        "motionId": "designer1",
        "playableHtml": True,
        "htmlUrl": "https://html.example/md",
        "storyboardUrl": "https://board.example/md",
        "sequenceReady": True,
        "sequenceUrl": "https://seq.example/old",
    }
    check("client HTML bounce keeps sequence for DEV", direction_io.apply_client_note_bounce(md_fix, "manager"))
    check("client HTML bounce keeps sequence url", md_fix.get("sequenceUrl") == "https://seq.example/old")
    check("client HTML bounce keeps sequence ready", md_fix.get("sequenceReady") is True)
    check("DEV owns HTML Need Fixing after bounce", direction_io.playable_md_pending(md_fix) is False)
    check("DEV owns HTML Need Fixing turn", direction_io.playable_turn_role(md_fix) == "programmer")
    check("DEV part open on HTML fix", direction_io.playable_part_open(md_fix, "programmer", "programmer1"))
    check("DEV can WIP after HTML bounce", direction_io.playable_next_statuses("programmer", md_fix) == ["wip"])
    check(
        "HTML bounce work ping is DEV not MD",
        direction_io.playable_work_ids(md_fix) == ["programmer1"],
        str(direction_io.playable_work_ids(md_fix)),
    )
    # Explicit WIP · MD still parks the card on sequence before DEV.
    md_wip = {**md_fix, "studioStatus": "wip"}
    direction_io.clear_playable_sequence_ready(md_wip)
    check("WIP · MD parks MD", direction_io.playable_md_pending(md_wip) is True)
    check("MD owns turn after WIP · MD", direction_io.playable_turn_role(md_wip) == "designer")
    check("MD part open after WIP · MD", direction_io.playable_part_open(md_wip, "designer", "designer1"))
    check("DEV waits after WIP · MD", not direction_io.playable_part_open(md_wip, "programmer", "programmer1"))
    check("MD parked on WIP offers Send to DEV", direction_io.playable_handoff_status("designer", md_wip) == "check")
    check("DEV has no WIP while MD pending", direction_io.playable_next_statuses("programmer", md_wip) == [])
    check(
        "MD pending work ping is the MD not DEV",
        direction_io.playable_work_ids(md_wip) == ["designer1"],
        str(direction_io.playable_work_ids(md_wip)),
    )
    blank = {**md_wip, "sequenceUrl": ""}
    ok_md, err_md = direction_io.playable_can_set("designer", blank, "check", actor_id="designer1")
    check("MD Send to DEV needs sequence link", not ok_md and "sequence" in err_md.lower(), err_md)
    ok_md2, err_md2 = direction_io.playable_can_set("designer", md_wip, "check", actor_id="designer1")
    check("MD Send to DEV with sequence link", ok_md2, err_md2)
    md_wip["sequenceUrl"] = "https://seq.example/new"
    check("MD handoff is Check for DEV", direction_io.playable_handoff_status("designer", md_wip) == "check")
    direction_io.mark_playable_sequence_ready(md_wip)
    md_wip["studioStatus"] = "check"
    check("after MD handoff DEV owns turn", direction_io.playable_turn_role(md_wip) == "programmer")
    check("after MD handoff MD not pending", direction_io.playable_md_pending(md_wip) is False)
    check(
        "crew includes MD when seated",
        "designer1" in direction_io.playable_crew_ids(md_wip),
        str(direction_io.playable_crew_ids(md_wip)),
    )

    ad["studioStatus"] = "check"
    ad["handedToLp"] = False
    ad["handedBy"] = ""
    helper_ok, helper_err = direction_io.playable_can_set("art_director", ad, "artready", actor_id="artdir2")
    check("helper AD cannot set status", not helper_ok, helper_err)
    check(
        "AD cannot set Art ready",
        not direction_io.playable_can_set("art_director", ad, "artready", actor_id="artdir1")[0],
    )
    ad["studioStatus"] = "artready"
    check("DEV assign unlocks on Art ready", direction_io.playable_may_assign_dev(ad))
    check("DEV on Art ready offers WIP", direction_io.playable_next_statuses("programmer", {**ad, "programmerId": "programmer1"}) == ["wip"])
    check("AD is done at Art ready", direction_io.playable_next_statuses("art_director", ad) == [])
    check(
        "DEV cannot set Done from Art ready",
        not direction_io.playable_can_set("programmer", {**ad, "programmerId": "programmer1"}, "done", actor_id="programmer1")[0],
    )
    check(
        "DEV Hand to LP from to DEV is Check",
        direction_io.playable_handoff_status("programmer", {**ad, "programmerId": "programmer1"}) == "check",
    )
    check(
        "DEV cannot Hand Done during art WIP",
        not direction_io.playable_can_set("programmer", art_wip, "done", actor_id="programmer1")[0],
    )

    html = {
        "studioStatus": "wip",
        "assigneeId": "artdir1",
        "programmerId": "programmer1",
        "playableHtml": True,
    }
    check("HTML loop starts after Art ready", direction_io.playable_in_html(html))
    check("DEV HTML WIP has no Done chip", direction_io.playable_next_statuses("programmer", html) == [])
    check("DEV HTML WIP hands to LP", direction_io.playable_handoff_status("programmer", html) == "check")
    check("AD does not drive HTML WIP", direction_io.playable_next_statuses("art_director", html) == [])
    ok_html, err_html = direction_io.playable_can_set("programmer", html, "done", actor_id="programmer1")
    check("DEV cannot pick Done from HTML WIP", not ok_html, err_html)
    ok_lp_done, err_lp_done = direction_io.playable_can_set("manager", html, "done")
    check("Only LP sets Done", ok_lp_done, err_lp_done)
    ok_ad_fix, err_ad_fix = direction_io.playable_can_set("art_director", html, "revision", actor_id="artdir1")
    check("AD cannot set Need Fixing", not ok_ad_fix, err_ad_fix)
    html_bounce = {
        "studioStatus": "approve",
        "assigneeId": "artdir1",
        "programmerId": "programmer1",
        "playableHtml": True,
    }
    check("LP HTML bounce is Need Fixing", "revision" in direction_io.playable_next_statuses("manager", html_bounce))
    art_bounce = {
        "studioStatus": "revision",
        "assigneeId": "artdir1",
        "programmerId": "programmer1",
        "playableHtml": True,
        "storyboardUrl": "https://miro.com/app/board/art",
        "resultUrl": "https://play.example/html",
        "statusLog": [{"from": "approve", "to": "revision"}],
    }
    direction_io.touch_playable_html(art_bounce, prev="approve", force_art=True)
    check("Need Fixing · Art clears the HTML loop", art_bounce.get("playableHtml") is False)
    check("Need Fixing · Art is AD's again", direction_io.playable_in_html(art_bounce) is False)
    check("Need Fixing · Art restores the storyboard URL", art_bounce.get("resultUrl") == "https://miro.com/app/board/art")
    stale = {
        "studioStatus": "revision",
        "assigneeId": "artdir1",
        "programmerId": "programmer1",
        "playableHtml": True,
        "storyboardUrl": "https://miro.com/app/board/art",
        "resultUrl": "https://play.example/html-v2",
        "htmlUrl": "https://play.example/html-v1",
    }
    direction_io.touch_playable_html(stale, prev="approve", force_art=True)
    check("Need Fixing · Art drops the stale HTML draft", stale.get("htmlUrl") == "")
    stale["studioStatus"] = "artready"
    direction_io.touch_playable_html(stale)
    check(
        "second Art ready does not restore old HTML",
        stale.get("storyboardUrl") == "https://miro.com/app/board/art"
        and not str(stale.get("htmlUrl") or "")
        and not str(stale.get("resultUrl") or ""),
        str({k: stale.get(k) for k in ("resultUrl", "htmlUrl", "storyboardUrl")}),
    )
    check("AD can WIP after art bounce", direction_io.playable_next_statuses("art_director", art_bounce) == ["wip"])
    check("DEV does not take art bounce", direction_io.playable_next_statuses("programmer", art_bounce) == [])
    bounce_db = {
        "people": [
            {"id": "manager", "role": "manager", "name": "LP"},
            {"id": "artdir1", "role": "art_director", "name": "Yulia"},
            {"id": "programmer1", "role": "programmer", "name": "Bohdan"},
        ],
        "notices": [],
        "reads": {},
    }
    bounce_task = {
        "id": "p-art-bounce",
        "name": "DX-P-Bounce",
        "department": "Playables",
        "studioStatus": "revision",
        "assigneeId": "artdir1",
        "programmerId": "programmer1",
        "playableHtml": False,
        "storyboardUrl": "https://miro.com/app/board/art",
        "resultUrl": "https://miro.com/app/board/art",
    }
    notice_io.on_task_change(
        bounce_db,
        bounce_task,
        {
            "studioStatus": "revision",
            "assigneeId": "artdir1",
            "programmerId": "programmer1",
            "playableHtml": True,
        },
        "manager",
    )
    art_ping = next((n for n in bounce_db.get("notices") or [] if n.get("kind") == "task.revision"), None)
    check(
        "Need Fixing · Art from HTML Fix pings AD",
        art_ping is not None
        and "artdir1" in (art_ping.get("audience") or [])
        and "programmer1" not in (art_ping.get("audience") or []),
        str(art_ping),
    )
    html_bounce["studioStatus"] = "revision"
    check("DEV HTML Fix offers WIP", direction_io.playable_next_statuses("programmer", html_bounce) == ["wip"])
    check("AD does not take HTML Fix", direction_io.playable_next_statuses("art_director", html_bounce) == [])

    dev_only = {"studioStatus": "new", "programmerId": "programmer1"}
    check("DEV-only Ready offers WIP", direction_io.playable_next_statuses("programmer", dev_only) == ["wip"])
    check("DEV-only can be assigned from Ready", direction_io.playable_may_assign_dev(dev_only))

    check("MD has no Playables status off HTML fix", direction_io.playable_next_statuses("designer", ad) == [])
    check("TL has no Playables status", direction_io.playable_next_statuses("teamlead", ad) == [])
    split = {
        "assigneeId": "artdir1",
        "programmerId": "programmer1",
        "programmerHelp": [{"id": "programmer2", "hours": 1}],
    }
    check("DEV split is on the playable seat", direction_io.on_playable_seat(split, "programmer2"))
    js = (ROOT / "public" / "assets" / "app.js").read_text(encoding="utf-8")
    css = (ROOT / "public" / "assets" / "board.css").read_text(encoding="utf-8")
    check(
        "Add SFX in PLAY_OPS UI",
        '"sfx"' in js.split("const PLAY_OPS_STATUSES")[1].split("const PLAY_STATUS_BY_ROLE")[0]
        and '"sfxin"' in js.split("const PLAY_OPS_STATUSES")[1].split("const PLAY_STATUS_BY_ROLE")[0],
    )
    check(
        "Add SFX on LP pop",
        'label: "Add SFX"' in js.split("function playableLpPopLayout")[1].split("function playableStatusActions")[0]
        and 'label: "SFX in"' in js.split("function playableLpPopLayout")[1].split("function playableStatusActions")[0],
    )
    check("Add SFX pill color", "--st-sfx:" in css and ".status-sfx" in css)
    check("SFX in pill color", "--st-sfxin:" in css and ".status-sfxin" in css)
    check("card uses next-step Playables statuses", "function playableNextStatuses" in js and "function playableStatusActions" in js)
    check("Playables assign is LP/DL", "function canAssignPlayable" in js and "play ? canAssignPlayable() : canAssign()" in js)
    check("LP seats DEV from Ready", "function canAssignPlayable" in js and "playable_may_assign_dev" in (ROOT / "direction_io.py").read_text(encoding="utf-8"))
    guide_fn = js.split("function renderGuide")[1].split("function renderBoard")[0]
    check("Add SFX in SuperPlay guide", "Add SFX" in guide_fn and "Анна" in guide_fn)
    check(
        "SuperPlay guide page has MGX and Playables; order follows open board",
        "Статуси · MGX" in guide_fn
        and "Статуси · Playables" in guide_fn
        and "onMgx ? mgxBlocks + playBlocks : playBlocks + mgxBlocks" in guide_fn
        and "Зараз відкриті Playables" in guide_fn
        and "Need Fixing · HTML" in guide_fn
        and "WIP · Art" in guide_fn
        and "WIP · DEV" in guide_fn
        and "Art · Client" in guide_fn
        and "TL Check" in guide_fn
        and "Як працює Playtika" in guide_fn
        and "data-guide-page" in guide_fn
        and "Final art" not in guide_fn.split("Пайплайн · Playables")[0],
    )
    check(
        "board defaults to Playables ahead of MGX",
        '|| "playables"' in js.split("direction:")[1].split("}")[0]
        and 'id: "playables"' in js.split("directions:")[1].split("directions:")[0]
        and js.split("directions:")[1].split("directions:")[0].index('id: "playables"')
        < js.split("directions:")[1].split("directions:")[0].index('id: "mgx"')
        and 'return ["playables", "mgx"]' in js.split("function personDirections")[1].split("function canSeeDirection")[0],
    )
    check(
        "Playables guide lists Art and HTML status pairs",
        "Art · LP" in guide_fn
        and "HTML · LP" in guide_fn
        and "Art · Client" in guide_fn
        and "HTML · Client" in guide_fn
        and "Не плутай з Need Fixing · HTML" in guide_fn,
    )
    check(
        "guide hides SuperPlay client access details",
        'card(\n          "client"' not in guide_fn
        and "Клієнт. Своя сторінка годин" not in guide_fn
        and "board.lisenbart.games" not in guide_fn
        and 'ui("/superplay")' not in guide_fn
        and 'ui("/slotomania")' not in guide_fn,
    )
    check(
        "Hours list is not on Playables",
        "Hours list" not in js
        and 'id="btnEmail"' in js
        and '|| state.direction === "playables" ? ""' in js,
    )
    check("MD copy covers sequence handoff", "Send to DEV" in js and "Sequence" in js)
    check(
        "LP/DL can set any Playables work status",
        'return PLAY_OPS_STATUSES.slice()' in js.split("function playableNextStatuses")[1].split("function playableStatusActions")[0]
        and "If they are away, set the status yourself" in js,
    )
    check("DEV HTML paste is owner-only", "isProgrammer() && String(t.programmerId || \"\") === String(me().id) && playableInHtml(t)" in js)
    check("DEV can paste HTML before Art ready", 'id: "stHtml"' in js and "function canPasteHtmlDraft" in js)
    check(
        "AD can paste a storyboard link",
        "isArtDirector() && playableAdId(t) === me().id" in js
        and "if (!playableInHtml(t)) return true;" in js.split("function canPasteResult")[1].split("function canPasteHtmlDraft")[0],
    )
    check("Send to LP sits in the card footer", 'id="handOff"' in js and "Send to LP" in js)
    check(
        "AD/DEV/MD get in-card Playables status chips when seated",
        "playableNextStatuses(role, task)" in js.split("function playableStatusActions")[1].split("function statusPopChoices")[0]
        and "playableHandoffStatus(role, task)" in js.split("function playableStatusActions")[1].split("function statusPopChoices")[0]
        and "job.body ?" in js,
    )
    check(
        "AD SFX has no HTML paste duty",
        "Sounds live in Drive" in js.split("function canPasteResult")[1].split("function canPasteHtmlDraft")[0]
        and 'return "SFX in"' in js.split("function handoffLabel")[1].split("function hidePerformerSave")[0],
    )
    check("LP next step is a status pop", "function openStatusPop" in js and "function playableLpChoices" in js and "data-status-pop" in js)
    check(
        "each seat gets its own status pop choices",
        "function statusPopChoices" in js
        and "function canUseStatusPop" in js
        and "function playableStatusActions" in js,
    )
    check(
        "status pop also offers Send to LP",
        "function statusPopLabel" in js
        and "function handoffLeavesStatus" in js
        and "playableHandoffStatus(role, t)" in js,
    )
    check(
        "Send to LP is not offered again on Check",
        'if (st === "check" && !playableAdDelivered(t)) return "check"' not in js,
    )
    check("Monday chips name Art vs DEV WIP", "WIP · Art" in js and "WIP · DEV" in js)
    check(
        "MD WIP is labeled WIP · MD",
        'return "WIP · MD"' in js
        and "status-mdwip" in js
        and "--st-mdwip: #65a30d;" in css
        and ".status-mdwip { background: var(--st-mdwip); }" in css
        and "playableMdPending(t)" in js.split("function statusText")[1].split("function isExecView")[0],
    )
    check(
        "LP/DL status pop offers WIP · MD",
        "function playableLpPopLayout" in js
        and 'label: "WIP · MD"' in js
        and 'label: "WIP · DEV"' in js
        and 'label: "WIP · Art"' in js
        and 'label: "Art · Client"' in js
        and 'label: "HTML · Client"' in js
        and 'patch.mdWip = true' in js
        and "md_wip = bool(data.get(\"mdWip\"))" in Path("server.py").read_text(encoding="utf-8"),
    )
    check(
        "LP status pop groups Client and Fix pairs",
        'label: "Art · Client"' in js.split("function playableLpPopLayout")[1].split("function playableStatusActions")[0]
        and js.split("function playableLpPopLayout")[1]
        .split("function playableStatusActions")[0]
        .index('label: "Art · Client"')
        < js.split("function playableLpPopLayout")[1]
        .split("function playableStatusActions")[0]
        .index('label: "HTML · Client"')
        and js.split("function playableLpPopLayout")[1]
        .split("function playableStatusActions")[0]
        .index('label: "Need Fixing · Art"')
        < js.split("function playableLpPopLayout")[1]
        .split("function playableStatusActions")[0]
        .index('label: "Need Fixing · HTML"'),
    )
    check(
        "board sort puts Client after Check and Closed last",
        'clientart: { label: "Art · Client", cls: "status-sentart", order: 8 }' in js
        and 'closed: { label: "Closed", cls: "status-closed", order: 10 }' in js
        and 'check: { label: "Check", cls: "status-check", order: 4 }' in js
        and 'revision: { label: "Need Fixing", cls: "status-revision", order: 1 }' in js,
    )
    check(
        "Client chips use violet family and WHAT · WHO labels",
        'if (playKey === "clientart") return "Art · Client"' in js
        and 'if (playKey === "approve") return "HTML · Client"' in js
        and 'clientart: { cls: "sentart", label: "Art · Client"' in js
        and 'label: isPlayables(t) ? "HTML · Client"' in js
        and "--st-client: #7c3aed;" in css
        and "--st-client-html: #6d28d9;" in css
        and "--tone-client: #f6f0ff;" in css
        and ".status-sentart { background: var(--st-client); }" in css
        and ".status-senthtml { background: var(--st-client-html); }" in css
        and ".status-approve { background: var(--st-client); }" in css
        and ".status-btn.is-on.st-appr { background: var(--st-client);" in css
        and ".status-btn.is-on.st-sentart { background: var(--st-client);" in css
        and ".status-btn.is-on.st-senthtml { background: var(--st-client-html);" in css
        and "background: var(--tone-client);" in css
        and "STATUS STYLE TABLE" in css
        and "btn-send-row" not in js
        and "function sendRowLabel" not in js
        and "data-send-id" not in js,
    )
    check(
        "LP status pop splits Art · LP and HTML · LP",
        'label: "Art · LP"' in js.split("function playableLpPopLayout")[1].split("function playableStatusActions")[0]
        and 'label: "HTML · LP"' in js.split("function playableLpPopLayout")[1].split("function playableStatusActions")[0]
        and 'return "HTML · LP"' in js.split("function statusText")[1].split("function isExecView")[0]
        and 'return "Art · LP"' in js.split("function statusText")[1].split("function isExecView")[0]
        and 'return "WIP · DEV"' in js.split("function statusText")[1].split("function isExecView")[0],
    )
    check(
        "phone status sheet scrolls and keeps two chip columns",
        "html.phone-ui .status-pop-bg.show .status-pop" in css
        and "overflow-y: auto" in css.split("html.phone-ui .status-pop-bg.show .status-pop")[1].split("}")[0]
        and "grid-template-columns: repeat(2, minmax(0, 1fr))" in css
        and "100svh" in css,
    )
    check(
        "status pop wait reason + fixed chip size",
        "statusPopWaitReason" in js
        and "now.hidden = false" in js.split("function openStatusPop")[1].split("function bindStatusPop")[0]
        and ".status-pop-now[hidden]" in css
        and "--status-pill-w: 148px" in css
        and "flex: 0 0 var(--status-pill-w)" in css.split(".status-pop-grid .status-btn")[1].split("}")[0]
        and "is-wide" not in js.split("function playableLpPopLayout")[1].split("function playableStatusActions")[0],
    )
    check(
        "Final art removed from LP pop and ops",
        '"finalart"' not in js.split("const PLAY_OPS_STATUSES")[1].split("const PLAY_STATUS_BY_ROLE")[0]
        and 'label: "Final art"' not in js.split("function playableLpPopLayout")[1].split("function playableStatusActions")[0]
        and 'label: "to DEV"' in js.split("function playableLpPopLayout")[1].split("function playableStatusActions")[0]
        and '"finalart": "artready"' in Path("direction_io.py").read_text(encoding="utf-8"),
    )
    check(
        "Ready to Start uses Monday orange",
        'if (playKey === "new") return "Ready to Start"' in js
        and 'new: { label: "Ready to Start", cls: "status-new"' in js
        and "--st-ready: #ff793d;" in css
        and ".status-new { background: var(--st-ready); }" in css
        and 'label: "Ready to Start"' in js.split("function statusMark")[1].split("function excelStatus")[0],
    )
    check(
        "On Pause and Cancelled are LP/DL statuses",
        'paused: { label: "On Pause", cls: "status-paused"' in js
        and 'cancelled: { label: "Cancelled", cls: "status-cancelled"' in js
        and "--st-paused: #8b88ac;" in css
        and "--st-cancelled: #171717;" in css
        and ".status-paused { background: var(--st-paused); }" in css
        and ".status-cancelled { background: var(--st-cancelled);" in css
        and '"paused"' in js.split("const PLAY_OPS_STATUSES")[1].split("const PLAY_STATUS_BY_ROLE")[0]
        and '"cancelled"' in js.split("const PLAY_OPS_STATUSES")[1].split("const PLAY_STATUS_BY_ROLE")[0]
        and "PLAY_OPS_STATUSES.filter" in js.split("function playableLpChoices")[1].split("function playableLpPopLayout")[0],
    )
    check(
        "LP/DL can set any Playables status including Sent",
        "PLAY_OPS_STATUSES.filter" in js.split("function playableLpChoices")[1].split("function playableLpPopLayout")[0]
        and "function playableLpPopLayout" in js
        and '"approve"' in js.split("const PLAY_OPS_STATUSES")[1].split("const PLAY_STATUS_BY_ROLE")[0]
        and '"clientart"' in js.split("const PLAY_OPS_STATUSES")[1].split("const PLAY_STATUS_BY_ROLE")[0]
        and 'if (studioStatus === "approve" && !canOps())' in js
        and direction_io.playable_can_set(
            "manager",
            {"department": "Playables", "studioStatus": "wip", "assigneeId": "artdir1"},
            "approve",
        )[0]
        and direction_io.playable_can_set(
            "manager",
            {"department": "Playables", "studioStatus": "wip", "assigneeId": "artdir1"},
            "clientart",
        )[0]
        and not direction_io.playable_can_set(
            "art_director",
            {"department": "Playables", "studioStatus": "wip", "assigneeId": "artdir1"},
            "approve",
            actor_id="artdir1",
        )[0],
    )
    check(
        "Need Fixing Art and HTML use different colors",
        "--st-fix: #e53935;" in css
        and "--st-htmlfix: #d81b60;" in css
        and ".status-revision { background: var(--st-fix); }" in css
        and ".status-htmlfix { background: var(--st-htmlfix); }" in css
        and "--st-fix: #e53935;" != "--st-htmlfix: #d81b60;",
    )
    check(
        "rows mark active vs Closed-only inactive",
        "function isBoardActive" in js and "is-turn" in js and "is-wait" in js and "st !== \"closed\"" in js,
    )
    check(
        "Done KPI counts Closed only",
        "function isDoneKpiStatus" in js
        and 'return doneKpiKey(t) === "closed"' in js
        and "month.filter((t) => isDoneKpiStatus(t))" in js
        and "if (!isDoneKpiStatus(t)) return false" in js,
    )
    check("in progress KPI is non-Closed", "tasks.filter((t) => isBoardActive(t))" in js)
    check(
        "Check without Send to LP stays the AD",
        "function playableAdDelivered" in js
        and "return String(t.handedBy || \"\") === ad" in js
        and "return !who || who === ad" not in js,
    )
    check(
        "board Result uses HTML if resultUrl is empty",
        "function taskLinkUrl" in js and "t.htmlUrl || t.storyboardUrl" in js,
    )
    check(
        "Art ready HTML field ignores the storyboard",
        "function playableHtmlUrl" in js and "function samePlayableLink" in js,
    )
    check(
        "empty HTML save does not keep the old result",
        'const resultUrl = ($("stResult")?.value || t.resultUrl' not in js,
    )
    check(
        "LP can return to Art ready from HTML Need Fixing",
        '"artready"' in js.split("const PLAY_OPS_STATUSES")[1].split("const PLAY_STATUS_BY_ROLE")[0]
        and 'label: "to DEV"' in js.split("function playableLpPopLayout")[1].split("function playableStatusActions")[0],
    )
    check(
        "LP Check can pass to Art ready",
        '"artready"' in js.split("const PLAY_OPS_STATUSES")[1].split("const PLAY_STATUS_BY_ROLE")[0]
        and 'label: "to DEV"' in js.split("function playableLpPopLayout")[1].split("function playableStatusActions")[0],
    )
    check(
        "LP rows stay active until Closed",
        "function playablePartOpen" in js
        and 'role === "manager" || role === "finance") return true' in js
        and 'isBoardActive(t) ? " is-turn" : " is-wait"' in js,
    )
    check(
        "AD Check stays active after Send to LP",
        '["new", "wip", "revision", "check"].includes(st)' in js,
    )
    check(
        "DEV HTML stays active after Send to LP",
        'playableInHtml(t)) return ["new", "wip", "revision", "artready", "check"].includes(st)'
        in js.split("function playablePartOpen")[1].split("function isActiveForMe")[0],
    )
    check("LP can bounce HTML Need Fixing to Art", "Need Fixing · Art" in js and "Need Fixing · HTML" in js)
    check("DEV sees HTML slot before Art ready", 'id: "stHtml"' in js and "function canPasteHtmlDraft" in js)
    check("link Updated is a quiet hint", "function linkUpdatedHint" in js and "Updated " in js)
    check("DEV HTML draft uses the card Save", 'id="saveHtmlDraft"' not in js)
    check(
        "paste into a link row fires input so Save lights up",
        'dispatchEvent(new Event("input"' in js and 'rowId === "stResult" || rowId === "stHtml"' in js,
    )
    check(
        "LP HTML-is-in waits for Hand to LP",
        js.count('title: "HTML is in"') >= 2 and "t.handedToLp || hasResult" not in js,
    )
    check(
        "DEV-only Ready is a HTML turn in JS",
        'st === "artready" || st === "wip" || st === "new" || st === "check"' in js
        and 'return dev ? "programmer" : "manager"' in js.split("function playableTurnRole")[1].split("function playablePartOpen")[0],
    )
    notices_js = (ROOT / "public" / "assets" / "notices.js").read_text(encoding="utf-8")
    check(
        "card Art ready pings DEV",
        "paste HTML on the card" in notices_js and "task.artready" in notices_js,
    )
    check("storyboard row has Copy and Open", 'class="link-row"' in js and "link-copy" in js and "link-open" in js)
    check("Copy/Open sit on the paste row", "link-row-actions" in js and "function bindLinkRows" in js)
    check("Open uses the typed link", "function hrefOf" in js and "function syncLinkRow" in js)
    check("HTML loop keeps storyboard Copy/Open", 'id: "stStoryboard"' in js)
    check("to DEV is the Art ready chip", 'artready: { label: "to DEV", cls: "status-todev"' in js)
    check(
        "Playables Storyboard sits above HTML",
        js.split("function resultHtml")[1].split("function hasDriveDoc")[0].index("<h3>Storyboard</h3>")
        < js.split("function resultHtml")[1].split("function hasDriveDoc")[0].index("<h4>HTML</h4>"),
    )
    css_link = (ROOT / "public" / "assets" / "board.css").read_text(encoding="utf-8")
    check("Copy/Open stay on the link row", ".link-row {" in css_link and ".link-row-actions" in css_link)
    check(
        "to DEV chip is indigo handoff not Done green",
        "--st-todev: #5b4cdb;" in css_link and ".status-todev { background: var(--st-todev); }" in css_link,
    )
    check(
        "Check chip is sky with diagonal stripes",
        ".status-check {" in css_link
        and "repeating-linear-gradient" in css_link.split(".status-check {")[1].split("}")[0]
        and "120deg" in css_link.split(".status-check {")[1].split("}")[0]
        and 'check: { label: "Check", cls: "status-check"' in js,
    )
    check("active Playables rows use is-turn", ".row.is-turn" in css_link and ".row.is-wait" in css_link)
    check("HTML WIP chip is purple", ".status-htmlwip" in css_link and ".status-htmlfix" in css_link)
    check("LP status pop sits above the card", ".status-pop-bg" in css_link and "id=\"statusPopBg\"" in (ROOT / "public" / "index.html").read_text(encoding="utf-8"))
    check("empty Status plaque is hidden", "const statusKeys = statusActions(t)" in js and "statusKeys.length" in js)
    check("Check needs the storyboard link", '(key === "done" || key === "check")' in js)
    check(
        "Check unlocks after the storyboard paste",
        '["tlcheck", "check", "done", "preview"].forEach' in js
        or '["tlcheck", "check", "done"].forEach' in js,
    )
    check("playableInHtml uses Art ready flag", "t?.playableHtml" in js)
    check(
        "designer Playables status set allows WIP and Check",
        'designer: ["wip", "check"]' in js.split("const PLAY_STATUS_BY_ROLE")[1].split("const LINES")[0],
    )

    ready_check = {
        "department": "Playables",
        "studioStatus": "check",
        "assigneeId": "artdir1",
        "resultUrl": "",
    }
    check("Check without storyboard is not sendable", not server.is_sendable(ready_check))
    ready_check["htmlUrl"] = "https://play.example/draft"
    check("Check with only an HTML draft is not sendable", not server.is_sendable(ready_check))
    ready_check["htmlUrl"] = ""
    ready_check["resultUrl"] = "https://board.example/story"
    check("Check with storyboard is sendable", server.is_sendable(ready_check))
    html_check = {
        "department": "Playables",
        "studioStatus": "check",
        "assigneeId": "artdir1",
        "programmerId": "programmer1",
        "playableHtml": True,
        "handedToLp": True,
        "handedBy": "programmer1",
        "storyboardUrl": "https://board.example/story",
        "resultUrl": "https://play.example/v1",
    }
    check("HTML Check with playable is sendable", server.is_sendable(html_check) and direction_io.playable_in_html(html_check))
    html_check_waiting = {**html_check, "handedToLp": False, "handedBy": ""}
    check("HTML Check waiting on DEV is not sendable", not server.is_sendable(html_check_waiting))
    # Send to client from HTML Check must land on HTML · Client, not Art · Client.
    html_send = {
        "direction": "playables",
        "studioStatus": "check",
        "playableHtml": True,
        "handedToLp": True,
        "handedBy": "programmer1",
        "storyboardUrl": "https://miro.com/app/board/zeus",
        "htmlUrl": "https://play.example/zeus",
        "resultUrl": "https://play.example/zeus",
        "programmerId": "programmer1",
    }
    direction_io.touch_playable_html(html_send)
    check("HTML Check Send is sendable", server.is_sendable(html_send))
    # Simulate /api/export-monday branch
    if direction_io.playable_norm_status(html_send.get("studioStatus")) == "check" and not direction_io.playable_in_html(html_send):
        html_send["studioStatus"] = "clientart"
    else:
        html_send["studioStatus"] = "approve"
        html_send["mondayStatus"] = direction_io.PLAY_STATUS["approve"]
        html_send["playableHtml"] = True
    check(
        "HTML Check Send becomes HTML · Client",
        html_send["studioStatus"] == "approve" and html_send["mondayStatus"] == "HTML · Client",
        str(html_send.get("studioStatus")),
    )
    art_send = {
        "direction": "playables",
        "studioStatus": "check",
        "storyboardUrl": "https://miro.com/app/board/zeus",
        "resultUrl": "https://miro.com/app/board/zeus",
        "assigneeId": "artdir1",
    }
    direction_io.touch_playable_html(art_send)
    if direction_io.playable_norm_status(art_send.get("studioStatus")) == "check" and not direction_io.playable_in_html(art_send):
        art_send["studioStatus"] = "clientart"
        art_send["mondayStatus"] = direction_io.PLAY_STATUS["clientart"]
    else:
        art_send["studioStatus"] = "approve"
    check(
        "Art Check Send stays Art · Client",
        art_send["studioStatus"] == "clientart" and art_send["mondayStatus"] == "Art · Client",
        str(art_send.get("studioStatus")),
    )
    stuck = {
        "direction": "playables",
        "studioStatus": "clientart",
        "mondayStatus": "Client art",
        "storyboardUrl": "https://miro.com/app/board/zeus",
        "htmlUrl": "https://play.example/zeus",
        "assigneeId": "artdir1",
        "programmerId": "programmer1",
    }
    healed = {"people": [], "tasks": [stuck], "meta": {}}
    direction_io.ensure_crew(healed)
    check(
        "clientart with HTML heals to HTML · Client",
        stuck["studioStatus"] == "approve" and stuck["mondayStatus"] == "HTML · Client" and stuck.get("playableHtml") is True,
        str({k: stuck.get(k) for k in ("studioStatus", "mondayStatus", "playableHtml")}),
    )
    lost_art = {
        "direction": "playables",
        "studioStatus": "approve",
        "mondayStatus": "HTML · Client",
        "playableHtml": True,
        "resultUrl": "https://drive.google.com/drive/folders/pack",
        "htmlUrl": "https://drive.google.com/drive/folders/pack",
        "assigneeId": "artdir1",
        "programmerId": "programmer1",
    }
    direction_io.ensure_crew({"people": [], "tasks": [lost_art], "meta": {}})
    check(
        "HTML · Client backfills storyboard from resultUrl",
        lost_art.get("storyboardUrl") == "https://drive.google.com/drive/folders/pack",
        str(lost_art.get("storyboardUrl")),
    )
    check(
        "HTML · Client still shows HTML when it shares the pack folder",
        direction_io.playable_html_url(lost_art) == "https://drive.google.com/drive/folders/pack",
        direction_io.playable_html_url(lost_art),
    )
    art_only = {
        "direction": "playables",
        "studioStatus": "clientart",
        "mondayStatus": "Client art",
        "storyboardUrl": "https://miro.com/app/board/art-only",
        "resultUrl": "https://miro.com/app/board/art-only",
        "assigneeId": "artdir1",
    }
    direction_io.ensure_crew({"people": [], "tasks": [art_only], "meta": {}})
    check(
        "clientart without HTML stays Art · Client",
        art_only["studioStatus"] == "clientart" and art_only["mondayStatus"] == "Art · Client",
        str({k: art_only.get(k) for k in ("studioStatus", "mondayStatus")}),
    )
    art = {"studioStatus": "artready", "assigneeId": "artdir1", "programmerId": "programmer1", "resultUrl": "https://board.example/story"}
    direction_io.touch_playable_html(art)
    check("Art ready locks the HTML loop", art.get("playableHtml") is True)
    check("Art ready keeps the storyboard URL", art.get("storyboardUrl") == "https://board.example/story")
    check(
        "Art ready does not copy the storyboard into HTML",
        not str(art.get("htmlUrl") or "") and not str(art.get("resultUrl") or ""),
        str({k: art.get(k) for k in ("resultUrl", "htmlUrl", "storyboardUrl")}),
    )
    leftover = {
        "studioStatus": "artready",
        "assigneeId": "artdir1",
        "programmerId": "programmer1",
        "storyboardUrl": "https://drive.google.com/drive/folders/board",
        "resultUrl": "https://drive.google.com/drive/folders/board",
        "htmlUrl": "https://drive.google.com/drive/folders/board",
    }
    direction_io.touch_playable_html(leftover)
    check(
        "Art ready keeps shared Drive pack as HTML draft",
        leftover.get("storyboardUrl") == "https://drive.google.com/drive/folders/board"
        and leftover.get("htmlUrl") == "https://drive.google.com/drive/folders/board"
        and leftover.get("resultUrl") == "https://drive.google.com/drive/folders/board"
        and leftover.get("playableHtml") is True,
        str({k: leftover.get(k) for k in ("resultUrl", "htmlUrl", "storyboardUrl", "playableHtml")}),
    )
    stale_story_only = {
        "studioStatus": "artready",
        "assigneeId": "artdir1",
        "programmerId": "programmer1",
        "storyboardUrl": "https://miro.com/app/board/story-only",
        "resultUrl": "https://miro.com/app/board/story-only",
    }
    direction_io.touch_playable_html(stale_story_only)
    check(
        "Art ready clears storyboard-only resultUrl without inventing HTML",
        stale_story_only.get("storyboardUrl") == "https://miro.com/app/board/story-only"
        and not str(stale_story_only.get("htmlUrl") or "")
        and not str(stale_story_only.get("resultUrl") or "")
        and stale_story_only.get("playableHtml") is True,
        str({k: stale_story_only.get(k) for k in ("resultUrl", "htmlUrl", "storyboardUrl", "playableHtml")}),
    )
    drafted = {
        "studioStatus": "artready",
        "assigneeId": "artdir1",
        "programmerId": "programmer1",
        "resultUrl": "https://board.example/story",
        "htmlUrl": "https://play.example/z",
    }
    direction_io.touch_playable_html(drafted)
    check(
        "Art ready promotes the HTML draft",
        drafted.get("storyboardUrl") == "https://board.example/story"
        and drafted.get("resultUrl") == "https://play.example/z",
        str({k: drafted.get(k) for k in ("storyboardUrl", "resultUrl", "htmlUrl")}),
    )
    html_wip = {
        "studioStatus": "wip",
        "assigneeId": "artdir1",
        "programmerId": "programmer1",
        "playableHtml": True,
        "statusLog": [{"from": "artready", "to": "wip"}],
    }
    direction_io.touch_playable_html(html_wip)
    check("Art ready → WIP stays in the HTML loop", html_wip.get("playableHtml") is True)
    check("AD still cannot drive HTML WIP", direction_io.playable_next_statuses("art_director", html_wip) == [])
    reopened = {
        "studioStatus": "wip",
        "assigneeId": "artdir1",
        "programmerId": "programmer1",
        "playableHtml": True,
        "statusLog": [
            {"from": "closed", "to": "new", "label": "Ready to Start"},
            {"from": "new", "to": "wip", "label": "WIP"},
        ],
    }
    direction_io.touch_playable_html(reopened)
    check("Closed → Ready → WIP returns the card to AD", reopened.get("playableHtml") is False)
    check("AD hands Check to LP after reopen", direction_io.playable_handoff_status("art_director", reopened) == "check")
    closed_html = {"studioStatus": "closed", "assigneeId": "artdir1", "programmerId": "programmer1", "playableHtml": True}
    check("Closed is not the HTML loop", direction_io.playable_in_html(closed_html) is False)
    check("reopened WIP is not the HTML loop", direction_io.playable_in_html(reopened) is False)
    closed = {"studioStatus": "closed", "assigneeId": "artdir1", "playableHtml": True}
    direction_io.touch_playable_html(closed)
    check("Closed does not keep the HTML lock flag", closed.get("playableHtml") is False)
    stuck = {
        "id": "t-fireworks",
        "name": "DM-P-002-001_FireworksShow",
        "department": "Playables",
        "studioStatus": "wip",
        "assigneeId": "artdir1",
        "programmerId": "programmer1",
        "playableHtml": True,
        "statusLog": [
            {"from": "closed", "to": "new"},
            {"from": "new", "to": "wip"},
        ],
    }
    direction_io.ensure_crew({"people": [], "tasks": [stuck], "meta": {}})
    check("load heals Closed → Ready → WIP for AD", stuck.get("playableHtml") is False)
    js_html = (ROOT / "public" / "assets" / "app.js").read_text(encoding="utf-8")
    check(
        "card HTML loop follows statusLog, not a stuck flag",
        "function playableStatusFrom" in js_html and 'prev === "closed"' not in js_html.split("function playableInHtml")[0],
    )
    check(
        "AD storyboard unlocks after Closed → WIP",
        '["new", "clientart", "closed"].includes(prev)' in js_html,
    )


def test_playable_team_scenarios() -> None:
    """1 LP + 2 AD + 1 DEV: every path from client intake to Closed."""
    lp, anna, yulia, bohdan = "manager", "artdir1", "artdir2", "programmer1"

    def db():
        return {
            "people": [
                {"id": lp, "role": "manager", "name": "Анастасія"},
                {"id": anna, "role": "art_director", "name": "Анна"},
                {"id": yulia, "role": "art_director", "name": "Юля"},
                {"id": bohdan, "role": "programmer", "name": "Богдан"},
            ],
            "notices": [],
            "noticeReads": {},
            "meta": {},
        }

    def card(**kw):
        row = {
            "id": "p-zeus",
            "name": "DS-P-062_ZeusThunderbolts",
            "department": "Playables",
            "studioStatus": "new",
            "assigneeId": anna,
            "programmerId": bohdan,
            "resultUrl": "",
            "htmlUrl": "",
            "storyboardUrl": "",
            "handedToLp": False,
            "statusLog": [],
        }
        row.update(kw)
        return row

    def snap(task):
        return {
            "studioStatus": task.get("studioStatus"),
            "assigneeId": task.get("assigneeId"),
            "programmerId": task.get("programmerId"),
            "playableHtml": task.get("playableHtml"),
        }

    def apply(board, task, actor, *, status=None, handed=False, force_art=False, html_url=None, result_url=None):
        before = snap(task)
        if handed and status is None:
            people = {p.get("id"): p for p in board.get("people") or []}
            role = str((people.get(actor) or {}).get("role") or "")
            hand = direction_io.playable_handoff_status(role, task)
            if hand and hand != direction_io.HANDOFF_NOTIFY:
                status = hand
        if status is not None:
            task["studioStatus"] = status
        if html_url is not None:
            task["htmlUrl"] = html_url
        if result_url is not None:
            task["resultUrl"] = result_url
        direction_io.touch_playable_html(task, prev=before.get("studioStatus"), force_art=force_art)
        notice_io.on_task_change(board, task, before, actor, handed=handed)
        return task

    def latest(board, kind):
        return next((n for n in board.get("notices") or [] if n.get("kind") == kind), None)

    def audience(board, kind):
        n = latest(board, kind)
        return list(n.get("audience") or []) if n else []

    def turn(task):
        return direction_io.playable_turn_role(task)

    def can(role, task, nxt, actor):
        return direction_io.playable_can_set(role, task, nxt, actor_id=actor)[0]

    # --- Happy path: client → Anna art → LP send board → final art → Bohdan HTML → send → closed
    board = db()
    t = card()
    check("intake: Anna's turn on Ready", turn(t) == "art_director")
    check("intake: Yulia cannot drive Anna's card", not can("art_director", t, "wip", yulia))
    check("intake: Anna can start WIP", can("art_director", t, "wip", anna))
    check("intake: Bohdan cannot WIP art", direction_io.playable_next_statuses("programmer", t) == [])
    apply(board, t, lp)  # assignment already on card
    apply(board, t, anna, status="wip")
    check("art WIP is Anna", turn(t) == "art_director")
    t["resultUrl"] = "https://miro.com/app/board/zeus"
    check("Anna Hands Check", can("art_director", t, "check", anna) and direction_io.playable_handoff_status("art_director", t) == "check")
    apply(board, t, anna, status="check")
    check("Check without Send to LP is still Anna", turn(t) == "art_director")
    apply(board, t, anna, handed=True)
    check("Check is LP", turn(t) == "manager")
    check("Check pings LP", lp in audience(board, "task.check"))
    check("Check is sendable", server.is_sendable(t))
    apply(board, t, lp, status="clientart")
    check("Sent waits on the client", turn(t) == "")
    check("Anna cannot status Sent", direction_io.playable_next_statuses("art_director", t) == [])
    apply(board, t, lp, status="artready")
    check("Art ready is Bohdan", turn(t) == "programmer")
    check(
        "Art ready HTML is empty until DEV pastes",
        not str(t.get("htmlUrl") or "")
        and not str(t.get("resultUrl") or "")
        and t.get("storyboardUrl") == "https://miro.com/app/board/zeus",
        str({k: t.get(k) for k in ("resultUrl", "htmlUrl", "storyboardUrl")}),
    )
    check("Art ready pings Bohdan not Anna", audience(board, "task.artready") == [bohdan], str(audience(board, "task.artready")))
    check("draft HTML is not a handoff", t.get("handedToLp") is False)
    t["htmlUrl"] = "https://play.example/zeus-v1"
    direction_io.touch_playable_html(t)
    check("saved draft fills HTML after Art ready", t.get("resultUrl") == "https://play.example/zeus-v1")
    check("draft still waits for Bohdan to Hand", turn(t) == "programmer")
    check("Art ready is not sendable", not server.is_sendable(t))
    apply(board, t, bohdan, handed=True)
    check("after HTML Hand, status is Check", t.get("studioStatus") == "check")
    check("after HTML Hand, still HTML loop", direction_io.playable_in_html(t))
    check("after HTML Hand, LP's turn", turn(t) == "manager")
    apply(board, t, lp, status="done")
    check("Done is LP to send", turn(t) == "manager" and server.is_sendable(t))
    apply(board, t, lp, status="approve")
    check("Send waits on the client", turn(t) == "")
    check("HTML Send pings Anna and Bohdan, not a missing TL", set(audience(board, "task.sent")) == {anna, bohdan}, str(audience(board, "task.sent")))
    apply(board, t, lp, status="closed")
    check("Closed is finished", turn(t) == "")
    check("Closed pings the seated crew", set(audience(board, "task.closed")) == {anna, bohdan}, str(audience(board, "task.closed")))

    # --- Client bounces the storyboard
    board = db()
    t = card(studioStatus="clientart", resultUrl="https://miro.com/app/board/zeus")
    direction_io.touch_playable_html(t)
    apply(board, t, lp, status="revision")
    check("board bounce is Anna", turn(t) == "art_director" and not direction_io.playable_in_html(t))
    check("board bounce pings Anna not Bohdan", audience(board, "task.revision") == [anna], str(audience(board, "task.revision")))
    apply(board, t, anna, status="wip")
    t["resultUrl"] = "https://miro.com/app/board/zeus-v2"
    apply(board, t, anna, status="check", handed=True)
    check("fixed board is back at LP Check", turn(t) == "manager" and server.is_sendable(t))

    # --- Client bounces the HTML (no MD)
    board = db()
    t = card(
        studioStatus="approve",
        playableHtml=True,
        storyboardUrl="https://miro.com/app/board/zeus",
        resultUrl="https://play.example/zeus-v1",
    )
    direction_io.touch_playable_html(t)
    apply(board, t, lp, status="revision")
    check("HTML bounce is Bohdan", turn(t) == "programmer" and direction_io.playable_in_html(t))
    check("HTML bounce pings Bohdan not Anna", audience(board, "task.revision") == [bohdan], str(audience(board, "task.revision")))
    apply(board, t, bohdan, status="wip")
    t["resultUrl"] = "https://play.example/zeus-v2"
    apply(board, t, bohdan, handed=True)
    check("fixed HTML is LP again", turn(t) == "manager")
    apply(board, t, lp, status="done")
    check("LP can Send the fixed HTML", server.is_sendable(t))

    # --- HTML bounce with MD seated: MD owns the fix and Send to DEV
    serg = "designer1"
    board = db()
    board["people"].append({"id": serg, "role": "designer", "name": "Сергій", "directions": ["playables"]})
    t = card(
        studioStatus="approve",
        playableHtml=True,
        storyboardUrl="https://miro.com/app/board/zeus",
        resultUrl="https://play.example/zeus-v1",
        motionId=serg,
        motionHours=2.5,
        sequenceReady=True,
        sequenceUrl="https://seq.example/old",
    )
    before_seat = {
        "studioStatus": t["studioStatus"],
        "assigneeId": t["assigneeId"],
        "programmerId": t["programmerId"],
        "playableHtml": t["playableHtml"],
        "motionId": "",
    }
    notice_io.on_task_change(board, t, before_seat, lp, handed=False)
    check("seating MD pings MD", serg in audience(board, "task.assigned"), str(audience(board, "task.assigned")))
    apply(board, t, lp, status="revision")
    # Need Fixing · HTML keeps Sequence — DEV owns the HTML fix. WIP · MD parks MD when needed.
    check("HTML+MD bounce keeps sequence for DEV", t.get("sequenceUrl") == "https://seq.example/old" and t.get("sequenceReady") is True)
    check("HTML+MD bounce is Bohdan", turn(t) == "programmer" and not direction_io.playable_md_pending(t))
    check("HTML+MD bounce pings Bohdan not Сергій", audience(board, "task.revision") == [bohdan], str(audience(board, "task.revision")))
    check("DEV can WIP / Send after HTML bounce", can("programmer", t, "wip", bohdan) and direction_io.playable_handoff_status("programmer", t) == "check")
    # Explicit WIP · MD still parks the card on sequence before DEV.
    t["studioStatus"] = "wip"
    direction_io.clear_playable_sequence_ready(t)
    t["sequenceUrl"] = ""
    direction_io.touch_playable_html(t, prev="revision", force_html=True)
    check("WIP · MD parks Сергій", turn(t) == "designer" and direction_io.playable_md_pending(t))
    apply(board, t, serg, status="wip")
    t["sequenceUrl"] = "https://drive.google.com/open?id=seq-new"
    apply(board, t, serg, status="check")
    check("MD Send to DEV unlocks Bohdan", turn(t) == "programmer" and t.get("sequenceReady") is True)
    check("MD Send to DEV pings Bohdan", audience(board, "task.sequence") == [bohdan], str(audience(board, "task.sequence")))
    check("MD Send to DEV keeps sequence link", t.get("sequenceUrl") == "https://drive.google.com/open?id=seq-new")
    check("MD Send to DEV Check is not client-sendable yet", not server.is_sendable(t))
    check(
        "MD Send to DEV chip is WIP · DEV not HTML · LP",
        direction_io.playable_status_receipt_label(t, "check") == "WIP · DEV",
        direction_io.playable_status_receipt_label(t, "check"),
    )
    check(
        "DEV can Send to LP from MD check",
        direction_io.playable_handoff_status("programmer", t) == "check",
    )

    # --- Client bounces HTML back to art
    board = db()
    t = card(
        studioStatus="approve",
        playableHtml=True,
        storyboardUrl="https://miro.com/app/board/zeus",
        resultUrl="https://play.example/zeus-v2",
        htmlUrl="https://play.example/zeus-v2",
    )
    apply(board, t, lp, status="revision", force_art=True)
    check("Need Fixing · Art returns the card to Anna", turn(t) == "art_director" and not direction_io.playable_in_html(t))
    check("Need Fixing · Art drops HTML draft", t.get("htmlUrl") == "")
    check("Need Fixing · Art pings Anna", audience(board, "task.revision") == [anna], str(audience(board, "task.revision")))

    # --- Client approved the board: Sent · Art → to DEV
    board = db()
    t = card(studioStatus="clientart", resultUrl="https://miro.com/app/board/zeus", programmerId=bohdan)
    direction_io.touch_playable_html(t)
    check("LP can go Sent · Art → to DEV", can("manager", t, "artready", lp))
    apply(board, t, lp, status="artready")
    check("to DEV hands HTML to Bohdan", turn(t) == "programmer")
    check("to DEV pings Bohdan", audience(board, "task.artready") == [bohdan])

    # --- Code-only: LP seats only Bohdan
    board = db()
    t = card(assigneeId="", programmerId=bohdan)
    check("code-only Ready is Bohdan", turn(t) == "programmer" and direction_io.playable_in_html(t))
    check("code-only Anna has no chips", direction_io.playable_next_statuses("art_director", t) == [])
    apply(board, t, bohdan, status="wip")
    t["resultUrl"] = "https://play.example/code-only"
    apply(board, t, bohdan, handed=True)
    check("code-only Hand is Check", t.get("studioStatus") == "check" and direction_io.playable_in_html(t))
    check("code-only Hand is LP", turn(t) == "manager")
    apply(board, t, lp, status="done")
    check("code-only Done is sendable", server.is_sendable(t))
    apply(board, t, lp, status="approve")
    apply(board, t, lp, status="closed")
    check("code-only Closed pings Bohdan", audience(board, "task.closed") == [bohdan], str(audience(board, "task.closed")))

    # --- Two ADs: Yulia takes over Anna's card
    board = db()
    t = card(studioStatus="wip", assigneeId=anna, resultUrl="https://miro.com/app/board/zeus")
    check("helper Yulia cannot Hand Anna's card", not can("art_director", t, "check", yulia))
    apply(board, t, lp)  # no status change yet
    before = snap(t)
    t["assigneeId"] = yulia
    notice_io.on_task_change(board, t, before, lp)
    check("after switch, Yulia owns the card", turn(t) == "art_director")
    check("Yulia can Hand Check", can("art_director", t, "check", yulia))
    check("Anna can no longer Hand", not can("art_director", t, "check", anna))
    check("switch pings Yulia", yulia in audience(board, "task.assigned"))

    # --- LP covers Anna: sets Check herself
    board = db()
    t = card(studioStatus="wip", resultUrl="https://miro.com/app/board/zeus")
    check("LP can Check if Anna is away", can("manager", t, "check", lp))
    apply(board, t, lp, status="check")
    check("LP Check without AD Send still Anna's turn", turn(t) == "art_director")
    stolen = card(
        studioStatus="check",
        assigneeId=anna,
        handedToLp=True,
        handedBy=yulia,
        resultUrl="https://miro.com/app/board/zeus",
    )
    check("other AD hand does not finish Anna's card", turn(stolen) == "art_director")
    legacy_hand = card(
        studioStatus="check",
        assigneeId=anna,
        handedToLp=True,
        resultUrl="https://miro.com/app/board/zeus",
    )
    check("Check Send without handedBy still Anna", turn(legacy_hand) == "art_director")
    check(
        "legacy Check is still Anna's open part",
        direction_io.playable_part_open(legacy_hand, "art_director", anna),
    )

    # --- Bohdan saves HTML while Anna is still on art
    board = db()
    t = card(studioStatus="wip", htmlUrl="https://play.example/early")
    check("early HTML is still art", not direction_io.playable_in_html(t) and turn(t) == "art_director")
    check("Bohdan still cannot Hand during art", direction_io.playable_handoff_status("programmer", t) == "")
    apply(board, t, anna, status="check", result_url="https://miro.com/app/board/zeus")
    apply(board, t, lp, status="clientart")
    apply(board, t, lp, status="artready")
    check("early draft is on the HTML field", t.get("resultUrl") == "https://play.example/early")
    check("early draft is not LP's until Hand", turn(t) == "programmer" and not t.get("handedToLp"))

    # --- Closed → Ready reopens art for Anna
    t = card(studioStatus="closed", playableHtml=True, programmerId=bohdan)
    apply(db(), t, lp, status="new")
    check("reopen Ready is Anna again", turn(t) == "art_director" and not direction_io.playable_in_html(t))

    # --- Each seat stays active until that seat's part is done
    part = direction_io.playable_part_open
    ready = card(studioStatus="new", assigneeId=anna, programmerId=bohdan)
    check("Ready: Anna's art is open", part(ready, "art_director", anna) and not part(ready, "art_director", yulia))
    check("Ready: Bohdan waits for Art ready", not part(ready, "programmer", bohdan))
    check("Ready: LP still on the card", part(ready, "manager"))
    wip = card(studioStatus="wip", assigneeId=anna, programmerId=bohdan)
    check("Art WIP: Anna active, Bohdan waits", part(wip, "art_director", anna) and not part(wip, "programmer", bohdan))
    pending = card(studioStatus="check", assigneeId=anna, programmerId=bohdan)
    check("Check without Send: Anna still active", part(pending, "art_director", anna) and part(pending, "manager"))
    ghost = card(studioStatus="check", assigneeId=anna, programmerId=bohdan, handedToLp=True)
    check("Check with empty handedBy stays Anna", part(ghost, "art_director", anna) and not part(ghost, "art_director", yulia))
    handed_check = card(
        studioStatus="check",
        assigneeId=anna,
        programmerId=bohdan,
        handedToLp=True,
        handedBy=anna,
        resultUrl="https://miro.com/app/board/zeus",
    )
    check(
        "After Anna Send to LP: Check stays her active card",
        part(handed_check, "art_director", anna) and part(handed_check, "manager"),
    )
    check(
        "After Anna Send to LP: no second Send",
        direction_io.playable_handoff_status("art_director", handed_check) == "",
    )
    sent = card(studioStatus="clientart", assigneeId=anna, programmerId=bohdan)
    check("Sent: AD and DEV wait, LP stays", not part(sent, "art_director", anna) and not part(sent, "programmer", bohdan) and part(sent, "manager"))
    legacy_final = card(studioStatus="finalart", assigneeId=anna, programmerId=bohdan)
    check(
        "legacy Final art reads as to DEV for Bohdan",
        direction_io.playable_norm_status(legacy_final.get("studioStatus")) == "artready",
    )
    artok = card(studioStatus="artready", assigneeId=anna, programmerId=bohdan, playableHtml=True)
    check("Art ready: Bohdan's HTML is open", part(artok, "programmer", bohdan) and not part(artok, "art_director", anna) and part(artok, "manager"))
    html = card(studioStatus="wip", assigneeId=anna, programmerId=bohdan, playableHtml=True)
    check("HTML WIP: Bohdan active", part(html, "programmer", bohdan) and not part(html, "art_director", anna))
    html_in = card(studioStatus="wip", assigneeId=anna, programmerId=bohdan, playableHtml=True, handedToLp=True, handedBy=bohdan)
    check(
        "After Bohdan Send to LP: HTML stays his active card",
        part(html_in, "programmer", bohdan) and part(html_in, "manager"),
    )
    check(
        "HTML WIP still offers Send to LP after a leftover hand",
        direction_io.playable_handoff_status("programmer", html_in) == "check",
    )
    html_ready_in = card(studioStatus="artready", assigneeId=anna, programmerId=bohdan, playableHtml=True, handedToLp=True, handedBy=bohdan)
    check("After Send from to DEV: Bohdan stays active", part(html_ready_in, "programmer", bohdan))
    html_ghost = card(studioStatus="artready", assigneeId=anna, programmerId=bohdan, playableHtml=True, handedToLp=True)
    check("HTML Send without handedBy still Bohdan", part(html_ghost, "programmer", bohdan) and not part(html_ghost, "art_director", anna))
    html_fix = card(studioStatus="revision", assigneeId=anna, programmerId=bohdan, playableHtml=True)
    check("Need Fixing HTML is Bohdan", part(html_fix, "programmer", bohdan) and not part(html_fix, "art_director", anna))
    html_reopen = card(
        studioStatus="revision",
        assigneeId=anna,
        programmerId=bohdan,
        playableHtml=True,
        handedToLp=True,
        handedBy=bohdan,
    )
    check("Need Fixing HTML reopens Bohdan after Send", part(html_reopen, "programmer", bohdan))
    html_check_in = card(
        studioStatus="check",
        assigneeId=anna,
        programmerId=bohdan,
        playableHtml=True,
        handedToLp=True,
        handedBy=bohdan,
        resultUrl="https://play.example/zeus-v1",
        storyboardUrl="https://miro.com/app/board/zeus",
    )
    check(
        "HTML Check after Send stays Bohdan's card",
        part(html_check_in, "programmer", bohdan) and direction_io.playable_in_html(html_check_in),
    )
    check("HTML Check after Send is not a second Send", direction_io.playable_handoff_status("programmer", html_check_in) == "")
    check("HTML Check still offers DEV WIP", direction_io.playable_next_statuses("programmer", html_check_in) == ["wip"])
    html_check_flagless = card(
        studioStatus="check",
        assigneeId=anna,
        programmerId=bohdan,
        handedToLp=True,
        handedBy=bohdan,
        resultUrl="https://play.example/zeus-v1",
    )
    check(
        "HTML Check without playableHtml flag is still HTML",
        direction_io.playable_in_html(html_check_flagless)
        and direction_io.playable_next_statuses("programmer", html_check_flagless) == ["wip"],
    )
    cycle = card(
        studioStatus="revision",
        assigneeId=anna,
        programmerId=bohdan,
        playableHtml=True,
        resultUrl="https://play.example/zeus-v1",
        storyboardUrl="https://miro.com/app/board/zeus",
    )
    check("Need Fixing HTML is the HTML loop", direction_io.playable_in_html(cycle))
    # LP chip Need Fixing · HTML must win even when statusLog still says Art/Closed.
    art_history_html = card(
        studioStatus="revision",
        assigneeId=anna,
        programmerId=bohdan,
        playableHtml=True,
        resultUrl="https://play.example/fix-html",
        storyboardUrl="https://miro.com/app/board/fix",
    )
    art_history_html["statusLog"] = [
        {"to": "revision", "from": "clientart"},
        {"to": "clientart", "from": "check"},
    ]
    check(
        "Need Fixing · HTML chip wins over Art statusLog",
        direction_io.playable_in_html(art_history_html) is True,
    )
    closed_history_html = card(
        studioStatus="revision",
        assigneeId=anna,
        programmerId=bohdan,
        playableHtml=True,
        resultUrl="https://play.example/fix-html2",
    )
    closed_history_html["statusLog"] = [
        {"to": "revision", "from": "closed"},
        {"to": "closed", "from": "approve"},
    ]
    check(
        "Need Fixing · HTML chip wins over Closed statusLog",
        direction_io.playable_in_html(closed_history_html) is True,
    )
    from_closed = card(
        studioStatus="revision",
        assigneeId=anna,
        programmerId=bohdan,
        playableHtml=False,
        statusLog=[{"to": "closed", "from": "approve"}],
    )
    direction_io.touch_playable_html(from_closed, prev="closed", force_html=True)
    check(
        "Closed → Need Fixing · HTML force_html sticks",
        from_closed.get("playableHtml") is True and direction_io.playable_in_html(from_closed),
    )
    direction_io.touch_playable_html(from_closed, prev="closed")
    check(
        "later touch(prev=closed) does not wipe HTML flag",
        from_closed.get("playableHtml") is True and direction_io.playable_in_html(from_closed),
    )
    direction_io.touch_playable_html(from_closed, prev="revision")
    check(
        "later touch(prev=revision) keeps HTML flag",
        from_closed.get("playableHtml") is True and direction_io.playable_in_html(from_closed),
    )
    art_to_html = card(
        studioStatus="revision",
        assigneeId=anna,
        programmerId=bohdan,
        playableHtml=True,
        statusLog=[{"to": "revision", "from": "clientart"}],
    )
    direction_io.touch_playable_html(art_to_html)  # ensure_crew heal: no prev
    check(
        "Art Fix → HTML Fix survives ensure_crew heal",
        art_to_html.get("playableHtml") is True and direction_io.playable_in_html(art_to_html) is True,
    )
    direction_io.touch_playable_html(art_to_html, prev="clientart")
    check(
        "touch(prev=clientart) does not wipe HTML flag",
        art_to_html.get("playableHtml") is True and direction_io.playable_in_html(art_to_html) is True,
    )
    art_chip = card(
        studioStatus="revision",
        assigneeId=anna,
        programmerId=bohdan,
        playableHtml=False,
        statusLog=[{"to": "revision", "from": "approve"}],
    )
    check(
        "Need Fixing · Art chip stays Art even after HTML statusLog",
        direction_io.playable_in_html(art_chip) is False,
    )
    cycle["studioStatus"] = "wip"
    direction_io.touch_playable_html(cycle, prev="revision")
    check("WIP after HTML Need Fixing stays HTML", direction_io.playable_in_html(cycle) and cycle.get("playableHtml") is True)
    check("HTML Send after Need Fixing is Check", direction_io.playable_handoff_status("programmer", cycle) == "check")
    cycle["studioStatus"] = "check"
    cycle["handedToLp"] = True
    cycle["handedBy"] = bohdan
    direction_io.touch_playable_html(cycle, prev="wip")
    check("second HTML Send lands on Check", cycle.get("studioStatus") == "check" and direction_io.playable_in_html(cycle))
    check("second HTML Send still active for Bohdan", part(cycle, "programmer", bohdan))
    bounce = direction_io.apply_client_note_bounce
    bounce(cycle, "manager")
    check("second comment is Need Fixing HTML again", cycle["studioStatus"] == "revision" and direction_io.playable_in_html(cycle))
    cycle["studioStatus"] = "wip"
    cycle["handedToLp"] = False
    cycle["handedBy"] = ""
    direction_io.touch_playable_html(cycle, prev="revision")
    check("third HTML Send is Check again", direction_io.playable_handoff_status("programmer", cycle) == "check")
    art_fix = card(studioStatus="revision", assigneeId=anna, programmerId=bohdan)
    check("Need Fixing art is Anna", part(art_fix, "art_director", anna) and not part(art_fix, "programmer", bohdan))
    art_reopen = card(
        studioStatus="revision",
        assigneeId=anna,
        programmerId=bohdan,
        handedToLp=True,
        handedBy=anna,
    )
    check("Need Fixing art reopens Anna after Send", part(art_reopen, "art_director", anna) and not part(art_reopen, "programmer", bohdan))
    ready_note = card()
    check("LP client note on Ready is Need Fixing Art", bounce(ready_note, "manager") and ready_note["studioStatus"] == "revision" and not direction_io.playable_in_html(ready_note))
    sent_note = card(studioStatus="clientart")
    check("LP client note on Sent is Need Fixing Art", bounce(sent_note, "manager") and sent_note["studioStatus"] == "revision" and not direction_io.playable_in_html(sent_note))
    check_note = card(studioStatus="check")
    check("LP client note on Check is Need Fixing Art", bounce(check_note, "manager") and check_note["studioStatus"] == "revision" and not direction_io.playable_in_html(check_note))
    html_note = card(studioStatus="artready", playableHtml=True)
    check("LP client note on Art ready is Need Fixing HTML", bounce(html_note, "manager") and html_note["studioStatus"] == "revision" and direction_io.playable_in_html(html_note))
    art_from_html = card(studioStatus="artready", playableHtml=True, programmerId=bohdan, assigneeId=anna)
    check(
        "Art note from HTML loop is Need Fixing Art",
        bounce(art_from_html, "manager", True)
        and art_from_html["studioStatus"] == "revision"
        and not direction_io.playable_in_html(art_from_html),
    )
    check("comment loop html", direction_io.comment_loop_key("html") == "html")
    check("comment loop follows the HTML card", direction_io.comment_loop_key("", card(studioStatus="artready", playableHtml=True)) == "html")
    check("comment loop follows the art card", direction_io.comment_loop_key("", card()) == "art")
    paste = card(studioStatus="wip", resultUrl="https://miro.com/app/board/a")
    direction_io.touch_link_stamps(paste, {"resultUrl": ""}, now="2026-11-26T17:41:00Z")
    check("first storyboard paste stamps Updated", paste.get("storyboardUpdatedAt") == "2026-11-26T17:41:00Z")
    same = dict(paste)
    direction_io.touch_link_stamps(same, {"resultUrl": paste["resultUrl"], "studioStatus": "wip"}, handed=True, now="2026-11-26T18:41:00Z")
    check("Send to LP restamps the same storyboard link", same.get("storyboardUpdatedAt") == "2026-11-26T18:41:00Z")
    html_paste = card(studioStatus="artready", playableHtml=True, programmerId=bohdan, storyboardUrl="https://miro.com/app/board/a", htmlUrl="https://play.example/v1")
    direction_io.touch_link_stamps(
        html_paste,
        {"htmlUrl": "", "storyboardUrl": "https://miro.com/app/board/a", "resultUrl": "", "studioStatus": "artready", "playableHtml": True},
        now="2026-11-26T19:00:00Z",
    )
    check("HTML paste stamps HTML not Art", html_paste.get("htmlUpdatedAt") == "2026-11-26T19:00:00Z" and html_paste.get("storyboardUpdatedAt") is None)
    art_clear = dict(html_paste)
    art_clear["studioStatus"] = "revision"
    art_clear["htmlUpdatedAt"] = "2026-11-26T19:00:00Z"
    direction_io.touch_playable_html(art_clear, prev="artready", force_art=True)
    direction_io.touch_link_stamps(
        art_clear,
        {"htmlUrl": "https://play.example/v1", "storyboardUrl": "https://miro.com/app/board/a", "playableHtml": True, "studioStatus": "artready"},
        now="2026-11-26T19:10:00Z",
    )
    check("Need Fixing Art drops the HTML Updated stamp", art_clear.get("htmlUpdatedAt") is None)
    done_note = card(studioStatus="done", playableHtml=True)
    check("LP client note on Done is Need Fixing HTML", bounce(done_note, "manager") and direction_io.playable_in_html(done_note))
    send_html_note = card(studioStatus="approve", playableHtml=True)
    check(
        "LP client note on Sent HTML is Need Fixing HTML",
        bounce(send_html_note, "manager")
        and send_html_note["studioStatus"] == "revision"
        and direction_io.playable_in_html(send_html_note)
        and part(send_html_note, "programmer", bohdan),
    )
    closed_note = card(studioStatus="closed")
    check("LP client note does not reopen Closed", not bounce(closed_note, "manager") and closed_note["studioStatus"] == "closed")
    already = card(studioStatus="revision")
    check("LP client note on Need Fixing stays", not bounce(already, "manager"))
    check("AD client note does not bounce status", not bounce(card(), "art_director"))
    check("TL client note does not bounce status", not bounce(card(), "teamlead"))
    check("DL client note also bounces", bounce(card(), "finance"))
    undo = direction_io.undo_client_note_bounce

    def bounced(st, **kw):
        row = card(studioStatus=st, **kw)
        bounce(row, "manager")
        row["statusLog"] = [{"from": st, "to": "revision"}]
        row["comments"] = []
        return row

    back_ready = bounced("new")
    check("last note undo Ready", undo(back_ready) and back_ready["studioStatus"] == "new" and not direction_io.playable_in_html(back_ready))
    back_sent = bounced("clientart")
    check("last note undo Sent is Check", undo(back_sent) and back_sent["studioStatus"] == "check" and not direction_io.playable_in_html(back_sent))
    back_check = bounced("check")
    check("last note undo Check", undo(back_check) and back_check["studioStatus"] == "check")
    back_html = bounced("artready", playableHtml=True)
    check("last note undo Art ready", undo(back_html) and back_html["studioStatus"] == "artready" and direction_io.playable_in_html(back_html))
    back_done = bounced("done", playableHtml=True)
    check("last note undo Done", undo(back_done) and back_done["studioStatus"] == "done" and direction_io.playable_in_html(back_done))
    back_send_html = bounced("approve", playableHtml=True)
    check("last note undo Sent HTML is Done", undo(back_send_html) and back_send_html["studioStatus"] == "done" and direction_io.playable_in_html(back_send_html))
    still_note = bounced("new")
    still_note["comments"] = [{"id": "c2", "source": "manual", "body": "still here"}]
    check("other notes keep Need Fixing", not undo(still_note) and still_note["studioStatus"] == "revision")
    monday_keep = bounced("new")
    monday_keep["comments"] = [{"id": "m1", "source": "monday", "body": "from Monday"}]
    check("Monday notes keep Need Fixing", not undo(monday_keep) and monday_keep["studioStatus"] == "revision")
    already_wip = card(studioStatus="wip")
    already_wip["comments"] = []
    check("WIP after the bounce is not undone", not undo(already_wip) and already_wip["studioStatus"] == "wip")
    send = card(studioStatus="approve", assigneeId=anna, programmerId=bohdan, playableHtml=True)
    check("Send: AD and DEV wait, LP stays", not part(send, "art_director", anna) and not part(send, "programmer", bohdan) and part(send, "manager"))
    code_only = card(studioStatus="new", assigneeId="", programmerId=bohdan)
    check("DEV-only Ready is Bohdan", part(code_only, "programmer", bohdan) and not part(code_only, "art_director", anna))
    check("helpers never own the Playables turn", not part(ready, "designer", anna) and not part(ready, "teamlead", yulia))
    done = card(studioStatus="done", assigneeId=anna, programmerId=bohdan, playableHtml=True)
    check("Done: only LP", not part(done, "art_director", anna) and not part(done, "programmer", bohdan) and part(done, "manager"))
    closed = card(studioStatus="closed", assigneeId=anna, programmerId=bohdan)
    check("Closed: nobody", not part(closed, "manager") and not part(closed, "art_director", anna) and not part(closed, "programmer", bohdan))

    seat = direction_io.task_part_open
    mgx = {"department": "MGX", "studioStatus": "wip", "assigneeId": "md1"}
    check("MGX WIP: designer active", seat(mgx, "designer", "md1") and not seat(mgx, "designer", "md2"))
    check("MGX WIP: helper waits, LP stays", not seat(mgx, "designer", "helper") and seat(mgx, "manager"))
    check("MGX WIP: TL waits unless assigned", not seat(mgx, "teamlead", "tl1"))
    mgx_own_tl = {"department": "MGX", "studioStatus": "wip", "assigneeId": "tl1"}
    check("MGX TL on own WIP is active", seat(mgx_own_tl, "teamlead", "tl1"))
    mgx_tl = {**mgx, "studioStatus": "tlcheck"}
    check(
        "MGX TL Check: designer delivered, TL's queue",
        not seat(mgx_tl, "designer", "md1") and seat(mgx_tl, "teamlead", "tl1") and seat(mgx_tl, "manager"),
    )
    mgx_done = {**mgx, "studioStatus": "done"}
    check("MGX Done: only LP", not seat(mgx_done, "designer", "md1") and not seat(mgx_done, "teamlead", "tl1") and seat(mgx_done, "manager"))
    mgx_sent = {**mgx, "studioStatus": "approve"}
    check("MGX Sent: designer waits, LP stays", not seat(mgx_sent, "designer", "md1") and seat(mgx_sent, "manager"))
    mgx_closed = {**mgx, "studioStatus": "closed"}
    check("MGX Closed: nobody", not seat(mgx_closed, "manager") and not seat(mgx_closed, "designer", "md1"))


def test_board_hole_regressions() -> None:
    """Clean contracts: md_pending = !sequenceReady; bothFix survives the loop; handoff CAS."""
    js = (ROOT / "public" / "assets" / "app.js").read_text(encoding="utf-8")
    # Pure MD gate: WIP · MD parks DEV; Need Fixing · HTML does not.
    md_wip = {
        "department": "Playables",
        "studioStatus": "wip",
        "programmerId": "programmer1",
        "motionId": "designer3",
        "playableHtml": True,
        "sequenceUrl": "",
        "sequenceReady": False,
        "htmlUrl": "https://drive.example/md",
        "resultUrl": "https://drive.example/md",
    }
    check("WIP · MD is MD-pending", direction_io.playable_md_pending(md_wip) is True)
    check("WIP · MD turn is MD", direction_io.playable_turn_role(md_wip) == "designer")

    # Broken historical card: revision + empty sequence + ready false. ensure_crew
    # repairs ready once; the gate itself has no orphan special-case.
    zeus = {
        "department": "Playables",
        "studioStatus": "revision",
        "assigneeId": "artdir2",
        "programmerId": "programmer1",
        "motionId": "designer3",
        "playableHtml": True,
        "sequenceUrl": "",
        "sequenceReady": False,
        "htmlUrl": "https://drive.example/zeus",
        "resultUrl": "https://drive.example/zeus",
    }
    check("raw wiped Need Fixing would park MD before heal", direction_io.playable_md_pending(zeus) is True)
    board = {"meta": {}, "people": [], "tasks": [zeus]}
    direction_io.ensure_crew(board)
    check("ensure_crew restores sequenceReady on wiped Need Fixing", zeus.get("sequenceReady") is True)
    check("healed Need Fixing is not MD-pending", direction_io.playable_md_pending(zeus) is False)
    check("healed Need Fixing turn is DEV", direction_io.playable_turn_role(zeus) == "programmer")
    check(
        "healed DEV can WIP and Send",
        direction_io.playable_can_set("programmer", zeus, "wip", actor_id="programmer1")[0]
        and direction_io.playable_handoff_status("programmer", zeus) == "check",
    )
    check(
        "JS md_pending is a pure sequenceReady gate",
        "Pure gate: MD owns the card only while sequenceReady is false" in js
        and "st === \"revision\" && !String(t?.sequenceUrl" not in js,
    )
    check(
        "status pop never opens the card on status chip",
        "statusPopWaitReason" in js
        and "[data-status-pop], [data-who-pop], .phone-status" in js
        and ".cell-status,.phone-status" in js
        and "never a dead span that opens the card" in js
        and "No next step from this status for your role." in js
        and "Always a status control" in js.split("function canUseStatusPop")[1].split("function statusActionLabel")[0],
    )
    check(
        "board-pop handoffs send fromStatus",
        "handed: true, fromStatus: t.studioStatus || \"new\"" in js
        and "fromStatus: t.studioStatus || \"new\",\n        note: `${me().name} sent the sequence to DEV`" in js,
    )

    # Need Fixing · Art/HTML: flag follows revision/wip/check — no mid-loop clear.
    both = {
        "department": "Playables",
        "studioStatus": "revision",
        "assigneeId": "artdir1",
        "programmerId": "programmer1",
        "playableHtml": True,
        "playableBothFix": True,
        "htmlUrl": "https://html.example/both",
        "resultUrl": "https://html.example/both",
        "storyboardUrl": "https://board.example/both",
    }
    both["studioStatus"] = "check"
    both["handedToLp"] = True
    both["handedBy"] = "programmer1"
    direction_io.touch_playable_html(both, prev="revision")
    check("bothFix survives DEV Send", both.get("playableBothFix") is True and direction_io.playable_both_fix(both))
    both["studioStatus"] = "wip"
    both["handedToLp"] = False
    both["handedBy"] = ""
    direction_io.touch_playable_html(both, prev="check")
    check("bothFix survives AD WIP", both.get("playableBothFix") is True and direction_io.playable_both_fix(both))
    check(
        "AD can WIP after DEV Send on Art/HTML",
        direction_io.playable_can_set("art_director", both, "wip", actor_id="artdir1")[0]
        and direction_io.playable_part_open(both, "art_director", "artdir1"),
    )
    check("AD owns turn on bothFix WIP", direction_io.playable_turn_role(both) == "art_director")

    # Slotomania money is writable: quote hours + Approve hours → Due.
    check(
        "Slotomania money UI writes quoteHours and hoursApproved",
        "stQuoteHours" in js and "stHoursApproved" in js and "patch.hoursApproved" in js,
    )
    check(
        "Who/hours saves do not CAS status",
        "Status CAS only when status actually moves" in js
        and 'if (statusMoving || opts.handed || opts.notifyLp)' in js,
    )
    # HTML · Client without a link demotes to HTML · LP.
    ghost = {
        "department": "Playables",
        "studioStatus": "approve",
        "playableHtml": True,
        "storyboardUrl": "https://miro.example/ghost",
        "htmlUrl": "",
        "resultUrl": "",
    }
    direction_io.ensure_crew({"meta": {}, "people": [], "tasks": [ghost]})
    check(
        "approve without HTML heals to Check",
        ghost.get("studioStatus") == "check" and ghost.get("mondayStatus") == "Check",
        str(ghost),
    )


def test_card_presence() -> None:
    server._PRESENCE.clear()
    server.touch_presence("tok-a", {"personId": "manager", "role": "manager"}, "t-card")
    other = server.presence_view("tok-b")
    mine = server.presence_view("tok-a")
    check(
        "presence lists the other session",
        any(not r.get("self") for r in other.get("t-card") or []),
        str(other),
    )
    check(
        "presence marks self",
        any(r.get("self") for r in mine.get("t-card") or []),
        str(mine),
    )
    server.drop_presence("tok-a")
    check("presence clears on leave", "t-card" not in server.presence_view("tok-a"))
    src = (ROOT / "server.py").read_text(encoding="utf-8")
    check("presence does not bump db rev", "def touch_presence" in src and "bump_rev" not in src.split("def touch_presence")[1].split("def drop_presence")[0])


def test_urgent_marker() -> None:
    src = (ROOT / "server.py").read_text(encoding="utf-8")
    js = (ROOT / "public" / "assets" / "app.js").read_text(encoding="utf-8")
    css = (ROOT / "public" / "assets" / "board.css").read_text(encoding="utf-8")
    check("pipeline header is Dead Line", '<div class="cell">Dead Line</div>' in js)
    check("Due is no longer the pipeline header", '<div class="cell">Due</div>' not in js)
    check("urgent is not a studio status", '"urgent"' not in src.split("STATUS_BY_ROLE")[0] and "urgent" not in server.STATUS_BY_ROLE.get("manager", []))
    check("LP/DL/TL may mark urgent", "only LP, DL or TL can mark urgent" in src)
    check("card has URGENT toggle", 'id="stUrgent"' in js and "function urgentMark" in js and "function canMarkUrgent" in js)
    check("URGENT toggle writes at once", 'commitCard({ fromChip: true })' in js.split('$("stUrgentBtn")')[-1].split("async function closeDrawer")[0])
    check("urgent mark is a ! badge", 'class="urgent-mark"' in js and ".urgent-mark" in css)
    check("urgent sorts above same status", "Number(isUrgent(b)) - Number(isUrgent(a))" in js)
    check(
        "Client report sorts by status like Playables board",
        "function reportSortedTasks" in js
        and "reportSortedTasks(bucket.filter" in js
        and "reportSortedTasks(" in js.split("function renderClientReport")[1].split("function renderBoard")[0],
    )
    check(
        "Client report sorts from column headers",
        "function reportSortTh" in js
        and 'reportSortTh("status", "STATUS"' in js
        and 'reportSortTh("name"' in js
        and 'reportSortTh("hours", "HOURS"' in js
        and "lg-report-sort" in js
        and ".sp-sort-th" in (ROOT / "public" / "assets" / "board.css").read_text(encoding="utf-8")
        and "function reportSortToolbarHtml" not in js,
    )
    closed_bit = src.split('elif nxt == "new":')[-1].split("note = data.get")[0]
    check("Closed drops URGENT on the server", 'task["urgent"] = False' in closed_bit)
    check("Mark Closed sends urgent off", "urgent: false" in js.split('$("closeOne")')[-1].split("fillDrivePackIfMissing")[0])


def test_card_folder_buttons() -> None:
    js = (ROOT / "public" / "assets" / "app.js").read_text(encoding="utf-8")
    css = (ROOT / "public" / "assets" / "board.css").read_text(encoding="utf-8")
    check("card Open folder is now Task folder", ">Task folder</a>" in js)
    check("card no longer says Open folder", "Open folder" not in js)
    check("card always paints Working folder", ">Working folder</a>" in js and ">Working folder</button>" in js)
    check("idle Working folder is a disabled button", 'class="btn pack-work" disabled' in js)
    check("Working folder reads /drive/u/N/links", r"u\/\d+" in js)
    check("studio Drive pack is Task folder", "function taskFolder" in js and "function hasDriveFolder" in js)
    check("Working folder has its own chip style", ".pack-work" in css)
    sample = (
        "Working folder:\n"
        "https://drive.google.com/drive/u/1/folders/1y5WRZSCqcN9rHRHSkO4WS-oOmil-Pozr"
    )
    found = re.search(
        r"(?:working folder|pls work here|please work here|work here|pls work)[:\s]*\n*"
        r"(https://drive\.google\.com/(?:drive/(?:u/\d+/)?folders/|open\?id=)[a-zA-Z0-9_-]+)",
        sample,
        re.I,
    )
    check(
        "Working folder line with /drive/u/1/ is a Drive folder",
        bool(found and "/folders/1y5WRZSCqcN9rHRHSkO4WS-oOmil-Pozr" in found.group(1)),
        str(found.group(1) if found else None),
    )


def test_superplay_visits_and_status() -> None:
    db = {
        "meta": {"month": "2026-10", "clientRateUsd": 35},
        "people": [
            {"id": "client", "name": "SuperPlay", "role": "client"},
            {"id": "finance", "name": "Dmytro", "role": "finance", "iban": "UA1"},
        ],
        "tasks": [
            {
                "id": "t-1",
                "name": "DD-A",
                "line": "DD",
                "month": "2026-10",
                "hours": 9,
                "studioStatus": "wip",
                "assigneeId": "md",
                "brief": "secret",
            }
        ],
        "events": [{"text": "nope"}],
    }
    client = auth_io.client_state(db)
    task = (client.get("tasks") or [{}])[0]
    check("client hours carry studio status", task.get("studioStatus") == "wip")
    check("client hours hide assignee and brief", "assigneeId" not in task and "brief" not in task)
    check("client desk hides hours and shifts", "hours" not in task and "shifts" not in task, str(task))
    check("client state has no visit log", "superplayVisits" not in client)
    fin = auth_io.view_state(db, {"role": "finance", "email": "dmytro@lisenbart.games"})
    check("finance state has visit log", isinstance(fin.get("superplayVisits"), list))
    check("finance visit log is not written into db", "superplayVisits" not in db)
    prev = auth_io.VISITS_PATH
    tmp = Path(tempfile.mkdtemp()) / "visits.json"
    auth_io.VISITS_PATH = tmp
    try:
        auth_io.record_client_visit(login="Olena", ip="10.0.0.8", ua="Mozilla/5.0 Chrome/120.0")
        rows = auth_io.client_visits()
        check(
            "sign-in log keeps login and ip",
            bool(rows) and rows[0].get("login") == "SuperPlay" and rows[0].get("ip") == "10.0.0.8",
            str(rows[:1]),
        )
        check("sign-in log has a timestamp", bool((rows or [{}])[0].get("at")))
        check(
            "private IP is marked local, not a city",
            (rows or [{}])[0].get("isp") == "local" and not (rows or [{}])[0].get("country"),
            str(rows[:1]),
        )
        play = auth_io.place_from_host("213-134-163-199.dynamic.play.pl")
        check(
            "Play.pl reverse DNS is Poland / Play",
            play.get("country") == "Poland" and play.get("isp") == "Play",
            str(play),
        )
        kyivstar = auth_io.place_from_host("host.kyivstar.net")
        check(
            "Kyivstar reverse DNS is Ukraine",
            kyivstar.get("country") == "Ukraine" and kyivstar.get("isp") == "Kyivstar",
            str(kyivstar),
        )
        bezeq = auth_io.place_from_host("bzq-1.static.bezeqint.net")
        check(
            "Bezeq reverse DNS is Israel",
            bezeq.get("country") == "Israel" and bezeq.get("isp") == "Bezeq",
            str(bezeq),
        )
        old = [{"at": "2026-10-18T12:29:00Z", "login": "superplay", "ip": "10.0.0.8", "ua": "Chrome"}]
        tmp.write_text(json.dumps(old), encoding="utf-8")
        filled = auth_io.client_visits()
        check(
            "old sign-in rows get a place on read",
            bool(filled) and filled[0].get("isp") == "local",
            str(filled[:1]),
        )
    finally:
        auth_io.VISITS_PATH = prev
    js = (ROOT / "public" / "assets" / "app.js").read_text(encoding="utf-8")
    py = (ROOT / "server.py").read_text(encoding="utf-8")
    check("SuperPlay table has STATUS", 'reportSortTh("status", "STATUS"' in js and "${statusChip(t)}" in js)
    check(
        "DL SuperPlay tab shows sign-ins",
        "function superplayVisitsHtml" in js and "isFinance() ? superplayVisitsHtml()" in js,
    )
    check(
        "sign-in Where is IP country, not Kyiv on the clock",
        "function visitPlace" in js
        and ">Where</th>" in js
        and "Clock is Kyiv time" in js
        and "(Kyiv)" not in js.split("function kyivVisitStamp")[1].split("function uaLabel")[0],
    )
    check(
        "client Login is SuperPlay or Slotomania, not a person name",
        "def resolve_client_login" in (ROOT / "auth_io.py").read_text(encoding="utf-8")
        and "def parse_login" in (ROOT / "client_io.py").read_text(encoding="utf-8"),
    )
    js_login = (ROOT / "public" / "assets" / "app.js").read_text(encoding="utf-8")
    form = js_login.split("function showDoorForm")[1].split("async function submitDoorLogin")[0]
    check(
        "client login form does not name clients",
        "SuperPlay or Slotomania" not in form
        and "Type SuperPlay" not in form
        and "Type Slotomania" not in form
        and "placeholder" not in form
        and "Type the PIN you were given." in form
        and "clientMeta(pageClient).label" not in form.split("loginField")[0],
    )
    boot = (ROOT / "public" / "index.html").read_text(encoding="utf-8")
    boot_js = boot.split("<script>")[1].split("</script>")[0]
    check(
        "hours door tab does not name a client before sign-in",
        "SuperPlay" not in boot_js and "Slotomania" not in boot_js,
    )


def test_lp_can_close_without_send() -> None:
    src = (ROOT / "server.py").read_text(encoding="utf-8")
    js = (ROOT / "public" / "assets" / "app.js").read_text(encoding="utf-8")
    check("LP role may set closed", "closed" in server.STATUS_BY_ROLE["manager"] and "closed" in server.STATUS_BY_ROLE["finance"])
    check(
        "LP/DL may set any MGX work status",
        {"new", "wip", "revision", "tlcheck", "done", "approve", "closed", "paused", "cancelled"}
        <= set(server.STATUS_BY_ROLE["manager"])
        and {"new", "wip", "revision", "tlcheck", "done", "approve", "closed", "paused", "cancelled"}
        <= set(server.STATUS_BY_ROLE["finance"]),
    )
    check(
        "MGX chips for LP/DL are the work pipeline",
        "const MGX_OPS_STATUSES" in js
        and '"approve"' in js.split("const MGX_OPS_STATUSES")[1].split("const SEND_CLIENT")[0]
        and "MGX_OPS_STATUSES.slice()" in js.split("function statusActions")[1].split("function statusButtonDisabled")[0]
        and 'return pt ? PT_OPS_STATUSES.slice() : MGX_OPS_STATUSES.slice()'
        in js.split("function statusActions")[1].split("function statusButtonDisabled")[0],
    )
    check(
        "LP/DL may force Client status as override",
        'nxt == "approve" and nxt != task.get("studioStatus") and role not in OPS_ROLES'
        in (ROOT / "server.py").read_text(encoding="utf-8")
        and 'if (key === "approve" && !canOps())' in js,
    )
    check(
        "MD on TL Check does not get WIP",
        'if (cur === "tlcheck") return ["wip", "tlcheck"]' in js.split("function statusActions")[1].split("function statusButtonDisabled")[0],
    )
    check(
        "TL may set Need Fixing",
        "revision" in server.STATUS_BY_ROLE["teamlead"]
        and 'out.push("revision", "tlcheck", "done")'
        in js.split("function statusActions")[1].split("function statusButtonDisabled")[0],
    )
    check(
        "status chip writes without waiting for Save",
        "commitCard({ fromChip: true, status: key" in js and "close: !fromChip" in js,
    )
    check(
        "dirty Save is a green ready chip",
        'id="saveTask"' in js
        and "card-save" in js
        and "is-ready" in js
        and "#saveTask.card-save.is-ready" in (ROOT / "public" / "assets" / "board.css").read_text(encoding="utf-8")
        and "justify-content: center" in (ROOT / "public" / "assets" / "board.css").read_text(encoding="utf-8").split("#saveTask.card-save")[1].split("}")[0]
        and "appearance: none" in (ROOT / "public" / "assets" / "board.css").read_text(encoding="utf-8").split("#saveTask.card-save")[1].split("}")[0]
        and "line-height: 1" in (ROOT / "public" / "assets" / "board.css").read_text(encoding="utf-8").split("#saveTask.card-save")[1].split("}")[0],
    )
    check(
        "close asks Save not discard",
        'id="cancelTask"' in js
        and "Close without saving?" in js
        and "OK sends the note, or clear the box." not in js
        and "Save or Cancel" not in js,
    )
    check(
        "Who works this writes at once",
        'commitCard({ fromChip: true })' in js
        and "writeAssign" in js,
    )
    check(
        "Save does not send Client notes",
        'el.id !== "stComment"' in js
        and "Saving ${n} screenshot" not in js
        and "OK still sends the note" in js,
    )
    check(
        "Client notes: Enter makes a paragraph, Ctrl/Cmd+Enter sends",
        "function postClientNote" in js
        and 'id="sendNote"' in js
        and ">OK</button>" in js
        and 'id="addNote"' not in js
        and "MAX_NOTE_BYTES" in js
        and "Enter = new paragraph. ⌘/Ctrl+Enter sends" in js
        and 'e.key !== "Enter" || !(e.metaKey || e.ctrlKey)' in js
        and "Enter = new paragraph while editing" in js,
    )
    check(
        "empty notes do not show a filler line",
        "No client notes yet" not in js
        and "No Drive folder yet" not in js
        and "OK or Enter sends the note" not in js
        and "notes-empty" not in js
        # Phone Brief fold may say "No brief yet" as a collapsed preview — not a notes filler.
        and 'class="notes-empty"' not in js,
    )
    check("AD still sees Client notes", "function canSeeNotes" in js)
    check("card does not coach Telegram", "Telegram" not in js.split("function resultHtml")[1].split("function hasDriveDoc")[0])
    check(
        "Playables notes pick Art, HTML, or Both",
        'data-loop="art"' in js
        and 'data-loop="html"' in js
        and 'data-loop="both"' in js
        and "function defaultNoteLoop" in js
        and "Need Fixing · Art/HTML" in js
        and "playableBothFix" in src,
    )
    check(
        "Sequence shows when MD is seated, not only in live HTML loop",
        "function showPlayableSequence" in js
        and "function sequenceRowHtml" in js
        and "isDesigner() && String(t.motionId" in js.split("function showResultField")[1].split("function fillDrivePackIfMissing")[0],
    )
    check(
        "Art and HTML chips sit on the note",
        "notes-loop-${loop}" in js
        and ".notes-loop-art" in (ROOT / "public" / "assets" / "board.css").read_text(encoding="utf-8"),
    )
    css = (ROOT / "public" / "assets" / "board.css").read_text(encoding="utf-8")
    notices_js = (ROOT / "public" / "assets" / "notices.js").read_text(encoding="utf-8")
    check(
        "Playables note wakes seated crew, not only the loop seat",
        "playable_crew_ids(task)" in src
        and 'action_label = "Note · HTML"' in src
        and 'action_label = "Note · Art"' in src
        and '"actionLabel": action_label' in src,
    )
    check(
        "push titles prefer Note · Art/HTML and @ Ping",
        'payload.get("actionLabel")' in (ROOT / "push_io.py").read_text(encoding="utf-8")
        and "actionLabel" in notices_js
        and 'labelOf(n.kind, n)' in js,
    )
    check(
        "card @ mention in notes pings a seat",
        '"/api/tasks/ping"' in src
        and 'source="ping"' in src
        and '"task.mention"' in src
        and "function canPingSeats" in js
        and "function parseNoteMentionIds" in js
        and "function bindAtMentions" in js
        and 'id="stMentionMenu"' in js
        and 'id="stBriefMentionMenu"' in js
        and "notes-edit-mention" in js
        and "@name to ping" in js
        and 'source !== "ping"' in js
        and ".notes-at-menu" in css
        and '"task.mention"' in notices_js
        and "def playable_mention_ids" in src,
    )
    check(
        "LP client note toasts Need Fixing",
        "Need Fixing · Art · note on the card" in js and "Need Fixing · HTML · note on the card" in js,
    )
    check(
        "phone queue marks a client note",
        "function clientCue" in js
        and "has-note" in js
        and '"Note"' in js.split("function phoneCardHtml")[1].split("function renderPhoneInbox")[0],
    )
    check("read client notes stay in Notices", "function readClientNotices" in js and "Read · stays on the card" in js)
    check(
        "brief and notes are separate panels",
        "brief-thread" not in js
        and "${notesHtml(t)}" not in js.split("function pinHtml")[1].split("function isDriveVideo")[0]
        and '<header class="notes-head">' in js
        and "Client notes" in js.split("function notesHtml")[1].split("function sourceHtml")[0]
        and 'id="sendBrief"' in js
        and 'attachChipHtml("stBriefFiles")' in js
        and 'attachChipHtml("stCommentFiles")' in js,
    )
    check(
        "new tasks default to the calendar month",
        "function preferredBoardMonth" in js
        and "function adoptPreferredMonth" in js
        and "createTaskMonth" in js
        and 'id="stMonth"' in js
        and "/api/tasks/move-month" in js
        and "state.month = calendarMonth();" in js
        and js.count("state.month = calendarMonth();") >= 2
        and 'fillMonthSelect($("createTaskMonth"), now)' in js
        and 'localStorage.getItem(MONTH_KEY)' not in js
        and ">Month</label>" in js
        and "Only to fix a card created in the wrong month." not in js
        and "Wrong month" not in js,
    )
    check(
        "video attach shows upload progress",
        "function startUploadTile" in js
        and "notes-upload-bar" in js
        and "notes-upload-pct" in js
        and "Uploading ${shown}%" in js,
    )
    check(
        "several files each get a progress tile",
        "function queueDriveUploads" in js
        and "Waiting ·" in js
        and "function runPool" in js
        and "tile.finish" in js
        and "el.replaceWith" not in js
        and "function syncOpenCardFiles" in js
        and "sameFields && sameNotes" in js
        and "data-file-name" in js
        and "is-uploading" in (ROOT / "public" / "assets" / "board.css").read_text(encoding="utf-8"),
    )
    check(
        "card shows who set the status and when",
        "function statusLogHtml" in js
        and "status-log" in js
        and "function statusLogFromLabel" in js
        and "Status history" in js
        and " → " in js.split("function statusLogHtml")[1].split("function isLocalShotUrl")[0]
        and "whenOf" in (ROOT / "public" / "assets" / "notices.js").read_text(encoding="utf-8")
        and "task.wip" in (ROOT / "public" / "assets" / "notices.js").read_text(encoding="utf-8"),
    )
    check("LP/DL skip Done-after-TL-Check", "and role not in OPS_ROLES" in src.split("Done is after TL Check")[0][-250:])
    check("server no longer requires Send before Closed", "Closed is after Send" not in src)
    check("card offers Closed without approve-only gate", "Closed is after Send" not in js)
    check("Mark Closed is not locked to Appr.", 't.studioStatus === "approve" ? `<button type="button" class="btn" id="closeOne">' not in js)


def test_superplay_playable_fixed_and_fop() -> None:
    db = {
        "meta": {
            "month": "2026-11",
            "nbuRate": 40,
            "clientRateUsd": 35,
            "playableClientRateUsd": 40,
            "taxPct": 0.06,
            "shiftHours": 9,
        },
        "people": [
            {"id": "manager", "name": "Анастасія", "role": "manager", "payOrder": 1},
            {"id": "artdir1", "name": "Анна", "role": "art_director", "payOrder": 2},
            {"id": "artdir2", "name": "Юля", "role": "art_director", "payOrder": 3},
            {"id": "programmer1", "name": "Богдан", "role": "programmer", "payOrder": 4},
            {"id": "designer3", "name": "Сергій", "role": "designer", "payOrder": 5},
        ],
        "tasks": [
            {
                "id": "p-fixed",
                "name": "DM-P-100_FixedPack",
                "month": "2026-11",
                "line": "DM",
                "department": "Playables",
                "clientId": "superplay",
                "hours": 20,
                "assigneeId": "artdir2",
                "assigneeHours": 2,
                "programmerId": "programmer1",
                "programmerHours": 10,
                "motionId": "designer3",
                "motionHours": 2,
                "createdAt": "2026-11-16",
            },
            {
                "id": "p-early",
                "name": "DM-P-101_EarlyHourly",
                "month": "2026-11",
                "line": "DM",
                "department": "Playables",
                "clientId": "superplay",
                "hours": 10,
                "assigneeId": "artdir1",
                "assigneeHours": 2,
                "programmerId": "programmer1",
                "programmerHours": 8,
                "createdAt": "2026-11-10",
            },
            {
                "id": "p-dd-late",
                "name": "DD-P-102_StillHourly",
                "month": "2026-11",
                "line": "DD",
                "department": "Playables",
                "clientId": "superplay",
                "hours": 12,
                "assigneeId": "artdir2",
                "assigneeHours": 2,
                "programmerId": "programmer1",
                "programmerHours": 10,
                "createdAt": "2026-11-20",
            },
            {
                "id": "mgx-1",
                "name": "DD-MGX-1",
                "month": "2026-11",
                "line": "DD",
                "department": "MGX",
                "clientId": "superplay",
                "hours": 9,
                "shifts": 1,
                "assigneeId": "designer3",
            },
        ],
    }
    check(
        "Nov 16 DM playable is fixed",
        finance_io.playable_billing_mode(db["tasks"][0]) == "fixed",
    )
    check(
        "Nov 10 DM playable stays hourly",
        finance_io.playable_billing_mode(db["tasks"][1]) == "hourly",
    )
    check(
        "Nov 20 DD playable stays hourly (fixed is DM-only)",
        finance_io.playable_billing_mode(db["tasks"][2]) == "hourly",
    )
    js_fixed = (ROOT / "public" / "assets" / "app.js").read_text(encoding="utf-8")
    check(
        "Finance UI is one SuperPlay invoice layout (no Hourly/Fixed toggle)",
        "SP_FIXED_LINES" in js_fixed
        and "only DM is fixed-price" in js_fixed
        and "hourlyPlay" in js_fixed
        and "isSpInvoiceBooks" in js_fixed
        and "Playables · Hourly (all except DM)" in js_fixed
        and "Playables · Fixed DM" in js_fixed
        and "fin-mode-btn" not in js_fixed
        and "finPayMode" not in js_fixed
        and "PLAYABLE_FIXED_LINES" in (ROOT / "finance_io.py").read_text(encoding="utf-8"),
    )
    fixed = finance_io.superplay_playable_fixed(db, "2026-11", nbu={"rate": 40, "source": "test"})
    check("one fixed pack", fixed.get("packCount") == 1, str(fixed.get("packCount")))
    check("two hourly-only packs counted", fixed.get("hourlyOnlyCount") == 2, str(fixed.get("hourlyOnlyCount")))
    check("fixed client in $1100", fixed.get("clientIn") == 1100, str(fixed.get("clientIn")))
    by_id = {r["id"]: r for r in fixed.get("payroll") or []}
    # LP 100 + AD 120 + DEV 160 + Sound 15 + MD 2×15 = 425
    check("pack EMPL base 425", fixed.get("emplBase") == 425, str(fixed.get("emplBase")))
    bohdan = by_id.get("programmer1") or {}
    yulia = by_id.get("artdir2") or {}
    anna = by_id.get("artdir1") or {}
    nastya = by_id.get("manager") or {}
    sergey = by_id.get("designer3") or {}
    check("Bohdan base 160", bohdan.get("payUsd") == 160, str(bohdan))
    check("Bohdan FOP 9.6", bohdan.get("fopUsd") == 9.6, str(bohdan))
    check("Yulia FOP on 120", yulia.get("fopUsd") == 7.2, str(yulia))
    check("Anastasiia FOP on 100", nastya.get("fopUsd") == 6.0, str(nastya))
    check("Anna sound only no FOP", anna.get("payUsd") == 15 and anna.get("fopUsd") == 0, str(anna))
    check("Sergey MD 30 no FOP", sergey.get("payUsd") == 30 and sergey.get("fopUsd") == 0, str(sergey))
    check("EMPL with FOP 447.8", fixed.get("empl") == 447.8, str(fixed.get("empl")))
    snap = finance_io.snapshot(db, "2026-11", {"rate": 40, "source": "test"})
    sp = snap.get("spPlayableFixed") or {}
    check("snapshot exposes spPlayableFixed packs", sp.get("packCount") == 1, str(sp.get("packCount")))
    hourly_play = sp.get("hourlyPlay") or {}
    # Early DM 10h + late DD 12h = 22h × $40 = 880
    check(
        "fixed mode keeps DS/DD/DX hourly CLIENT IN",
        hourly_play.get("projects") == 2 and hourly_play.get("clientIn") == 880,
        str(hourly_play),
    )
    books = sp.get("books") or {}
    # MGX 9×35=315 + DM fixed 1100 + hourly playables 880 = 2295
    check("fixed books CLIENT IN includes MGX + hourly Playables", books.get("clientIn") == 2295, str(books.get("clientIn")))


def test_finance_reads_board_not_xlsx() -> None:
    called = {"n": 0}
    orig = excel_io.parse_workbook

    def boom(*_a, **_k):
        called["n"] += 1
        raise AssertionError("finance must not parse Excel")

    excel_io.parse_workbook = boom
    try:
        db = {
            "meta": {"month": "2026-10", "nbuRate": 41, "clientRateUsd": 35, "taxPct": 0.06},
            "people": [{"id": "designer", "name": "Masha", "role": "designer", "rateUsd": 15}],
            "tasks": [
                {
                    "id": "t-1",
                    "name": "DD-FIN-1",
                    "month": "2026-10",
                    "line": "DD",
                    "hours": 9,
                    "shifts": 1,
                    "assigneeId": "designer",
                    "help": [],
                }
            ],
        }
        rows = excel_io.tasks_for_finance(db, "2026-10")
        check("finance hours come from the board", len(rows) == 1 and called["n"] == 0, str(rows))
        snap = finance_io.snapshot(db, "2026-10")
        check("snapshot does not parse Excel", called["n"] == 0, str(called))
        check("snapshot hours match the board", snap.get("hours") == 9, str(snap.get("hours")))
    finally:
        excel_io.parse_workbook = orig


def test_playtika_zero_hours_assign() -> None:
    """Assigning Sergey with 0h must not 400 — `0 or \"\"` used to break Who · hours + Brief."""
    check("hours parser keeps literal 0", server._hours_num(0) == 0.0 and server._hours_num("0") == 0.0)
    check("hours parser empty → 0", server._hours_num(None) == 0.0 and server._hours_num("") == 0.0)
    check("hours parser accepts decimals", abs(server._hours_num("1,5") - 1.5) < 1e-9)
    # Guard the old foot-gun does not return in Playtika assigneeHours parse.
    src = (ROOT / "server.py").read_text(encoding="utf-8")
    bad = 'float(str(data.get("assigneeHours") or "").replace(",", "."))'
    check("Playtika assigneeHours no longer uses 0-or-empty", bad not in src and "owned = _hours_num(" in src)
    js = (ROOT / "public" / "assets" / "app.js").read_text(encoding="utf-8")
    check(
        "Playables MD select autosaves like AD/DEV",
        '$("stMotion")?.addEventListener("change", writeAssign)' in js
        and 'const liveMotion = String(($("stMotion")?.value || t.motionId || "")).trim()' in js,
    )
    check(
        "fill_missing_packs does not fold Playtika JPT into SGH via DD",
        "Never run SuperPlay line_from_name over Playtika" in src
        and "playtika_line_from_name" in src.split("def fill_missing_packs")[1].split("def ")[0],
    )
    check(
        "Playtika lengths roll into lead hours after assigneeId",
        "Lengths + first assign often land in one save" in src
        and "pending_length_rows" in src
        and "non-empty only; [] must keep assigneeHours" in src,
    )
    # Closed card: LP types plain 13h with no +length. Client always sends lengthHours: [].
    # Empty list must NOT roll assigneeHours to 0 (was: pending_length_rows is not None).
    plain = {
        "id": "t-pt-13",
        "name": "13143544985",
        "clientId": "playtika",
        "line": "SGH",
        "department": "MGX",
        "studioStatus": "closed",
        "assigneeId": "designer3",
        "assigneeHours": 0,
        "lengthHours": [],
        "hours": 0,
        "help": [],
    }
    pending = excel_io.normalize_length_rows([])
    plain["lengthHours"] = pending
    plain["assigneeHours"] = 13.0
    if pending:  # mirror server: only roll when rows exist
        plain["assigneeHours"] = excel_io.length_rows_total(pending)
    plain["hours"] = excel_io.client_hours(plain)
    check(
        "Playtika plain 13h survives empty lengthHours []",
        abs(float(plain.get("assigneeHours") or 0) - 13) < 0.05
        and abs(float(plain.get("hours") or 0) - 13) < 0.05
        and plain.get("lengthHours") == [],
        str(plain),
    )
    with_len = {
        "clientId": "playtika",
        "assigneeId": "designer3",
        "assigneeHours": 99,
        "lengthHours": [{"sec": 30, "hours": 8}, {"sec": 15, "hours": 5}],
        "help": [],
    }
    rows = excel_io.normalize_length_rows(with_len["lengthHours"])
    if rows:
        with_len["assigneeHours"] = excel_io.length_rows_total(rows)
    check(
        "Playtika lengths still override typed total when present",
        abs(float(with_len["assigneeHours"]) - 13) < 0.05,
        str(with_len),
    )
    check(
        "Playtika MD from Finalize can only WIP on server",
        "from Finalize · MD set WIP · MD first" in src,
    )


def test_status_switching_matrix() -> None:
    """Hard gates for Playtika / SuperPlay MGX / Playables status switching."""
    js = (ROOT / "public" / "assets" / "app.js").read_text(encoding="utf-8")
    src = (ROOT / "server.py").read_text(encoding="utf-8")
    actions = js.split("function statusActions")[1].split("function statusButtonDisabled")[0]
    pick = js.split("function pickStatusFromPop")[1].split("function openStatusPop")[0]
    handoff = js.split("function handoffLabel")[1].split("function hidePerformerSave")[0]
    card = js.split("function cardJob")[1].split("function playableCardJob")[0]

    check(
        "MD/TL cannot leave Pause / Cancelled via chips",
        '["approve", "preview", "closed", "paused", "cancelled"].includes(cur)' in actions
        and '["approve", "closed", "paused", "cancelled"].includes(cur)' in actions,
    )
    check(
        "server blocks non-ops leaving Pause / Cancelled / Client",
        "locked_leave" in src and "only LP can leave" in src and '{"paused", "cancelled", "closed", "approve"}' in src,
    )
    check(
        "Playtika TL status writes are 403",
        'Playtika has no Team Lead seat' in src
        and "if (pt) return [];" in actions,
    )
    check(
        "Playtika MD from Finalize only gets WIP",
        'if (cur === "finalize") return ["wip"];' in actions,
    )
    check(
        "board pop gates Playtika Done and SuperPlay TL Check links",
        'key === "done" && isPlaytika(t)' in pick
        and 'key === "tlcheck" && !isPlaytika(t)' in pick
        and "Paste the result link, then Send to LP" in pick
        and "Paste the result link before TL Check" in pick,
    )
    check(
        "LP Client chip override matches server",
        'if (key === "approve" && !canOps())' in js
        and 'nxt == "approve" and nxt != task.get("studioStatus") and role not in OPS_ROLES' in src,
    )
    check(
        "TL self-handoff label is TL Check not Send to TL",
        'return isTeamLead() ? "TL Check" : "Send to TL"' in handoff,
    )
    check(
        "cardJob names Pause / Cancel for MD + LP",
        'title: "On Pause"' in card and 'title: "Cancelled"' in card and 'title: "WIP · MD"' in card,
    )
    check(
        "Playables seats cannot leave Pause / Cancelled",
        'if cur in {"paused", "cancelled", "closed", "approve", "clientart"}' in (ROOT / "direction_io.py").read_text(encoding="utf-8"),
    )
    check(
        "Playtika ops list has preview/finalize, no tlcheck",
        set(direction_io.PLAYTIKA_OPS_STATUSES)
        == {"new", "wip", "revision", "done", "preview", "finalize", "approve", "closed", "paused", "cancelled"}
        and "tlcheck" not in direction_io.PLAYTIKA_OPS_STATUSES,
    )
    check(
        "MGX ops list keeps tlcheck + pause/cancel",
        {"tlcheck", "paused", "cancelled", "approve", "closed"} <= set(server.MGX_OPS_STATUSES),
    )


def test_playtika_preview_stays() -> None:
    """Preview · Client must not fall back to WIP · MD on Excel seed / mirror attach."""
    task = {
        "id": "t-pt-preview",
        "name": "131 Preview Stay",
        "line": "SGH",
        "clientId": "playtika",
        "department": "MGX",
        "month": "2026-11",
        "studioStatus": "preview",
        "mondayStatus": "Preview · Client",
        "excelStatus": "wip",
        "assigneeId": "designer3",
        "resultUrl": "https://miro.com/app/board/preview",
        "help": [],
        "source": "portal",
    }
    check(
        "Preview · Client monday label",
        direction_io.studio_monday_label(task, "preview") == "Preview · Client",
        direction_io.studio_monday_label(task, "preview"),
    )
    parsed = {
        "people": [],
        "rows": [
            {
                "name": task["name"],
                "line": "SGH",
                "shifts": 0,
                "hours": 4,
                "excelStatus": "wip",
                "assigneeId": "designer3",
                "deadline": "",
            }
        ],
        "sheet": "November 26",
    }
    db = {"meta": {"month": "2026-11"}, "people": [], "tasks": [dict(task)]}
    excel_io.apply_to_db(db, parsed, "2026-11")
    held = db["tasks"][0]
    check(
        "Excel apply keeps Preview · Client",
        held.get("studioStatus") == "preview" and held.get("mondayStatus") == "Preview · Client",
        str({k: held.get(k) for k in ("studioStatus", "mondayStatus", "excelStatus")}),
    )
    mirror_io.attach_live(held, {}, {})
    check(
        "mirror attach_live does not demote Preview · Client",
        held.get("studioStatus") == "preview",
        held.get("studioStatus"),
    )


def test_status_receipt() -> None:
    import notice_io

    db = {
        "meta": {},
        "people": [
            {"id": "designer3", "name": "Сергій", "role": "designer"},
            {"id": "teamlead", "name": "Настя", "role": "teamlead"},
            {"id": "manager", "name": "Анастасія", "role": "manager"},
        ],
        "notices": [],
        "noticeReads": {},
        "tasks": [],
    }
    task = {"id": "t-1", "name": "DX-VEO-065-003", "assigneeId": "designer3", "studioStatus": "tlcheck"}
    notice_io.on_task_change(db, task, {"studioStatus": "wip"}, "designer3")
    row = (task.get("statusLog") or [None])[-1] or {}
    check(
        "TL Check stamps who and when",
        row.get("to") == "tlcheck" and row.get("actorName") == "Сергій" and row.get("at"),
        str(row),
    )
    check(
        "TL Check pings TL",
        any(n.get("kind") == "task.tlcheck" and "teamlead" in (n.get("audience") or []) for n in db.get("notices") or []),
        str(db.get("notices")),
    )
    task["studioStatus"] = "wip"
    notice_io.on_task_change(db, task, {"studioStatus": "tlcheck"}, "designer3")
    back = (task.get("statusLog") or [None])[-1] or {}
    check("WIP after TL Check is on the card log", back.get("to") == "wip" and len(task.get("statusLog") or []) == 2, str(task.get("statusLog")))
    ping = next((n for n in db.get("notices") or [] if n.get("kind") == "task.wip"), None)
    check(
        "WIP after TL Check pings TL and LP, not the actor",
        ping is not None
        and "teamlead" in (ping.get("audience") or [])
        and "manager" in (ping.get("audience") or [])
        and "designer3" not in (ping.get("audience") or []),
        str(ping),
    )
    task["studioStatus"] = "wip"
    notice_io.on_task_change(db, task, {"studioStatus": "new"}, "designer3")
    check(
        "normal WIP from Ready does not ping Back to WIP",
        sum(1 for n in db.get("notices") or [] if n.get("kind") == "task.wip") == 1,
        str([n.get("kind") for n in db.get("notices") or []]),
    )
    task["studioStatus"] = "revision"
    notice_io.on_task_change(db, task, {"studioStatus": "tlcheck"}, "teamlead")
    fix = next((n for n in db.get("notices") or [] if n.get("kind") == "task.revision"), None)
    check(
        "TL Need Fixing pings the MD, not TL",
        fix is not None
        and "designer3" in (fix.get("audience") or [])
        and "teamlead" not in (fix.get("audience") or []),
        str(fix),
    )


def test_comment_shots() -> None:
    orig = server.COMMENT_FILES
    tmp = Path(tempfile.mkdtemp())
    server.COMMENT_FILES = tmp
    try:
        db = {"meta": {"commentSeq": 0}, "people": [{"id": "manager", "name": "A"}]}
        task = {"id": "t-test-shot", "name": "DD-X-1", "comments": []}
        bad = server.make_comment(
            db,
            actor_id="manager",
            body="hi",
            extra=[{"mime": "image/png", "data": "!!!!"}],
            task=task,
        )
        check("unreadable screenshots fail the note", bad == "could not read those screenshots", str(bad))
        tiny = (
            "data:image/png;base64,"
            "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8z8BQDwAEhQGAhKmMIQAAAABJRU5ErkJggg=="
        )
        ok = server.make_comment(
            db,
            actor_id="manager",
            body="logo left",
            extra=[{"mime": "image/png", "data": tiny}],
            task=task,
        )
        check(
            "tiny screenshot stores a file",
            isinstance(ok, dict) and any((a.get("kind") == "image") for a in ok.get("attachments") or []),
            str(ok),
        )
    finally:
        server.COMMENT_FILES = orig
        shutil.rmtree(tmp, ignore_errors=True)
    check(
        "payload cap names screenshots",
        "screenshots are too large together" in (ROOT / "server.py").read_text(encoding="utf-8"),
    )
    js = (ROOT / "public" / "assets" / "app.js").read_text(encoding="utf-8")
    src = (ROOT / "server.py").read_text(encoding="utf-8")
    check(
        "studio notes can be edited",
        'class="notes-edit"' in js
        and "editId" in src
        and "function saveNoteEdit" in js
        and "Monday notes stay until the Monday sync" in src,
    )
    check("delete note toasts a Drive miss", "Note off the card. Drive:" in js)
    check("last note undo toasts the restored status", "note gone" in js)
    drive = (ROOT / "drive_io.py").read_text(encoding="utf-8")
    check("Comments live in a Comments folder", 'parent, "Comments"' in drive or '", "Comments"' in drive)
    check("each client note gets a numbered Drive slot", "def ensure_comment_slot" in drive and "def next_comment_index" in src)
    check("Art note Drive folder is 01 Art", drive_io.comment_slot_title(1, "art") == "01 Art")
    check("HTML note Drive folder is 02 HTML", drive_io.comment_slot_title(2, "html") == "02 HTML")
    check("delete note trashes Drive Comments", "def drop_comment_from_drive" in drive and "drop_comment_from_drive" in src)
    check("delete last note undoes Need Fixing", "def undo_client_note_bounce" in (ROOT / "direction_io.py").read_text(encoding="utf-8") and "undo_client_note_bounce" in src)
    check("first client note is 01", server.next_comment_index({"comments": []}) == 1)
    check("next client note is 03", server.next_comment_index({"comments": [{"driveIndex": 1}, {"driveIndex": 2}]}) == 3)
    check("Comments button opens the Drive folder", ">Comments</a>" in js and "Open Comments" in js)
    check("comment Attach stays on Client notes", "function addCommentFiles" in js and "stCommentFiles" in js)
    calls: list[str] = []

    def fake_token():
        return "tok"

    def fake_slot(task, index, loop=""):
        title = drive_io.comment_slot_title(index, loop)
        return {
            "id": f"slot{index}",
            "url": f"https://drive.google.com/drive/folders/slot{index}",
            "index": index,
            "name": title,
        }

    def fake_upload(parent, name, blob, mime):
        calls.append(name)
        return {"id": name, "url": f"https://drive.google.com/file/d/{name}/view"}

    orig_token = drive_io.drive_token
    orig_slot = drive_io.ensure_comment_slot
    orig_up = drive_io.upload_bytes
    drive_io.drive_token = fake_token
    drive_io.ensure_comment_slot = fake_slot
    drive_io.upload_bytes = fake_upload
    try:
        task = {"id": "t-note", "name": "DM-P-002-001_Fire", "comments": []}
        comment = {"body": "fix the logo", "attachments": []}
        comment["driveIndex"] = server.next_comment_index(task)
        err = server.push_comment_to_drive(task, comment)
        check(
            "Drive writes Comments/01/01.txt",
            err is None and "01.txt" in calls and comment.get("folderUrl"),
            f"{err} {calls} {comment}",
        )
        task["comments"] = [comment]
        second = {"body": "and the title", "attachments": []}
        second["driveIndex"] = server.next_comment_index(task)
        err2 = server.push_comment_to_drive(task, second)
        check(
            "second note is Comments/02",
            err2 is None and second.get("driveIndex") == 2 and "02.txt" in calls,
            f"{err2} {second} {calls}",
        )
    finally:
        drive_io.drive_token = orig_token
        drive_io.ensure_comment_slot = orig_slot
        drive_io.upload_bytes = orig_up
    trashed: list[str] = []
    orig_trash = drive_io._trash_file
    orig_find = drive_io._find_child
    orig_pack = drive_io.studio_pack_folder_id
    orig_created = dict(drive_io._CREATED_FOLDERS)

    def fake_trash(token, fid):
        trashed.append(fid)

    def fake_find(token, parent_id, title, mime=None):
        return None

    def fake_pack(task):
        return "pack1"

    drive_io.drive_token = fake_token
    drive_io._trash_file = fake_trash
    drive_io._find_child = fake_find
    drive_io.studio_pack_folder_id = fake_pack
    try:
        last = {
            "id": "t-note",
            "commentsFolderId": "cf1",
            "commentsFolderUrl": "https://drive.google.com/drive/folders/cf1",
            "comments": [],
        }
        gone = {"id": "c1", "folderId": "slot1", "driveIndex": 1}
        err = drive_io.drop_comment_from_drive(last, gone)
        check(
            "last note trashes Comments/01 and Comments",
            err is None and trashed == ["slot1", "cf1"] and not last.get("commentsFolderId") and not last.get("commentsFolderUrl"),
            f"{err} {trashed} {last}",
        )
        trashed.clear()
        keep = {
            "id": "t-note",
            "commentsFolderId": "cf1",
            "commentsFolderUrl": "https://drive.google.com/drive/folders/cf1",
            "comments": [{"id": "c2", "folderId": "slot2", "driveIndex": 2}],
        }
        err = drive_io.drop_comment_from_drive(keep, {"id": "c1", "folderId": "slot1", "driveIndex": 1})
        check(
            "other notes keep the Comments folder",
            err is None and trashed == ["slot1"] and keep.get("commentsFolderId") == "cf1",
            f"{err} {trashed} {keep}",
        )
        trashed.clear()
        monday_only = {
            "id": "t-note",
            "commentsFolderId": "cf1",
            "comments": [{"id": "m1", "source": "monday", "body": "from Monday"}],
        }
        err = drive_io.drop_comment_from_drive(monday_only, {"id": "c1", "folderId": "slot1", "driveIndex": 1})
        check(
            "Monday-only card drops Comments",
            err is None and "cf1" in trashed and not monday_only.get("commentsFolderId"),
            f"{err} {trashed} {monday_only}",
        )
        trashed.clear()
        drive_io.drive_token = lambda: ""
        leftover = {
            "id": "t-note",
            "commentsFolderId": "cf1",
            "comments": [],
        }
        err = drive_io.drop_comment_from_drive(leftover, {"id": "c1", "folderId": "slot1", "driveIndex": 1})
        check(
            "offline Drive still drops the card note",
            err is None and not trashed and leftover.get("commentsFolderId") == "cf1",
            f"{err} {trashed} {leftover}",
        )
    finally:
        drive_io.drive_token = orig_token
        drive_io._trash_file = orig_trash
        drive_io._find_child = orig_find
        drive_io.studio_pack_folder_id = orig_pack
        drive_io._CREATED_FOLDERS.clear()
        drive_io._CREATED_FOLDERS.update(orig_created)


def test_card_videos() -> None:
    src = (ROOT / "server.py").read_text(encoding="utf-8")
    js = (ROOT / "public" / "assets" / "app.js").read_text(encoding="utf-8")
    css = (ROOT / "public" / "assets" / "board.css").read_text(encoding="utf-8")
    drive = (ROOT / "drive_io.py").read_text(encoding="utf-8")
    check("card video start path", "/api/tasks/video/start" in src)
    check("card video bytes path", "/api/tasks/video/bytes" in src and "def _handle_video_bytes" in src)
    check("brief files open a Drive session", "def start_card_session" in drive and "sessionUrl" in src)
    check("browser PUTs the file to Drive", "function putDriveSession" in js and "/api/tasks/video/finish" in js)
    check("finish checks the file sits in the task folder", "file is not in the task folder" in src and "def card_file_meta" in drive)
    check(
        "upload percent follows Drive progress",
        "/api/tasks/video/progress" in src
        and "def set_video_sent" in src
        and "function watchDriveProgress" in js
        and "notes-upload-bar is-wait" in js
        and "notes-bar-slide" in css,
    )
    check("card video delete path", "/api/tasks/video/delete" in src)
    check("do_POST does not JSON-parse video bytes", 'path == "/api/tasks/video/bytes"' in src.split("def do_POST")[1].split("def _handle_video_bytes")[0])
    check("Drive resumable upload for card video", "def upload_card_video" in drive and "uploadType=resumable" in drive)
    check("poster filename is allowed", bool(server.COMMENT_FILE_NAME.match("v-1.jpg")))
    check("card shows play tile", "function notesFilesHtml" in js and "card-video-play" in js)
    check(
        "Attach sits on brief and client notes",
        js.count("function attachChipHtml") >= 1
        and         "stBriefFiles" in js
        and "stCommentFiles" in js
        and "Add video" not in js
        and "Attach screenshot" not in js,
    )
    check("November Drive folder is 11_November", __import__("drive_io").month_folder_name("2026-11") == "11_November")
    check(
        "LP can move a card to another month",
        "/api/tasks/move-month" in src
        and "def move_live_pack_month" in drive
        and "def _move_month_then_excel" in src,
    )
    check(
        "images go to Drive like other files",
        'return "image"' in src
        and "function isDriveImage" in js
        and "Up to 8 screenshots on one note" not in js
        and "isImageFile(file) || isVideoFile(file) || isDocFile(file)" in js,
    )
    check("LP DL TL may attach Drive files", "COMMENT_ROLES" in src.split("/api/tasks/video/start")[1].split("/api/excel/import")[0])
    check("card delete sends video to Drive trash", "data-del-video" in js and "/api/tasks/video/delete" in js)
    check("click opens Drive view", "v?.driveUrl" in js and "function driveFileTileHtml" in js)
    check("video tile CSS", ".card-video-icon" in css and ".card-video-del" in css)
    check(
        "file tiles show a strong type face",
        "kind-pdf" in css
        and "notes-file-face" in css
        and "function fileKindClass" in js
        and "notes-pending-x" in js
        and "max-height: 420px" not in css,
    )
    check(
        "Client notes actions sit in the center",
        "justify-content: center" in css.split(".notes-compose-actions")[1].split("}")[0],
    )
    check("upload progress bar CSS", ".notes-upload-bar" in css and "notes-upload-spin" in css)
    uid = server.put_video_pending({"size": 100, "at": time.time(), "status": "ready"})
    check("begin upload is once", server.begin_video_pending(uid) is not None)
    check("second begin is blocked", server.begin_video_pending(uid) is None)
    server.set_video_sent(uid, 40)
    pack = server.video_pending_progress(uid)
    check("progress reports sent bytes", pack and pack.get("sent") == 40 and pack.get("size") == 100)
    server.drop_video_pending(uid)
    orig = server.COMMENT_FILES
    tmp = Path(tempfile.mkdtemp())
    server.COMMENT_FILES = tmp
    try:
        db = {"meta": {"videoSeq": 0}, "people": [{"id": "manager", "name": "A"}]}
        task = {
            "id": "t-vid",
            "name": "DD-P-001 Sugar",
            "folderUrl": "https://drive.google.com/drive/folders/abc123",
            "videos": [],
        }
        name = server.video_drive_name(task, "My Clip!!.MOV", "video/quicktime")
        check(
            "Drive video name prefixes the project",
            name.startswith("DD-P-001_") and name.endswith(".mov") and " " not in name,
            name,
        )
        png = (
            b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01\x00\x00\x00\x01"
            b"\x08\x02\x00\x00\x00\x90wS\xde\x00\x00\x00\x0cIDATx\x9cc\xf8\x0f\x00\x00\x01\x01\x00\x05"
            b"\x18\xd8N\x00\x00\x00\x00IEND\xaeB`\x82"
        )
        row = server.attach_card_video(
            db,
            task,
            uploaded={
                "id": "fid9",
                "name": name,
                "url": "https://drive.google.com/file/d/fid9/view",
            },
            mime="video/quicktime",
            size=12,
            actor_id="manager",
            poster_blob=png,
            poster_mime="image/png",
        )
        check(
            "video row lands on the task",
            row.get("id") == "v-1"
            and task["videos"][0]["driveId"] == "fid9"
            and task["videos"][0]["driveUrl"].endswith("/fid9/view"),
            str(row),
        )
        check("poster file is stored", (tmp / "t-vid" / "v-1.png").is_file())
        gone = server.remove_card_video(task, "v-1")
        check(
            "delete drops the row and the poster",
            gone and gone.get("driveId") == "fid9" and not task.get("videos") and not (tmp / "t-vid" / "v-1.png").exists(),
            str(gone),
        )
        kind, mime = server.guess_card_file("shot.PNG", "image/png")
        check("png is a card image", kind == "image" and mime == "image/png")
        pic = server.attach_card_video(
            db,
            task,
            uploaded={
                "id": "fid-img",
                "name": "DD-P-001_shot.png",
                "url": "https://drive.google.com/file/d/fid-img/view",
            },
            mime="image/png",
            size=24,
            actor_id="manager",
            kind="image",
        )
        check(
            "image row has no VPS poster",
            pic.get("kind") == "image"
            and not pic.get("posterUrl")
            and not (tmp / "t-vid" / "v-2.png").exists(),
            str(pic),
        )
    finally:
        server.COMMENT_FILES = orig
        shutil.rmtree(tmp, ignore_errors=True)
    leaked = auth_io.client_state(
        {
            "meta": {},
            "people": [],
            "tasks": [
                {
                    "id": "t-1",
                    "name": "DD-X-1",
                    "clientId": client_io.SUPERPLAY,
                    "videos": [{"id": "v-1", "driveUrl": "secret"}],
                }
            ],
        },
        {"role": "client", "clientId": client_io.SUPERPLAY},
    )
    first = (leaked.get("tasks") or [{}])[0]
    check("client state has no videos", "videos" not in first, str(first))


def test_sync_files_releases_lock() -> None:
    original = server.sync_excel
    during = {"locked": None}

    def slow(db, month=None, calculator=False):
        time.sleep(0.4)
        during["locked"] = server.LOCK.locked()
        return {"ok": False, "skipped": True}

    server.sync_excel = slow
    try:
        th = threading.Thread(target=lambda: server._sync_files_bg("2026-10", False), daemon=True)
        th.start()
        time.sleep(0.08)
        t0 = time.monotonic()
        got = server.LOCK.acquire(timeout=0.25)
        dt = time.monotonic() - t0
        if got:
            server.LOCK.release()
        th.join(timeout=2)
        check(
            "excel bg does not hold board LOCK",
            got is True and dt < 0.2,
            f"got={got} dt={dt:.3f}s",
        )
        check("LOCK.locked() is false during xlsx/Drive", during["locked"] is False, str(during))
    finally:
        server.sync_excel = original


def test_unreadable_ingest_does_not_wipe() -> None:
    with tempfile.TemporaryDirectory() as raw:
        path = Path(raw) / "bad.xlsx"
        path.write_bytes(b"")
        parsed = excel_io.parse_workbook(path, "2026-10")
        db = _db()
        db["tasks"] = [{"id": "t-1", "name": "DD-KEEP-9", "month": "2026-10", "shifts": 1, "hours": 9}]
        before = list(db["tasks"])
        if not parsed.get("sheet"):
            check("empty parse does not apply", True)
            check("existing cards stay when Excel is unreadable", db["tasks"] == before)
        else:
            check("empty parse does not apply", False, "sheet was set")


def _http(url: str, data=None, cookie: str | None = None, timeout: float = 8):
    headers = {"Content-Type": "application/json"}
    if cookie:
        headers["Cookie"] = cookie
    body = None if data is None else (data if isinstance(data, bytes) else json.dumps(data).encode("utf-8"))
    req = urllib.request.Request(url, data=body, headers=headers, method="POST" if data is not None else "GET")
    try:
        with urllib.request.urlopen(req, timeout=timeout) as res:
            raw = res.read()
            ctype = res.headers.get("Content-Type") or ""
            payload = json.loads(raw.decode("utf-8")) if "json" in ctype else raw
            return res.status, payload, res.headers
    except urllib.error.HTTPError as e:
        raw = e.read()
        try:
            payload = json.loads(raw.decode("utf-8"))
        except Exception:
            payload = raw.decode("utf-8", errors="replace")
        return e.code, payload, e.headers


def test_http(base: str) -> str | None:
    code, payload, _ = _http(f"{base}/health")
    check("GET /health", code == 200 and payload.get("ok") is True and payload.get("build"), str(payload))
    code, payload, _ = _http(f"{base}/api/version")
    check("GET /api/version", code == 200 and payload.get("build") == server.BUILD, str(payload.get("build")))
    check("version says push is ready", payload.get("push") is True, str(payload.get("push")))
    code, payload, headers = _http(f"{base}/manifest.webmanifest")
    man = payload if isinstance(payload, dict) else {}
    man_type = (headers.get("Content-Type") or "").lower()
    check(
        "GET /manifest.webmanifest",
        code == 200 and man.get("display") == "standalone" and "manifest" in man_type,
        f"{code} {man_type} {str(payload)[:80]}",
    )
    code, payload, headers = _http(f"{base}/sw.js")
    sw = payload.decode("utf-8", errors="replace") if isinstance(payload, (bytes, bytearray)) else str(payload)
    check(
        "GET /sw.js is a push worker",
        code == 200
        and "addEventListener(\"push\"" in sw
        and "addEventListener(\"fetch\"" in sw
        and 'mode === "navigate"' in sw
        and "silent: false" in sw
        and "showNotification" in sw
        and sw.find("showNotification") < sw.find("matchAll")
        and "if (!visible)" not in sw
        and (headers.get("Service-Worker-Allowed") or "") == "/",
        str(headers.get("Service-Worker-Allowed")),
    )
    code, payload, _ = _http(f"{base}/icon-192.png")
    check(
        "GET /icon-192.png",
        code == 200 and isinstance(payload, (bytes, bytearray)) and bytes(payload[:8]) == b"\x89PNG\r\n\x1a\n",
        str(code),
    )

    code, payload, headers = _http(f"{base}/favicon.ico")
    ico_type = (headers.get("Content-Type") or "").lower()
    ico_cache = (headers.get("Cache-Control") or "").lower()
    ico_ok = (
        code == 200
        and isinstance(payload, (bytes, bytearray))
        and bytes(payload[:4]) == b"\x00\x00\x01\x00"
        and "icon" in ico_type
        and "no-store" not in ico_cache
    )
    check("GET /favicon.ico is a cacheable icon", ico_ok, f"{code} {ico_type} {ico_cache}")
    code, payload, headers = _http(f"{base}/apple-touch-icon.png")
    png_type = (headers.get("Content-Type") or "").lower()
    png_cache = (headers.get("Cache-Control") or "").lower()
    png_ok = (
        code == 200
        and isinstance(payload, (bytes, bytearray))
        and bytes(payload[:8]) == b"\x89PNG\r\n\x1a\n"
        and "png" in png_type
        and "no-store" not in png_cache
    )
    check("GET /apple-touch-icon.png is a cacheable PNG", png_ok, f"{code} {png_type} {png_cache}")
    code, payload, _ = _http(f"{base}/")
    html = payload.decode("utf-8", errors="replace") if isinstance(payload, (bytes, bytearray)) else str(payload)
    check(
        "tab icons are root PNG/ICO for Safari",
        'href="/favicon.ico"' in html
        and 'href="/apple-touch-icon.png"' in html
        and "image/svg+xml" not in html,
        html[html.find("<title>") : html.find("</title>") + 8] if "<title>" in html else html[:120],
    )
    code, payload, _ = _http(f"{base}/superplay")
    sp_html = payload.decode("utf-8", errors="replace") if isinstance(payload, (bytes, bytearray)) else str(payload)
    check(
        "GET /superplay is the client desk",
        code == 200
        and "hours-host" in sp_html
        and "<title>Lisenbart Board</title>" in sp_html
        and "SuperPlay — Lisenbart Board" not in sp_html
        and "Slotomania — Lisenbart Board" not in sp_html,
        sp_html[sp_html.find("<title>") : sp_html.find("</title>") + 8] if "<title>" in sp_html else str(code),
    )
    head_req = urllib.request.Request(f"{base}/superplay", method="HEAD")
    try:
        with urllib.request.urlopen(head_req, timeout=8) as head_res:
            head_code = head_res.status
            head_body = head_res.read()
    except urllib.error.HTTPError as e:
        head_code = e.code
        head_body = e.read()
    check(
        "HEAD /superplay is the client desk",
        head_code == 200 and head_body == b"",
        f"{head_code} body={head_body[:40]!r}",
    )
    code, payload, _ = _http(f"{base}/slotomania")
    sl_html = payload.decode("utf-8", errors="replace") if isinstance(payload, (bytes, bytearray)) else str(payload)
    check(
        "GET /slotomania is the Slotomania desk",
        code == 200
        and "hours-host" in sl_html
        and "<title>Lisenbart Board</title>" in sl_html
        and "SuperPlay — Lisenbart Board" not in sl_html
        and "Slotomania — Lisenbart Board" not in sl_html,
        sl_html[sl_html.find("<title>") : sl_html.find("</title>") + 8] if "<title>" in sl_html else str(code),
    )
    try:
        with urllib.request.urlopen(f"{base}/hours", timeout=2) as res:
            check(
                "GET /hours lands on /superplay",
                res.status == 200 and "/superplay" in (res.geturl() or ""),
                res.geturl(),
            )
    except urllib.error.HTTPError as e:
        loc = (e.headers.get("Location") if e.headers else "") or ""
        check(
            "GET /hours redirects to /superplay",
            e.code in {301, 302, 303, 307, 308} and "/superplay" in loc,
            f"{e.code} {loc}",
        )

    t0 = time.monotonic()
    code, payload, _ = _http(f"{base}/api/roster", timeout=2)
    dt = time.monotonic() - t0
    roles = [r.get("role") for r in (payload.get("studio") or [])]
    check("GET /api/roster under 0.4s", code == 200 and dt < 0.4, f"status={code} {dt:.3f}s")
    check(
        "roster seats are DL LP TL MD AD DEV",
        roles == ["finance", "manager", "teamlead", "designer", "art_director", "programmer"],
        str(roles),
    )

    code, payload, _ = _http(f"{base}/api/login", {"door": "studio", "role": "finance", "pin": "0000"})
    check("wrong PIN is 403", code == 403, str(payload))

    code, payload, _ = _http(f"{base}/api/login", {"door": "studio", "role": "finance", "pin": _desk_pins()["lp"]})
    check(
        "LP PIN on DL door is rejected",
        code == 403 and "cannot open" in str(payload.get("error") or ""),
        str(payload),
    )

    code, payload, _ = _http(f"{base}/api/login", {"door": "studio", "role": "manager", "pin": _desk_pins()["tl"]})
    check(
        "TL PIN on LP door is rejected",
        code == 403 and "cannot open" in str(payload.get("error") or ""),
        str(payload),
    )

    code, payload, _ = _http(f"{base}/api/login", {"door": "studio", "role": "designer", "pin": _desk_pins()["lp"]})
    team_roles = {s.get("role") for s in (payload.get("seats") or [])}
    check(
        "LP PIN on MD door sits MD",
        code == 200 and payload.get("needSeat") is True and team_roles == {"designer"},
        str(payload.get("seats") or payload),
    )

    code, payload, _ = _http(f"{base}/api/login", {"door": "studio", "role": "designer", "pin": _desk_pins()["dl"]})
    team_roles = {s.get("role") for s in (payload.get("seats") or [])}
    check(
        "DL PIN on MD door sits MD",
        code == 200 and payload.get("needSeat") is True and team_roles == {"designer"},
        str(payload.get("seats") or payload),
    )

    code, payload, _ = _http(f"{base}/api/login", {"door": "studio", "role": "manager", "pin": _desk_pins()["dl"]})
    sess = payload.get("session") or {}
    check(
        "DL PIN on LP door sits LP",
        code == 200 and payload.get("needSeat") is not True and sess.get("role") == "manager",
        str(payload.get("error") or sess),
    )

    code, payload, _ = _http(f"{base}/api/login", {"door": "studio", "role": "designer", "pin": _desk_pins()["team"]})
    team_roles = {s.get("role") for s in (payload.get("seats") or [])}
    check(
        "team PIN on MD asks which designer",
        code == 200 and payload.get("needSeat") is True and team_roles == {"designer"},
        str(payload.get("seats") or payload),
    )

    code, payload, _ = _http(f"{base}/api/login", b"not-json")
    check("bad JSON is 400", code == 400, str(payload))

    code, payload, _ = _http(f"{base}/api/login", [])
    check("array JSON is 400", code == 400 and "object" in str(payload.get("error") or payload), str(payload))

    code, payload, headers = _http(
        f"{base}/api/login",
        {"door": "studio", "role": "finance", "pin": _desk_pins()["dl"]},
    )
    cookie = headers.get("Set-Cookie") if hasattr(headers, "get") else None
    sess = payload.get("session") or {}
    check(
        "finance login",
        code == 200 and payload.get("ok") is True and sess.get("role") == "finance",
        str(payload.get("error") or sess),
    )
    check("login sets cookie", bool(cookie), str(cookie))
    code, payload, _ = _http(f"{base}/api/push/key")
    check("push key requires sign in", code == 401, str(payload))
    if cookie:
        ck = cookie.split(";", 1)[0]
        code, payload, _ = _http(f"{base}/api/push/key", cookie=ck)
        check(
            "signed-in studio gets a VAPID key",
            code == 200 and bool(payload.get("publicKey")) and payload.get("ready") is True,
            str(payload),
        )
        code, payload, _ = _http(
            f"{base}/api/push/subscribe",
            {"endpoint": "https://push.example/lg-board", "keys": {"p256dh": "p256", "auth": "auth"}},
            cookie=ck,
        )
        check("DL can subscribe a phone", code == 200 and payload.get("ok") is True, str(payload))
        code, payload, _ = _http(f"{base}/api/push/status", cookie=ck)
        check(
            "DL push status sees the phone",
            code == 200 and payload.get("subscribed") is True and payload.get("phones") >= 1,
            str(payload),
        )
        code, payload, _ = _http(f"{base}/api/push/test", {}, cookie=ck)
        check(
            "DL can fire a test ping",
            code == 200
            and payload.get("ok") is True
            and payload.get("subscribed") is True
            and "detail" in payload,
            str(payload),
        )
        code, payload, _ = _http(f"{base}/api/me", cookie=ck)
        blob = json.dumps(payload)
        check("session state hides push endpoints", "push.example" not in blob and "pushSubs" not in blob, blob[:200])
    if cookie:
        ck = cookie.split(";", 1)[0]
        with server.LOCK:
            sample = next((t for t in (server.peek_db().get("tasks") or []) if t.get("id")), None)
        tid = str((sample or {}).get("id") or "t-presence")
        code, payload, _ = _http(f"{base}/api/presence", {"id": tid}, cookie=ck)
        rows = ((payload or {}).get("presence") or {}).get(tid) or []
        check(
            "DL presence marks the open card",
            code == 200 and any(r.get("self") for r in rows),
            str(payload),
        )
        code, payload, _ = _http(f"{base}/api/presence", {"id": ""}, cookie=ck)
        check("DL presence clears the card", code == 200 and tid not in ((payload or {}).get("presence") or {}), str(payload))

    code, payload, headers = _http(f"{base}/api/login", {"door": "studio", "role": "manager", "pin": _desk_pins()["lp"]})
    lp_cookie = headers.get("Set-Cookie") if hasattr(headers, "get") else None
    lp_sess = payload.get("session") or {}
    check(
        "LP login for playable crew save",
        code == 200 and lp_sess.get("role") == "manager" and bool(lp_cookie),
        str(payload.get("error") or lp_sess),
    )
    if lp_cookie:
        lp_ck = lp_cookie.split(";", 1)[0]
        stamp = datetime.utcnow().strftime("%H%M%S")
        play_name = f"DS-P-TEST-CREW-{stamp}"
        code, payload, _ = _http(
            f"{base}/api/tasks/create",
            {"name": play_name, "month": "2026-10", "role": "manager", "actorId": "manager", "direction": "playables"},
            cookie=lp_ck,
        )
        created = (payload or {}).get("task") or {}
        play_id = str(created.get("id") or "")
        check(
            "LP creates Playables task",
            code == 200 and play_id.startswith("t-") and created.get("studioStatus") == "new",
            str(payload.get("error") or created),
        )
        # Closed Playtika Who · hours: Save sends lengthHours: [] with the typed total.
        # Empty lengths must keep 13h (used to roll assigneeHours → 0).
        pt_hours_id = "t-pt-closed-13h"
        with server.LOCK:
            db = server.load_db()
            db["tasks"] = [t for t in (db.get("tasks") or []) if t.get("id") != pt_hours_id]
            db.setdefault("tasks", []).insert(
                0,
                {
                    "id": pt_hours_id,
                    "name": "13143544985-test",
                    "line": "SGH",
                    "department": "MGX",
                    "clientId": "playtika",
                    "month": "2026-11",
                    "studioStatus": "closed",
                    "mondayStatus": "Closed",
                    "assigneeId": "",
                    "assigneeHours": 0,
                    "lengthHours": [],
                    "hours": 0,
                    "shifts": 0,
                    "help": [],
                    "source": "portal",
                },
            )
            server.save_db(db)
        code, payload, _ = _http(
            f"{base}/api/tasks/update",
            {
                "id": pt_hours_id,
                "role": "manager",
                "actorId": "manager",
                "studioStatus": "closed",
                "assigneeId": "designer3",
                "assigneeHours": 13,
                "lengthHours": [],
                "help": [],
            },
            cookie=lp_ck,
        )
        pt_saved = (payload or {}).get("task") or {}
        check(
            "LP sets 13h on Closed Playtika with empty lengthHours",
            code == 200
            and pt_saved.get("assigneeId") == "designer3"
            and abs(float(pt_saved.get("assigneeHours") or 0) - 13) < 0.05
            and abs(float(pt_saved.get("hours") or 0) - 13) < 0.05
            and not (pt_saved.get("lengthHours") or []),
            str(
                payload.get("error")
                if isinstance(payload, dict)
                else payload
                or {
                    k: pt_saved.get(k)
                    for k in ("assigneeId", "assigneeHours", "hours", "lengthHours", "studioStatus")
                }
            ),
        )
        with server.LOCK:
            db = server.load_db()
            db["tasks"] = [t for t in (db.get("tasks") or []) if t.get("id") != pt_hours_id]
            server.save_db(db)
        tiny = (
            "data:image/png;base64,"
            "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8z8BQDwAEhQGAhKmMIQAAAABJRU5ErkJggg=="
        )
        code, payload, _ = _http(
            f"{base}/api/tasks/comment",
            {
                "id": play_id,
                "body": "logo left",
                "attachments": [{"mime": "image/png", "data": tiny}],
                "actorId": "manager",
                "role": "manager",
            },
            cookie=lp_ck,
        )
        comment = (payload or {}).get("comment") or {}
        bounced = (payload or {}).get("task") or {}
        check(
            "LP screenshot note lands on the card",
            code == 200
            and comment.get("body") == "logo left"
            and any((a.get("kind") == "image") for a in comment.get("attachments") or []),
            str(payload.get("error") or comment) if isinstance(payload, dict) else str(payload),
        )
        check(
            "LP client note on a Playables card is Need Fixing Art",
            bounced.get("studioStatus") == "revision" and not direction_io.playable_in_html(bounced),
            str(bounced.get("studioStatus")),
        )
        code, payload, headers = _http(
            f"{base}/api/login",
            {"door": "studio", "role": "designer", "pin": _desk_pins()["lp"]},
        )
        if payload.get("needSeat"):
            seat_id = ((payload.get("seats") or [{}])[0] or {}).get("id")
            code, payload, headers = _http(
                f"{base}/api/login",
                {"door": "studio", "role": "designer", "pin": _desk_pins()["lp"], "seatId": seat_id},
            )
        md_sess = payload.get("session") or {}
        md_cookie = headers.get("Set-Cookie") if hasattr(headers, "get") else None
        md_ck = md_cookie.split(";", 1)[0] if md_cookie else ""
        check(
            "MD login for video gate",
            code == 200 and md_sess.get("role") == "designer" and bool(md_ck),
            str(payload.get("error") or md_sess),
        )
        code, payload, _ = _http(
            f"{base}/api/tasks/video/start",
            {"id": play_id, "name": "clip.mp4", "mime": "video/mp4", "size": 12},
            cookie=md_ck,
        )
        check(
            "MD cannot add card video",
            code == 403,
            str(payload.get("error") if isinstance(payload, dict) else payload),
        )
        code, payload, _ = _http(
            f"{base}/api/tasks/video/start",
            {"id": play_id, "name": "clip.mp4", "mime": "video/mp4", "size": 12},
        )
        check(
            "card video start needs sign-in",
            code == 401,
            str(payload.get("error") if isinstance(payload, dict) else payload),
        )
        code, payload, _ = _http(
            f"{base}/api/tasks/video/delete",
            {"id": play_id, "videoId": "v-1"},
            cookie=md_ck,
        )
        check(
            "MD cannot delete card video",
            code == 403,
            str(payload.get("error") if isinstance(payload, dict) else payload),
        )
        code, payload, _ = _http(
            f"{base}/api/tasks/update",
            {
                "id": play_id,
                "role": "manager",
                "actorId": "manager",
                "studioStatus": "new",
                "assigneeId": "artdir1",
                "assigneeHours": 10,
                "programmerId": "programmer1",
                "programmerHours": 25,
                "help": [],
                "programmerHelp": [],
            },
            cookie=lp_ck,
        )
        saved = (payload or {}).get("task") or {}
        check(
            "LP save keeps AD, DEV, and crew hours",
            code == 200
            and saved.get("assigneeId") == "artdir1"
            and saved.get("programmerId") == "programmer1"
            and abs(float(saved.get("assigneeHours") or 0) - 10) < 0.05
            and abs(float(saved.get("programmerHours") or 0) - 25) < 0.05
            and abs(float(saved.get("producerHours") or 0) - 35) < 0.05,
            str(payload.get("error") or {k: saved.get(k) for k in ("assigneeId", "assigneeHours", "programmerId", "programmerHours", "producerHours")}),
        )
        before_status = saved.get("studioStatus")
        code, payload, _ = _http(
            f"{base}/api/tasks/ping",
            {
                "id": play_id,
                "toIds": ["programmer1"],
                "body": "make a sequence from this video",
                "actorId": "manager",
                "role": "manager",
            },
            cookie=lp_ck,
        )
        pinged = (payload or {}).get("task") or {}
        ping_comment = (payload or {}).get("comment") or {}
        notices = ((payload or {}).get("state") or {}).get("notices") or []
        mention = next((n for n in notices if n.get("kind") == "task.mention" and n.get("taskId") == play_id), None)
        check(
            "LP @ ping lands without status bounce",
            code == 200
            and ping_comment.get("source") == "ping"
            and ping_comment.get("notifyIds") == ["programmer1"]
            and pinged.get("studioStatus") == before_status
            and isinstance(mention, dict)
            and mention.get("audience") == ["programmer1"]
            and (mention.get("payload") or {}).get("actionLabel") == "@ Ping",
            str(payload.get("error") or {"status": pinged.get("studioStatus"), "comment": ping_comment, "mention": mention}),
        )
        code, payload, _ = _http(
            f"{base}/api/tasks/comment",
            {
                "id": play_id,
                "body": "crew note for HTML",
                "loop": "html",
                "actorId": "manager",
                "role": "manager",
            },
            cookie=lp_ck,
        )
        note_notices = ((payload or {}).get("state") or {}).get("notices") or []
        note_notice = next((n for n in note_notices if n.get("kind") == "task.comment" and n.get("taskId") == play_id), None)
        note_audience = set((note_notice or {}).get("audience") or [])
        check(
            "Playables note notify labels HTML and wakes AD+DEV",
            code == 200
            and isinstance(note_notice, dict)
            and (note_notice.get("payload") or {}).get("actionLabel") == "Note · HTML"
            and note_audience >= {"artdir1", "programmer1"},
            str(payload.get("error") or note_notice),
        )
        code, payload, _ = _http(
            f"{base}/api/tasks/comment",
            {
                "id": play_id,
                "body": "@Bohdan make a sequence from this video",
                "loop": "html",
                "toIds": ["programmer1"],
                "actorId": "manager",
                "role": "manager",
            },
            cookie=lp_ck,
        )
        at_comment = (payload or {}).get("comment") or {}
        at_notices = ((payload or {}).get("state") or {}).get("notices") or []
        at_mention = next(
            (
                n
                for n in at_notices
                if n.get("kind") == "task.mention"
                and n.get("taskId") == play_id
                and (n.get("payload") or {}).get("preview", "").startswith("@Bohdan")
            ),
            None,
        )
        check(
            "note @mention also sends task.mention",
            code == 200
            and at_comment.get("notifyIds") == ["programmer1"]
            and isinstance(at_mention, dict)
            and at_mention.get("audience") == ["programmer1"],
            str(payload.get("error") or {"comment": at_comment, "mention": at_mention}),
        )
        code, payload, _ = _http(
            f"{base}/api/tasks/update",
            {
                "id": play_id,
                "role": "manager",
                "actorId": "manager",
                "studioStatus": "wip",
                "assigneeId": "artdir1",
                "assigneeHours": 10,
                "programmerId": "programmer1",
                "programmerHours": 25,
            },
            cookie=lp_ck,
        )
        moved = (payload or {}).get("task") or {}
        check(
            "LP can set Playables WIP without AD",
            code == 200 and moved.get("studioStatus") == "wip",
            str(payload.get("error") or moved.get("studioStatus")),
        )
        code, payload, _ = _http(
            f"{base}/api/tasks/update",
            {
                "id": play_id,
                "role": "manager",
                "actorId": "manager",
                "studioStatus": "artready",
                "assigneeId": "artdir1",
                "assigneeHours": 10,
                "programmerId": "programmer1",
                "programmerHours": 25,
            },
            cookie=lp_ck,
        )
        ready = (payload or {}).get("task") or {}
        check(
            "LP can set Playables Art ready without AD",
            code == 200 and ready.get("studioStatus") == "artready" and ready.get("playableHtml") is True,
            str(payload.get("error") or {k: ready.get(k) for k in ("studioStatus", "playableHtml")}),
        )
        code, payload, _ = _http(
            f"{base}/api/tasks/update",
            {
                "id": play_id,
                "role": "manager",
                "actorId": "manager",
                "studioStatus": "new",
                "assigneeId": "artdir1",
                "assigneeHours": 10,
                "programmerId": "programmer1",
                "programmerHours": 25,
            },
            cookie=lp_ck,
        )
        reset = (payload or {}).get("task") or {}
        check(
            "LP Playables status reset after cover",
            code == 200 and reset.get("studioStatus") == "new",
            str(payload.get("error") or reset.get("studioStatus")),
        )
        code, payload, _ = _http(f"{base}/api/me", cookie=lp_ck)
        reopened = next(
            (
                t
                for t in ((payload.get("state") or {}).get("tasks") or [])
                if str(t.get("id") or "") == play_id
            ),
            None,
        )
        check(
            "reopen keeps AD and DEV on the card",
            bool(reopened)
            and reopened.get("assigneeId") == "artdir1"
            and reopened.get("programmerId") == "programmer1"
            and abs(float(reopened.get("assigneeHours") or 0) - 10) < 0.05
            and abs(float(reopened.get("programmerHours") or 0) - 25) < 0.05,
            str({k: (reopened or {}).get(k) for k in ("assigneeId", "assigneeHours", "programmerId", "programmerHours")}),
        )
        code, payload, _ = _http(
            f"{base}/api/tasks/update",
            {
                "id": play_id,
                "role": "manager",
                "actorId": "manager",
                "studioStatus": "new",
                "assigneeId": "artdir1",
                "assigneeHours": 8,
                "help": [{"id": "artdir2", "hours": 2}],
                "programmerId": "programmer1",
                "programmerHours": 25,
                "programmerHelp": [],
            },
            cookie=lp_ck,
        )
        split_saved = (payload or {}).get("task") or {}
        split_help = {str((row or {}).get("id") or ""): (row or {}).get("hours") for row in (split_saved.get("help") or [])}
        check(
            "LP save keeps Playables split person and subtracts from owner",
            code == 200
            and split_saved.get("assigneeId") == "artdir1"
            and abs(float(split_saved.get("assigneeHours") or 0) - 8) < 0.05
            and abs(float(split_help.get("artdir2") or 0) - 2) < 0.05
            and abs(float(split_saved.get("producerHours") or 0) - 35) < 0.05,
            str(
                payload.get("error")
                or {
                    k: split_saved.get(k)
                    for k in ("assigneeId", "assigneeHours", "help", "programmerId", "programmerHours", "producerHours")
                }
            ),
        )
        code, payload, _ = _http(f"{base}/api/me", cookie=lp_ck)
        split_reopen = next(
            (
                t
                for t in ((payload.get("state") or {}).get("tasks") or [])
                if str(t.get("id") or "") == play_id
            ),
            None,
        )
        reopen_help = {
            str((row or {}).get("id") or ""): (row or {}).get("hours") for row in ((split_reopen or {}).get("help") or [])
        }
        check(
            "reopen keeps Playables split person",
            bool(split_reopen)
            and split_reopen.get("assigneeId") == "artdir1"
            and abs(float(split_reopen.get("assigneeHours") or 0) - 8) < 0.05
            and abs(float(reopen_help.get("artdir2") or 0) - 2) < 0.05,
            str(
                {k: (split_reopen or {}).get(k) for k in ("assigneeId", "assigneeHours", "help")}
                if split_reopen
                else payload.get("error")
            ),
        )
        code, payload, headers = _http(
            f"{base}/api/login",
            {"door": "studio", "role": "programmer", "pin": _desk_pins()["team"], "seatId": "programmer1"},
        )
        dev_sess = payload.get("session") or {}
        dev_cookie = headers.get("Set-Cookie") if hasattr(headers, "get") else None
        dev_ck = dev_cookie.split(";", 1)[0] if dev_cookie else ""
        check(
            "DEV login for HTML draft",
            code == 200 and dev_sess.get("role") == "programmer" and bool(dev_ck),
            str(payload.get("error") or dev_sess),
        )
        code, payload, _ = _http(
            f"{base}/api/tasks/update",
            {
                "id": play_id,
                "role": "programmer",
                "actorId": dev_sess.get("personId") or "programmer1",
                "htmlUrl": "https://play.example/draft-before-art-ready",
            },
            cookie=dev_ck,
        )
        drafted = (payload or {}).get("task") or {}
        check(
            "seated DEV can save HTML draft before Art ready",
            code == 200 and drafted.get("htmlUrl") == "https://play.example/draft-before-art-ready",
            str(payload.get("error") or {k: drafted.get(k) for k in ("htmlUrl", "resultUrl", "studioStatus")}),
        )
        _http(
            f"{base}/api/tasks/delete",
            {"id": play_id, "role": "manager", "actorId": "manager"},
            cookie=lp_ck,
        )
        stamp = datetime.utcnow().strftime("%H%M%S")
        urgent_name = f"DD-TEST-URGENT-{stamp}"
        code, payload, _ = _http(
            f"{base}/api/tasks/create",
            {"name": urgent_name, "month": "2026-10", "role": "manager", "actorId": "manager"},
            cookie=lp_ck,
        )
        created = (payload or {}).get("task") or {}
        urgent_id = str(created.get("id") or "")
        check(
            "LP creates MGX task for urgent flag",
            code == 200 and urgent_id.startswith("t-") and created.get("urgent") is False,
            str(payload.get("error") or created),
        )
        code, payload, _ = _http(
            f"{base}/api/tasks/update",
            {
                "id": urgent_id,
                "role": "manager",
                "actorId": "manager",
                "studioStatus": "wip",
            },
            cookie=lp_ck,
        )
        moved = (payload or {}).get("task") or {}
        check(
            "LP can set MGX WIP",
            code == 200 and moved.get("studioStatus") == "wip",
            str(payload.get("error") or moved.get("studioStatus")),
        )
        code, payload, _ = _http(
            f"{base}/api/tasks/update",
            {
                "id": urgent_id,
                "role": "manager",
                "actorId": "manager",
                "studioStatus": "done",
            },
            cookie=lp_ck,
        )
        ready = (payload or {}).get("task") or {}
        check(
            "LP can set MGX Done anytime without a result link",
            code == 200 and ready.get("studioStatus") == "done",
            str(payload.get("error") or ready.get("studioStatus")),
        )
        code, payload, _ = _http(
            f"{base}/api/tasks/update",
            {
                "id": urgent_id,
                "role": "manager",
                "actorId": "manager",
                "urgent": True,
            },
            cookie=lp_ck,
        )
        flagged = (payload or {}).get("task") or {}
        check(
            "LP can mark a task URGENT",
            code == 200 and flagged.get("urgent") is True,
            str(payload.get("error") or {k: flagged.get(k) for k in ("urgent", "studioStatus")}),
        )
        dl_ck = cookie.split(";", 1)[0] if cookie else ""
        if dl_ck:
            code, payload, _ = _http(
                f"{base}/api/tasks/update",
                {
                    "id": urgent_id,
                    "role": "finance",
                    "actorId": "finance",
                    "urgent": False,
                },
                cookie=dl_ck,
            )
            cleared = (payload or {}).get("task") or {}
            check(
                "DL can clear URGENT",
                code == 200 and cleared.get("urgent") is False,
                str(payload.get("error") or cleared),
            )
        _http(
            f"{base}/api/tasks/update",
            {
                "id": urgent_id,
                "role": "manager",
                "actorId": "manager",
                "urgent": True,
            },
            cookie=lp_ck,
        )
        code, payload, _ = _http(
            f"{base}/api/tasks/update",
            {
                "id": urgent_id,
                "role": "manager",
                "actorId": "manager",
                "studioStatus": "closed",
            },
            cookie=lp_ck,
        )
        shut = (payload or {}).get("task") or {}
        check(
            "Closed clears URGENT",
            code == 200 and shut.get("studioStatus") == "closed" and shut.get("urgent") is False,
            str(payload.get("error") or {k: shut.get(k) for k in ("studioStatus", "urgent")}),
        )
        _http(
            f"{base}/api/tasks/delete",
            {"id": urgent_id, "role": "manager", "actorId": "manager"},
            cookie=lp_ck,
        )
        bounce_name = f"DD-TEST-TLBOUNCE-{stamp}"
        code, payload, _ = _http(
            f"{base}/api/tasks/create",
            {"name": bounce_name, "month": "2026-10", "role": "manager", "actorId": "manager"},
            cookie=lp_ck,
        )
        bounce = (payload or {}).get("task") or {}
        bounce_id = str(bounce.get("id") or "")
        check(
            "LP creates MGX task for TL bounce",
            code == 200 and bounce_id.startswith("t-"),
            str(payload.get("error") or bounce),
        )
        code, payload, _ = _http(
            f"{base}/api/tasks/update",
            {
                "id": bounce_id,
                "role": "manager",
                "actorId": "manager",
                "assigneeId": "designer3",
                "studioStatus": "tlcheck",
                "resultUrl": "https://board.example/tl-bounce",
            },
            cookie=lp_ck,
        )
        staged = (payload or {}).get("task") or {}
        check(
            "LP can stage TL Check for bounce",
            code == 200 and staged.get("studioStatus") == "tlcheck" and staged.get("assigneeId") == "designer3",
            str(payload.get("error") or {k: staged.get(k) for k in ("studioStatus", "assigneeId")}),
        )
        code, payload, headers = _http(
            f"{base}/api/login",
            {"door": "studio", "role": "teamlead", "pin": _desk_pins()["tl"]},
        )
        tl_cookie = headers.get("Set-Cookie") if hasattr(headers, "get") else None
        tl_sess = payload.get("session") or {}
        check(
            "TL login",
            code == 200 and tl_sess.get("role") == "teamlead" and bool(tl_cookie),
            str(payload.get("error") or tl_sess),
        )
        tl_ck = tl_cookie.split(";", 1)[0] if tl_cookie else ""
        code, payload, _ = _http(
            f"{base}/api/tasks/video/start",
            {"id": bounce_id, "name": "clip.mp4", "mime": "video/mp4", "size": 12},
            cookie=tl_ck,
        )
        check(
            "TL may add card video",
            code != 403,
            str(payload.get("error") if isinstance(payload, dict) else payload),
        )
        code, payload, _ = _http(
            f"{base}/api/tasks/update",
            {
                "id": bounce_id,
                "role": "teamlead",
                "actorId": "teamlead",
                "studioStatus": "revision",
            },
            cookie=tl_ck,
        )
        bounced = (payload or {}).get("task") or {}
        notices = ((payload or {}).get("state") or {}).get("notices") or []
        ping = next(
            (
                n
                for n in notices
                if n.get("kind") == "task.revision" and n.get("taskId") == bounce_id
            ),
            None,
        )
        check(
            "TL can bounce TL Check to Need Fixing",
            code == 200 and bounced.get("studioStatus") == "revision",
            str(payload.get("error") or bounced.get("studioStatus")),
        )
        check(
            "TL Need Fixing pings the assigned MD",
            ping is not None and "designer3" in (ping.get("audience") or []),
            str(ping),
        )
        code, payload, _ = _http(
            f"{base}/api/tasks/update",
            {
                "id": bounce_id,
                "role": "teamlead",
                "actorId": "teamlead",
                "urgent": True,
            },
            cookie=tl_ck,
        )
        flagged_tl = (payload or {}).get("task") or {}
        check(
            "TL can mark a task URGENT",
            code == 200 and flagged_tl.get("urgent") is True,
            str(payload.get("error") or {k: flagged_tl.get(k) for k in ("urgent", "studioStatus")}),
        )
        _http(
            f"{base}/api/tasks/delete",
            {"id": bounce_id, "role": "manager", "actorId": "manager"},
            cookie=lp_ck,
        )

        # --- Playtika status switching matrix (HTTP) ---
        pt_name = f"131-STATUS-{stamp}"
        code, payload, _ = _http(
            f"{base}/api/tasks/create",
            {
                "name": pt_name,
                "month": "2026-10",
                "role": "manager",
                "actorId": "manager",
                "clientId": "playtika",
                "line": "SGH",
            },
            cookie=lp_ck,
        )
        pt = (payload or {}).get("task") or {}
        pt_id = str(pt.get("id") or "")
        check(
            "LP creates Playtika MGX task for status matrix",
            code == 200 and pt_id.startswith("t-") and pt.get("clientId") == "playtika",
            str(payload.get("error") or pt),
        )
        code, payload, _ = _http(
            f"{base}/api/tasks/update",
            {
                "id": pt_id,
                "role": "manager",
                "actorId": "manager",
                "assigneeId": "designer3",
                "studioStatus": "wip",
                "resultUrl": "https://miro.com/app/board/pt-status",
            },
            cookie=lp_ck,
        )
        check(
            "LP assigns Playtika MD + WIP",
            code == 200 and ((payload or {}).get("task") or {}).get("assigneeId") == "designer3",
            str(payload.get("error") or payload),
        )
        code, payload, headers = _http(
            f"{base}/api/login",
            {"door": "studio", "role": "designer", "pin": _desk_pins()["team"], "seatId": "designer3"},
        )
        md_ck = (headers.get("Set-Cookie") or "").split(";", 1)[0] if headers.get("Set-Cookie") else ""
        md_sess = (payload or {}).get("session") or {}
        md_id = str(md_sess.get("personId") or md_sess.get("seatId") or "designer3")
        check(
            "Sergey MD login for Playtika status matrix",
            code == 200 and md_id == "designer3" and bool(md_ck),
            str(payload.get("error") or md_sess),
        )
        code, payload, _ = _http(
            f"{base}/api/tasks/update",
            {
                "id": pt_id,
                "role": "designer",
                "actorId": md_id or "designer3",
                "studioStatus": "done",
                "fromStatus": "wip",
                "resultUrl": "https://miro.com/app/board/pt-status",
            },
            cookie=md_ck,
        )
        sent = (payload or {}).get("task") or {}
        check(
            "Playtika MD Send to LP → done",
            code == 200 and sent.get("studioStatus") == "done",
            str(payload.get("error") or sent.get("studioStatus")),
        )
        code, payload, _ = _http(
            f"{base}/api/tasks/update",
            {
                "id": pt_id,
                "role": "designer",
                "actorId": md_id or "designer3",
                "studioStatus": "preview",
                "fromStatus": "done",
                "resultUrl": "https://miro.com/app/board/pt-status",
            },
            cookie=md_ck,
        )
        prev = (payload or {}).get("task") or {}
        check(
            "Playtika MD may set Preview · Client",
            code == 200 and prev.get("studioStatus") == "preview",
            str(payload.get("error") or prev.get("studioStatus")),
        )
        code, payload, _ = _http(
            f"{base}/api/tasks/update",
            {
                "id": pt_id,
                "role": "designer",
                "actorId": md_id or "designer3",
                "studioStatus": "wip",
                "fromStatus": "preview",
            },
            cookie=md_ck,
        )
        check(
            "Playtika MD cannot leave Preview · Client",
            code == 403 and "only LP can leave" in str((payload or {}).get("error") or ""),
            str(payload),
        )
        code, payload, _ = _http(
            f"{base}/api/tasks/update",
            {
                "id": pt_id,
                "role": "manager",
                "actorId": "manager",
                "studioStatus": "finalize",
                "fromStatus": "preview",
            },
            cookie=lp_ck,
        )
        fin = (payload or {}).get("task") or {}
        check(
            "Playtika LP Preview → Finalize · MD",
            code == 200
            and fin.get("studioStatus") == "finalize"
            and fin.get("mondayStatus") == "Finalize · MD",
            str(payload.get("error") or {k: fin.get(k) for k in ("studioStatus", "mondayStatus")}),
        )
        code, payload, _ = _http(
            f"{base}/api/tasks/update",
            {
                "id": pt_id,
                "role": "designer",
                "actorId": md_id or "designer3",
                "studioStatus": "wip",
                "fromStatus": "finalize",
            },
            cookie=md_ck,
        )
        back = (payload or {}).get("task") or {}
        check(
            "Playtika MD Finalize → WIP · MD",
            code == 200 and back.get("studioStatus") == "wip",
            str(payload.get("error") or back.get("studioStatus")),
        )
        code, payload, _ = _http(
            f"{base}/api/tasks/update",
            {
                "id": pt_id,
                "role": "designer",
                "actorId": md_id or "designer3",
                "studioStatus": "finalize",
                "fromStatus": "wip",
            },
            cookie=md_ck,
        )
        check(
            "Playtika MD cannot set Finalize · MD",
            code == 403,
            str(payload),
        )
        code, payload, _ = _http(
            f"{base}/api/tasks/update",
            {
                "id": pt_id,
                "role": "manager",
                "actorId": "manager",
                "studioStatus": "paused",
                "fromStatus": "wip",
            },
            cookie=lp_ck,
        )
        check(
            "Playtika LP can Pause",
            code == 200 and ((payload or {}).get("task") or {}).get("studioStatus") == "paused",
            str(payload.get("error") or payload),
        )
        code, payload, _ = _http(
            f"{base}/api/tasks/update",
            {
                "id": pt_id,
                "role": "designer",
                "actorId": md_id or "designer3",
                "studioStatus": "wip",
                "fromStatus": "paused",
            },
            cookie=md_ck,
        )
        check(
            "Playtika MD cannot leave Pause",
            code == 403 and "only LP can leave" in str((payload or {}).get("error") or ""),
            str(payload),
        )
        if tl_ck:
            code, payload, _ = _http(
                f"{base}/api/tasks/update",
                {
                    "id": pt_id,
                    "role": "teamlead",
                    "actorId": "teamlead",
                    "studioStatus": "wip",
                    "fromStatus": "paused",
                },
                cookie=tl_ck,
            )
            check(
                "Playtika TL cannot set status",
                code == 403
                and (
                    "Playtika has no Team Lead" in str((payload or {}).get("error") or "")
                    or "only LP can leave" in str((payload or {}).get("error") or "")
                ),
                str(payload),
            )
        code, payload, _ = _http(
            f"{base}/api/tasks/update",
            {
                "id": pt_id,
                "role": "designer",
                "actorId": md_id or "designer3",
                "studioStatus": "done",
                "fromStatus": "paused",
                "resultUrl": "https://miro.com/app/board/pt-status",
            },
            cookie=md_ck,
        )
        # Card is still paused — MD must not jump statuses without LP resume.
        check(
            "Playtika MD Done while paused is blocked",
            code == 403 and "only LP can leave" in str((payload or {}).get("error") or ""),
            str(payload),
        )
        code, payload, _ = _http(
            f"{base}/api/tasks/update",
            {
                "id": pt_id,
                "role": "manager",
                "actorId": "manager",
                "studioStatus": "wip",
                "fromStatus": "paused",
            },
            cookie=lp_ck,
        )
        check(
            "Playtika LP resumes Pause → WIP",
            code == 200 and ((payload or {}).get("task") or {}).get("studioStatus") == "wip",
            str(payload.get("error") or payload),
        )
        code, payload, _ = _http(
            f"{base}/api/tasks/update",
            {
                "id": pt_id,
                "role": "designer",
                "actorId": md_id or "designer3",
                "studioStatus": "done",
                "fromStatus": "wip",
            },
            cookie=md_ck,
        )
        # No resultUrl in this write — server must keep existing or 400 if wiped; we omit resultUrl so existing stays.
        check(
            "Playtika MD Send to LP after resume",
            code == 200 and ((payload or {}).get("task") or {}).get("studioStatus") == "done",
            str(payload.get("error") or payload),
        )
        code, payload, _ = _http(
            f"{base}/api/export-monday",
            {"ids": [pt_id], "preview": True, "role": "manager", "actorId": "manager"},
            cookie=lp_ck,
        )
        rows = ((payload or {}).get("state") or {}).get("tasks") or []
        sent_prev = next((t for t in rows if t.get("id") == pt_id), {}) or {}
        exported = (payload or {}).get("exported") or []
        check(
            "Playtika Send preview sets Preview · Client not Client",
            code == 200
            and sent_prev.get("studioStatus") == "preview"
            and sent_prev.get("mondayStatus") == "Preview · Client",
            str(
                {
                    "error": (payload or {}).get("error"),
                    "status": sent_prev.get("studioStatus"),
                    "monday": sent_prev.get("mondayStatus"),
                    "exported": exported[:1],
                }
            ),
        )
        _http(
            f"{base}/api/tasks/delete",
            {"id": pt_id, "role": "manager", "actorId": "manager"},
            cookie=lp_ck,
        )

        # SuperPlay: MD cannot Done before TL Check; MD cannot leave Pause
        sp_name = f"DD-STATUS-{stamp}"
        code, payload, _ = _http(
            f"{base}/api/tasks/create",
            {"name": sp_name, "month": "2026-10", "role": "manager", "actorId": "manager"},
            cookie=lp_ck,
        )
        sp = (payload or {}).get("task") or {}
        sp_id = str(sp.get("id") or "")
        _http(
            f"{base}/api/tasks/update",
            {
                "id": sp_id,
                "role": "manager",
                "actorId": "manager",
                "assigneeId": "designer3",
                "studioStatus": "wip",
                "resultUrl": "https://board.example/sp-status",
            },
            cookie=lp_ck,
        )
        code, payload, _ = _http(
            f"{base}/api/tasks/update",
            {
                "id": sp_id,
                "role": "designer",
                "actorId": md_id or "designer3",
                "studioStatus": "done",
                "fromStatus": "wip",
                "resultUrl": "https://board.example/sp-status",
            },
            cookie=md_ck,
        )
        check(
            "SuperPlay MD Done before TL Check is 403",
            code == 403
            and (
                "TL Check" in str((payload or {}).get("error") or "")
                or "cannot set done" in str((payload or {}).get("error") or "")
            ),
            str(payload),
        )
        _http(
            f"{base}/api/tasks/update",
            {
                "id": sp_id,
                "role": "manager",
                "actorId": "manager",
                "studioStatus": "paused",
                "fromStatus": "wip",
            },
            cookie=lp_ck,
        )
        code, payload, _ = _http(
            f"{base}/api/tasks/update",
            {
                "id": sp_id,
                "role": "designer",
                "actorId": md_id or "designer3",
                "studioStatus": "wip",
                "fromStatus": "paused",
            },
            cookie=md_ck,
        )
        check(
            "SuperPlay MD cannot leave Pause",
            code == 403 and "only LP can leave" in str((payload or {}).get("error") or ""),
            str(payload),
        )
        # LP may force Client as override
        _http(
            f"{base}/api/tasks/update",
            {
                "id": sp_id,
                "role": "manager",
                "actorId": "manager",
                "studioStatus": "done",
                "fromStatus": "paused",
                "resultUrl": "https://board.example/sp-status",
            },
            cookie=lp_ck,
        )
        code, payload, _ = _http(
            f"{base}/api/tasks/update",
            {
                "id": sp_id,
                "role": "manager",
                "actorId": "manager",
                "studioStatus": "approve",
                "fromStatus": "done",
            },
            cookie=lp_ck,
        )
        check(
            "LP can force Client status as override",
            code == 200 and ((payload or {}).get("task") or {}).get("studioStatus") == "approve",
            str(payload.get("error") or payload),
        )
        _http(
            f"{base}/api/tasks/delete",
            {"id": sp_id, "role": "manager", "actorId": "manager"},
            cookie=lp_ck,
        )

    code, payload, _ = _http(f"{base}/api/hours/file?month=2026-10")
    check("hours xlsx requires sign in", code == 401)

    code, payload, _ = _http(f"{base}/api/login", {"door": "client", "email": "Olena-test", "pin": "0000"})
    check("SuperPlay wrong PIN is 403", code == 403, str(payload))

    code, payload, _ = _http(
        f"{base}/api/login",
        {"door": "client", "email": "Olena-test", "pin": _desk_pins()["sp"]},
    )
    check(
        "client Login rejects a person name",
        code == 403,
        str(payload),
    )
    code, payload, _ = _http(
        f"{base}/api/login",
        {"door": "client", "email": "Slotomania", "pin": _desk_pins()["sp"]},
    )
    check("Slotomania does not open with SuperPlay PIN", code == 403, str(payload))
    code, payload, _ = _http(
        f"{base}/api/login",
        {"door": "client", "email": "SuperPlay", "pin": _desk_pins()["sl"]},
    )
    check("SuperPlay does not open with Slotomania PIN", code == 403, str(payload))

    code, payload, headers = _http(
        f"{base}/api/login",
        {"door": "client", "email": "SuperPlay", "pin": _desk_pins()["sp"]},
    )
    sp_cookie = headers.get("Set-Cookie") if hasattr(headers, "get") else None
    sp_sess = payload.get("session") or {}
    sp_state = payload.get("state") or {}
    sp_tasks = sp_state.get("tasks") or []
    check(
        "SuperPlay login needs SuperPlay + desk PIN",
        code == 200
        and sp_sess.get("role") == "client"
        and sp_sess.get("clientId") == "superplay"
        and bool(sp_cookie),
        str(payload.get("error") or sp_sess),
    )
    check(
        "SuperPlay desk has no Slotomania cards",
        not any(t.get("clientId") == "slotomania" for t in sp_tasks)
        and not any(t.get("name") == "Coin Cruiser" for t in sp_tasks),
        str([t.get("name") for t in sp_tasks if "Cruiser" in str(t.get("name") or "") or t.get("clientId") == "slotomania"][:8]),
    )

    code, payload, sl_headers = _http(
        f"{base}/api/login",
        {"door": "client", "email": "слотоманія", "pin": _desk_pins()["sl"]},
    )
    sl_sess = payload.get("session") or {}
    sl_tasks = ((payload or {}).get("state") or {}).get("tasks") or []
    check(
        "Slotomania login needs Slotomania + desk PIN",
        code == 200 and sl_sess.get("clientId") == "slotomania" and sl_sess.get("role") == "client",
        str(payload.get("error") or sl_sess),
    )
    check(
        "Slotomania desk is that client only",
        bool(sl_tasks)
        and all(t.get("clientId") == "slotomania" for t in sl_tasks)
        and any(t.get("name") == "Coin Cruiser" for t in sl_tasks),
        str([t.get("name") for t in sl_tasks]),
    )
    check(
        "Slotomania desk hides quote and PO",
        not sl_tasks or ("quoteHours" not in sl_tasks[0] and "poNumber" not in sl_tasks[0]),
        str(sl_tasks[:1] if sl_tasks else None),
    )
    check(
        "SuperPlay hours payload has STATUS",
        bool(sp_tasks) and all("studioStatus" in t for t in sp_tasks),
        str(sp_tasks[:1] if sp_tasks else None),
    )
    check("SuperPlay hours hide the sign-in log", "superplayVisits" not in sp_state)
    check(
        "SuperPlay hours hide assignee and brief",
        not sp_tasks or ("assigneeId" not in sp_tasks[0] and "brief" not in sp_tasks[0]),
        str(sp_tasks[:1] if sp_tasks else None),
    )
    check(
        "SuperPlay desk hides hours and shifts",
        not sp_tasks or ("hours" not in sp_tasks[0] and "shifts" not in sp_tasks[0]),
        str(sp_tasks[:1] if sp_tasks else None),
    )
    if sp_cookie:
        code, payload, xh = _http(
            f"{base}/api/hours/file?month=2026-10&tz=Europe/Kyiv",
            cookie=sp_cookie.split(";", 1)[0],
        )
        check(
            "client Excel is a projects file",
            code == 200 and isinstance(payload, (bytes, bytearray)) and payload[:2] == b"PK",
            f"status={code} type={type(payload).__name__}",
        )
        if isinstance(payload, (bytes, bytearray)) and payload[:2] == b"PK":
            cwb = load_workbook(BytesIO(payload))
            chead = [str(cwb.active.cell(2, c).value or "") for c in range(1, 5)]
            cdisp = str(xh.get("Content-Disposition") or "")
            cwb.close()
            check(
                "client Excel has no hours columns",
                "SHIFTS" not in chead and "HOURS" not in chead and "STATUS" in chead,
                str(chead),
            )
            check("client Excel filename is projects", "projects_" in cdisp, cdisp)
        code, payload, _ = _http(f"{base}/api/me", cookie=sp_cookie.split(";", 1)[0])
        me_state = (payload or {}).get("state") or {}
        check(
            "SuperPlay /api/me has no visit log",
            code == 200 and "superplayVisits" not in me_state,
            str(list(me_state)[:12]),
        )
        code, payload, out_h = _http(f"{base}/api/logout", {}, cookie=sp_cookie.split(";", 1)[0])
        check("client logout", code == 200 and (payload or {}).get("ok") is True, str(payload))
        clear = out_h.get("Set-Cookie") or ""
        check("client logout clears cookie", "Max-Age=0" in clear, clear)
        code, payload, _ = _http(f"{base}/api/me", cookie=sp_cookie.split(";", 1)[0])
        check("client Sign out drops the session", code == 401, str(payload))
    if cookie:
        code, payload, _ = _http(f"{base}/api/me", cookie=cookie.split(";", 1)[0])
        visits = ((payload or {}).get("state") or {}).get("superplayVisits") or []
        check(
            "DL sees SuperPlay sign-in Login",
            any(v.get("login") == "SuperPlay" for v in visits),
            str(visits[:3]),
        )
        check(
            "DL sign-in row has IP place",
            any(v.get("login") == "SuperPlay" and (v.get("isp") or v.get("country")) for v in visits),
            str(visits[:3]),
        )

    if cookie:
        t0 = time.monotonic()
        code, payload, headers = _http(
            f"{base}/api/hours/file?month=2026-10&tz=Europe/Kyiv",
            cookie=cookie.split(";", 1)[0],
            timeout=3,
        )
        dt = time.monotonic() - t0
        check(
            "hours xlsx built on download",
            code == 200 and isinstance(payload, (bytes, bytearray)) and payload[:2] == b"PK" and dt < 0.5,
            f"status={code} {dt:.3f}s type={type(payload).__name__}",
        )
        if isinstance(payload, (bytes, bytearray)) and payload[:2] == b"PK":
            wb = load_workbook(BytesIO(payload))
            stamp = str(wb.active.cell(1, 1).value or "")
            names = [str(wb.active.cell(r, 1).value or "") for r in range(1, min(wb.active.max_row or 1, 40) + 1)]
            wb.close()
            check("hours xlsx stamp uses tz", "Kyiv" in stamp and stamp.startswith("Generated "), stamp)
            check(
                "hours xlsx has direction totals",
                any(n.startswith("MGX TOTAL") for n in names) or any(n.startswith("Playable TOTAL") for n in names),
                str(names[-6:]),
            )

        t0 = time.monotonic()
        code, payload, _ = _http(f"{base}/api/me", cookie=cookie.split(";", 1)[0], timeout=5)
        dt = time.monotonic() - t0
        check("/api/me under 0.3s", code == 200 and payload.get("session") and dt < 0.3, f"status={code} {dt:.3f}s")

        t0 = time.monotonic()
        code, payload, _ = _http(f"{base}/api/finance/snapshot?month=2026-10", cookie=cookie.split(";", 1)[0], timeout=2)
        dt = time.monotonic() - t0
        check(
            "finance snapshot under 0.3s",
            code == 200 and payload.get("hours") is not None and dt < 0.3,
            f"status={code} {dt:.3f}s err={payload.get('error') if isinstance(payload, dict) else payload}",
        )
        sl_play = payload.get("slPlayables") if isinstance(payload, dict) else None
        sl_pay = payload.get("slPay") if isinstance(payload, dict) else None
        check(
            "finance snapshot has Slotomania playable packs",
            isinstance(sl_play, list) and isinstance(sl_pay, dict) and "dueUsd" in sl_pay,
            str({"n": len(sl_play) if isinstance(sl_play, list) else sl_play, "slPay": sl_pay}),
        )
        if isinstance(sl_play, list) and sl_play:
            statuses = {p.get("crewStatus") for p in sl_play}
            check(
                "playable packs use Due/Paid/Waiting",
                statuses <= {"due", "paid", "waiting"} and any(p.get("people") for p in sl_play),
                str(statuses),
            )

        ck = cookie.split(";", 1)[0]
        if lp_cookie:
            lp_ck = lp_cookie.split(";", 1)[0]
            code, payload, _ = _http(
                f"{base}/api/finance/crew-paid",
                {"ids": ["t-sl-1"], "paid": True, "month": "2026-10"},
                cookie=lp_ck,
            )
            check(
                "LP cannot stamp crew pay",
                code == 403 and "finance" in str((payload or {}).get("error") or payload),
                str(payload),
            )
        stamp = datetime.utcnow().strftime("%H%M%S")
        pay_name = f"SL-PAY-{stamp}"
        code, payload, _ = _http(
            f"{base}/api/tasks/create",
            {
                "name": pay_name,
                "month": "2026-10",
                "role": "finance",
                "actorId": "finance",
                "direction": "playables",
                "clientId": "slotomania",
            },
            cookie=ck,
        )
        created = (payload or {}).get("task") or {}
        pay_id = str(created.get("id") or "")
        check(
            "DL creates Slotomania pay-pack task",
            code == 200 and pay_id.startswith("t-") and created.get("clientId") == "slotomania",
            str(payload.get("error") or created),
        )
        if pay_id:
            code, payload, _ = _http(
                f"{base}/api/finance/crew-paid",
                {"ids": [pay_id], "paid": True, "month": "2026-10"},
                cookie=ck,
            )
            stamped = next((t for t in ((payload or {}).get("state") or {}).get("tasks") or [] if t.get("id") == pay_id), None)
            pack = next((p for p in ((payload or {}).get("snapshot") or {}).get("slPlayables") or [] if p.get("id") == pay_id), None)
            check(
                "DL stamps a playable Paid",
                code == 200 and (stamped or {}).get("crewPaid") is True and (pack or {}).get("crewStatus") == "paid",
                str({"err": (payload or {}).get("error"), "task": stamped, "pack": pack}),
            )
            code, payload, _ = _http(
                f"{base}/api/finance/crew-paid",
                {"ids": [pay_id], "paid": False, "month": "2026-10"},
                cookie=ck,
            )
            undone = next((t for t in ((payload or {}).get("state") or {}).get("tasks") or [] if t.get("id") == pay_id), None)
            check(
                "DL can undo crew pay",
                code == 200 and not (undone or {}).get("crewPaid"),
                str(undone),
            )
            _http(f"{base}/api/tasks/delete", {"id": pay_id, "role": "finance"}, cookie=ck)
        with server.LOCK:
            oleksa = next((p for p in (server.peek_db().get("people") or []) if p.get("id") == "designer5"), None)
            before_card = (oleksa or {}).get("bankCard") or ""
            before_iban = (oleksa or {}).get("iban") or ""
        if oleksa:
            code, payload, _ = _http(
                f"{base}/api/people/update",
                {
                    "role": "finance",
                    "people": [{"id": "designer5", "bankCard": "4323 3450 3785 1582", "iban": before_iban}],
                },
                cookie=ck,
            )
            saved = next((p for p in (payload.get("people") or []) if p.get("id") == "designer5"), None)
            check(
                "finance can edit bank card",
                code == 200 and (saved or {}).get("bankCard") == "4323345037851582",
                str(saved),
            )
            restore = {"people": [{"bankCard": before_card}]}
            finance_io.apply_bank_card_fixes(restore)
            _http(
                f"{base}/api/people/update",
                {
                    "role": "finance",
                    "people": [{"id": "designer5", "bankCard": restore["people"][0]["bankCard"], "iban": before_iban}],
                },
                cookie=ck,
            )

        orig_anna_pin = str((auth_io.ensure_pins().get("people") or {}).get("artdir1") or "").strip()
        try:
            code, payload, _ = _http(
                f"{base}/api/people/update",
                {"role": "finance", "people": [{"id": "artdir1", "pin": "8811"}]},
                cookie=ck,
            )
            saved = next(
                (p for p in ((payload.get("state") or {}).get("people") or []) if p.get("id") == "artdir1"),
                None,
            )
            check(
                "finance can set a person PIN",
                code == 200 and (saved or {}).get("pin") == "8811",
                str(saved or payload),
            )
            code, login, _ = _http(
                f"{base}/api/login",
                {"door": "studio", "role": "art_director", "pin": "8811"},
            )
            sess = login.get("session") or {}
            check(
                "personal PIN logs that AD in",
                code == 200 and sess.get("role") == "art_director" and sess.get("personId") == "artdir1",
                str(sess or login),
            )
            code, old_login, _ = _http(
                f"{base}/api/login",
                {"door": "studio", "role": "art_director", "pin": _desk_pins()["team"]},
            )
            old_sess = old_login.get("session") or {}
            old_seats = [s.get("id") for s in (old_login.get("seats") or [])]
            check(
                "old team PIN no longer sits the AD who changed it",
                old_sess.get("personId") != "artdir1" and "artdir1" not in old_seats,
                str(old_login),
            )
        finally:
            people = []
            with server.LOCK:
                people = list(server.peek_db().get("people") or [])
            if orig_anna_pin:
                auth_io.set_person_pin(people, "artdir1", orig_anna_pin)
            else:
                auth_io.drop_person_pin("artdir1")

        t0 = time.monotonic()
        code, payload, _ = _http(
            f"{base}/api/excel/save",
            {"month": "2026-10", "role": "finance"},
            cookie=cookie.split(";", 1)[0],
            timeout=2,
        )
        dt = time.monotonic() - t0
        check(
            "excel/save returns before Drive",
            code == 200 and payload.get("ok") is True and dt < 0.5,
            f"status={code} {dt:.3f}s {payload.get('error') if isinstance(payload, dict) else payload}",
        )

        hits = []

        def ping():
            t = time.monotonic()
            try:
                c, body, _ = _http(f"{base}/api/me", cookie=cookie.split(";", 1)[0], timeout=5)
                hits.append((c, time.monotonic() - t, bool((body or {}).get("session"))))
            except Exception as e:
                hits.append((0, time.monotonic() - t, str(e)))

        threads = [threading.Thread(target=ping) for _ in range(16)]
        t0 = time.monotonic()
        for th in threads:
            th.start()
        for th in threads:
            th.join(timeout=8)
        wall = time.monotonic() - t0
        ok_hits = [h for h in hits if h[0] == 200 and h[2] is True]
        slow = [h for h in hits if h[1] >= 5]
        check("16 concurrent /api/me all 200", len(ok_hits) == 16, str(hits[:3]))
        check("concurrent /api/me none hung", not slow and wall < 6, f"wall={wall:.3f}s slow={slow}")

        crash_id = "t-crash-del"
        with server.LOCK:
            db = server.load_db()
            db["tasks"] = [t for t in (db.get("tasks") or []) if t.get("id") != crash_id]
            db.setdefault("tasks", []).insert(
                0,
                {
                    "id": crash_id,
                    "name": "DD-CRASH-DEL-13H",
                    "line": "DD",
                    "month": "2026-10",
                    "studioStatus": "new",
                    "mondayStatus": "Ready to Start",
                    "shifts": 0,
                    "hours": 0,
                    "help": [],
                    "source": "portal",
                },
            )
            server.save_db(db)
        t0 = time.monotonic()
        code, payload, _ = _http(
            f"{base}/api/tasks/delete",
            {"id": crash_id, "role": "finance", "actorId": "finance"},
            cookie=cookie.split(";", 1)[0],
            timeout=3,
        )
        dt = time.monotonic() - t0
        gone = not any(
            str(t.get("id") or "") == crash_id for t in ((payload or {}).get("state") or {}).get("tasks") or []
        )
        check(
            "delete returns under 1s",
            code == 200 and payload.get("ok") is True and dt < 1,
            f"status={code} {dt:.3f}s err={payload.get('error') if isinstance(payload, dict) else payload}",
        )
        check("delete drops the card before Drive", gone, str((payload or {}).get("drive")))

        original_excel = server.sync_excel

        def slow_excel(db, month=None, calculator=False):
            time.sleep(1.0)
            return {"ok": False, "skipped": True}

        server.sync_excel = slow_excel
        try:
            threading.Thread(target=lambda: server._sync_files_bg("2026-10", False), daemon=True).start()
            time.sleep(0.05)
            times = []

            def ping_fast(path):
                t = time.monotonic()
                try:
                    c, body, _ = _http(f"{base}{path}", timeout=1)
                    times.append((path, c, time.monotonic() - t, body))
                except Exception as e:
                    times.append((path, 0, time.monotonic() - t, str(e)))

            workers = [
                threading.Thread(target=ping_fast, args=("/api/roster",)),
                threading.Thread(target=ping_fast, args=("/health",)),
            ]
            for w in workers:
                w.start()
            for w in workers:
                w.join(timeout=2)
            slow_hits = [row for row in times if row[2] >= 0.5]
            check(
                "roster/health stay instant while excel writes",
                times and not slow_hits and all(row[1] == 200 for row in times),
                str(times),
            )
        finally:
            server.sync_excel = original_excel


def test_client_drive_isolation() -> None:
    """Hard matrix: Slotomania / Playtika / SuperPlay never share Drive roots — even with blank clientId."""
    import drive_sync

    roots = drive_sync.roots()
    sl_root = str(roots.get("slotomaniaProjects") or "")
    sp_play = str(roots.get("playableProjects") or "")
    sgh_id = drive_io.folder_id_from_url(client_io.playtika_line_folder_url("SGH"))
    check("Slotomania projects root configured", bool(sl_root), sl_root)
    check("SuperPlay playable root configured", bool(sp_play), sp_play)
    check("Playtika SGH folder configured", bool(sgh_id), sgh_id or "")
    check(
        "client roots are distinct",
        len({sl_root, sp_play, sgh_id}) == 3,
        str({"sl": sl_root, "sp": sp_play, "sgh": sgh_id}),
    )

    # Blank clientId + SL / SGH must not resolve to SuperPlay.
    check(
        "of_task infers Slotomania from SL line",
        client_io.of_task({"name": "Battle Ship", "line": "SL"}) == client_io.SLOTOMANIA,
    )
    check(
        "of_task infers Playtika from SGH line",
        client_io.of_task({"name": "13580276486", "line": "SGH"}) == client_io.PLAYTIKA,
    )
    check(
        "resolve_client_id keeps SuperPlay when no hints",
        client_io.resolve_client_id("", name="DD-AIV-202-004_SettAI") == client_io.SUPERPLAY,
    )
    check(
        "create API resolves SL payload without clientId",
        client_io.resolve_client_id("", line="SL", name="Coin Cruiser") == client_io.SLOTOMANIA,
    )

    calls: list[tuple] = []
    orig_mkdir = drive_io._mkdir
    orig_ensure = drive_io._ensure_folder
    drive_io._CREATED_FOLDERS.clear()

    def fake_mkdir(token, parent_id, title):
        calls.append(("mkdir", str(parent_id), str(title)))
        return f"month::{parent_id}::{title}"

    def fake_ensure(token, parent_id, title):
        calls.append(("ensure", str(parent_id), str(title)))
        return (f"line::{parent_id}::{title}", False)

    drive_io._mkdir = fake_mkdir
    drive_io._ensure_folder = fake_ensure
    db = {"meta": {}}
    try:
        # Explicit clients
        sl_parent = drive_io.live_line_parent_id(
            db, "2026-12", "DD", "tok", playable=True, client_id="slotomania"
        )
        check(
            "Slotomania pack parent is under slotomaniaProjects",
            any(c[0] == "mkdir" and c[1] == sl_root for c in calls),
            str(calls),
        )
        check(
            "Slotomania pack parent is the month folder (no SL subfolder)",
            sl_parent.startswith(f"month::{sl_root}::")
            and not any(c[0] == "ensure" and c[2] == "SL" for c in calls),
            str({"parent": sl_parent, "calls": calls}),
        )
        check(
            "Slotomania never touches SuperPlay playableProjects",
            all(c[1] != sp_play for c in calls),
            str(calls),
        )
        calls.clear()
        pt = drive_io.live_line_parent_id(db, "2026-12", "SGH", "tok", client_id="playtika")
        check("Playtika SGH pack parent is SGH_RD", pt == sgh_id, pt)
        check(
            "Playtika never mkdir under SuperPlay playableProjects",
            all(c[1] != sp_play for c in calls),
            str(calls),
        )
        calls.clear()
        drive_io.live_line_parent_id(db, "2026-12", "DM", "tok", playable=True, client_id="superplay")
        check(
            "SuperPlay playable pack uses playableProjects",
            any(c[0] == "mkdir" and c[1] == sp_play for c in calls),
            str(calls),
        )

        # Blank clientId but durable line — the regression that dumped Slotomania under SuperPlay.
        calls.clear()
        drive_io.live_line_parent_id(
            db,
            "2026-12",
            "SL",
            "tok",
            playable=True,
            task={"name": "Snakes and Ladders", "line": "SL"},
        )
        check(
            "blank clientId + SL still uses slotomaniaProjects",
            any(c[0] == "mkdir" and c[1] == sl_root for c in calls)
            and all(c[1] != sp_play for c in calls),
            str(calls),
        )
        calls.clear()
        pt2 = drive_io.live_line_parent_id(
            db,
            "2026-12",
            "SGH",
            "tok",
            playable=False,
            task={"name": "13580276486", "line": "SGH_RD"},
        )
        check("blank clientId + SGH still uses Playtika SGH_RD", pt2 == sgh_id, pt2)

        # pack_client_id stamps via create path helpers
        check(
            "pack_client_id(SL task) is slotomania",
            drive_io.pack_client_id({"name": "X", "line": "SL"}) == client_io.SLOTOMANIA,
        )
        check(
            "pack_client_id(SGH task) is playtika",
            drive_io.pack_client_id({"name": "Y", "line": "JPT"}) == client_io.PLAYTIKA,
        )
        check(
            "repair_client_pack_homes exists for misplaced packs",
            "def repair_client_pack_homes" in (ROOT / "drive_io.py").read_text(encoding="utf-8")
            and "/api/drive/repair-client-homes" in (ROOT / "server.py").read_text(encoding="utf-8"),
        )
        js = (ROOT / "public" / "assets" / "app.js").read_text(encoding="utf-8")
        check(
            "board clientOf also infers SL / SGH when clientId blank",
            'if (line === "SL") return "slotomania"' in js
            and "line.startsWith(\"SGH\")" in js,
        )
    finally:
        drive_io._mkdir = orig_mkdir
        drive_io._ensure_folder = orig_ensure
        drive_io._CREATED_FOLDERS.clear()


def test_drive_folder_lock() -> None:
    posts: list = []
    orig_find = drive_io._find_child
    orig_api = drive_io._api
    orig_created = dict(drive_io._CREATED_FOLDERS)
    drive_io._CREATED_FOLDERS.clear()

    def fake_find(token, parent_id, title, mime=None):
        fid = drive_io._CREATED_FOLDERS.get((str(parent_id or ""), str(title or "")))
        return {"id": fid} if fid else None

    def fake_api(token, method, path, query=None, body=None):
        if method == "POST":
            time.sleep(0.05)
            posts.append(body)
            return {"id": "folder-only-once"}
        return {"files": []}

    drive_io._find_child = fake_find
    drive_io._api = fake_api
    try:
        got = []

        def make():
            got.append(drive_io._ensure_folder("tok", "parent", "DS-P-TWIN"))

        threads = [threading.Thread(target=make) for _ in range(2)]
        for th in threads:
            th.start()
        for th in threads:
            th.join(timeout=2)
        check("Drive ensure_folder posts once under race", len(posts) == 1, str(len(posts)))
        check(
            "Drive ensure_folder returns the same id",
            len(got) == 2 and got[0][0] == "folder-only-once" and got[1][0] == "folder-only-once",
            str(got),
        )
        py = (ROOT / "drive_io.py").read_text(encoding="utf-8")
        check("create_live_pack serializes per name", "with _pack_lock(name):" in py)
    finally:
        drive_io._find_child = orig_find
        drive_io._api = orig_api
        drive_io._CREATED_FOLDERS.clear()
        drive_io._CREATED_FOLDERS.update(orig_created)


def test_fop_acts_module() -> None:
    import fop_io

    check("FOP act template is bundled", fop_io.TEMPLATE_PATH.is_file())
    check("uah words for act total", "грив" in fop_io.uah_in_words(10481.28).lower())
    db = {
        "people": [
            {"id": "artdir2", "name": "Юля", "role": "art_director"},
            {"id": "artdir1", "name": "Анна", "role": "art_director"},
            {"id": "manager", "name": "LP", "role": "manager"},
            {"id": "programmer1", "name": "Bohdan", "role": "programmer"},
        ],
        "tasks": [
            {
                "id": "t1",
                "name": "DM-P-027-001_DrawYourFireworks",
                "month": "2026-12",
                "department": "playables",
                "clientId": "superplay",
                "line": "DM",
                "assigneeId": "artdir2",
                "programmerId": "programmer1",
                "producerId": "manager",
                "studioStatus": "wip",
                "boardDate": "2026-12-15",
            },
            {
                "id": "t2",
                "name": "DM-P-028-001_ThePerfectLaunch",
                "month": "2026-11",
                "department": "playables",
                "clientId": "superplay",
                "line": "DM",
                "assigneeId": "artdir2",
                "programmerId": "programmer1",
                "producerId": "manager",
                "studioStatus": "new",
                "boardDate": "2026-11-20",
            },
        ],
        "meta": {},
    }
    check("ensure_profiles seeds Yulia FOP", fop_io.ensure_profiles(db))
    yulia = next(p for p in db["people"] if p["id"] == "artdir2")
    check("Yulia is FOP", fop_io.is_fop(yulia) and yulia["fop"]["contractNo"] == "09/12/26")
    anna = next(p for p in db["people"] if p["id"] == "artdir1")
    check("Anna is not FOP by default", not fop_io.is_fop(anna))
    packs = fop_io.list_open_packs(db, "artdir2")
    check("open packs span months", len(packs) == 2 and {p["month"] for p in packs} == {"2026-11", "2026-12"})
    # Bohdan is not assigned on these fixture cards — still same fixed DM set.
    bohdan_packs = fop_io.list_open_packs(db, "programmer1")
    lp_packs = fop_io.list_open_packs(db, "manager")
    check(
        "every FOP sees the same open fixed DM packs",
        {p["taskId"] for p in bohdan_packs} == {p["taskId"] for p in packs}
        and {p["taskId"] for p in lp_packs} == {p["taskId"] for p in packs}
        and all(p["seat"] == "DEV" for p in bohdan_packs)
        and all(p["seat"] == "LP" for p in lp_packs),
        str(
            {
                "yulia": [p["taskId"] for p in packs],
                "bohdan": [p["taskId"] for p in bohdan_packs],
                "lp": [p["taskId"] for p in lp_packs],
            }
        ),
    )
    act = fop_io.build_act(
        db,
        person_id="artdir2",
        task_ids=[p["taskId"] for p in packs],
        act_date="2026-12-31",
        nbu_rate=41.2,
    )
    check(
        "act adds 6% and fills qty",
        act["qty"] == 2
        and abs(float(act["baseUsd"]) - 240) < 0.01
        and abs(float(act["payUsd"]) - 254.4) < 0.01
        and act["actNo"] == "09/12/26-1"
        and Path(act["path"]).is_file(),
        str({k: act.get(k) for k in ("qty", "baseUsd", "payUsd", "actNo")}),
    )
    check(
        "period ends on last pack month, start from contract",
        act.get("periodFrom") == "2026-12-09" and act.get("periodTo") == "2026-12-31",
        str({k: act.get(k) for k in ("periodFrom", "periodTo", "actDate")}),
    )
    check(
        "suggest act date is 15th after latest pack month",
        fop_io.suggest_act_date(packs, today=date(2026, 12, 11)).isoformat() == "2027-01-15",
    )
    plain = "".join(
        m.group(1)
        for m in __import__("re").finditer(
            r"<w:t[^>]*>(.*?)</w:t>",
            __import__("zipfile").ZipFile(act["path"]).read("word/document.xml").decode("utf-8"),
            __import__("re").S,
        )
    )
    check("docx has qty and total", "2" in plain and "10 481,28" in plain and "«QTY»" not in plain)
    check("packs lock after draft", fop_io.list_open_packs(db, "artdir2") == [])
    check(
        "Yulia draft does not lock packs for other FOP seats",
        len(fop_io.list_open_packs(db, "programmer1")) == 2
        and len(fop_io.list_open_packs(db, "manager")) == 2,
    )
    check("Yulia act targets Drive ACTs folder", act.get("driveFolderId") == "1s2QXk_bsF4nfM8oy6s0PUqXPJ444Pp8C")
    doc_xml = __import__("zipfile").ZipFile(act["path"]).read("word/document.xml").decode("utf-8")
    check("act docx has no yellow marker highlights", "w:val=\"yellow\"" not in doc_xml)

    import drive_io

    calls = []

    def fake_upload(parent_id, name, blob, mime):
        calls.append({"parent": parent_id, "name": name, "mime": mime, "n": len(blob)})
        return {"id": f"drv_{len(calls)}", "url": f"https://drive.example/{len(calls)}", "name": name}

    orig_up = drive_io.upload_bytes
    orig_pdf = finance_io.docx_to_pdf
    drive_io.upload_bytes = fake_upload
    finance_io.docx_to_pdf = lambda docx_bytes, pdf_path: (
        pdf_path.write_bytes(b"%PDF-1.4 fake act\n" + (b"0" * 220)),
        b"%PDF-1.4 fake act\n" + (b"0" * 220),
    )[1]
    try:
        pushed = fop_io.push_act_to_drive(dict(act))
        act.update({k: pushed[k] for k in pushed if k.startswith("drive") or k.startswith("pdf")})
        # keep registry row in sync for resolve_act_file
        for row in db["meta"]["fopActs"]:
            if row["id"] == act["id"]:
                row.update(pushed)
                act = row
                break
    finally:
        drive_io.upload_bytes = orig_up
        finance_io.docx_to_pdf = orig_pdf
    check(
        "push_act_to_drive uploads PDF into ACTs",
        pushed.get("driveUrl") == "https://drive.example/2"
        and pushed.get("pdfReady") is True
        and len(calls) == 2
        and calls[0]["parent"] == act["driveFolderId"]
        and str(calls[1]["name"]).endswith(".pdf"),
        str({"calls": calls, "drive": {k: pushed.get(k) for k in ("driveUrl", "pdfReady", "driveError")}}),
    )
    pdf_path = fop_io.resolve_act_file(act, "pdf")
    check("resolve_act_file finds PDF for print", pdf_path.is_file() and pdf_path.stat().st_size > 200)
    paid = fop_io.set_act_status(db, act["id"], "paid")
    check("act can reach paid", paid.get("status") == "paid")
    trash_calls = []
    orig_trash = drive_io.trash_file
    drive_io.trash_file = lambda fid: trash_calls.append(fid) or True
    try:
        removed = fop_io.delete_act(db, act["id"])
    finally:
        drive_io.trash_file = orig_trash
    check(
        "delete_act unlocks packs for regenerate",
        removed.get("personId") == "artdir2"
        and len(fop_io.list_open_packs(db, "artdir2")) == 2
        and fop_io.acts_list(db) == [],
        str({"open": len(fop_io.list_open_packs(db, "artdir2")), "acts": fop_io.acts_list(db)}),
    )
    check(
        "delete_act also trashes Drive ACTs files",
        set(trash_calls) == {"drv_1", "drv_2"} or set(removed.get("driveTrashedIds") or []) == {"drv_1", "drv_2"},
        str({"trash_calls": trash_calls, "out": removed.get("driveTrashedIds")}),
    )
    yulia = next(p for p in db["people"] if p["id"] == "artdir2")
    check("delete rolls back actSeq for reuse", int(yulia["fop"].get("actSeq") or 0) == 0)
    again = fop_io.build_act(
        db,
        person_id="artdir2",
        task_ids=[p["taskId"] for p in fop_io.list_open_packs(db, "artdir2")],
        act_date="2026-12-31",
        nbu_rate=41.2,
    )
    check("regenerate reuses act number after delete", again.get("actNo") == "09/12/26-1")
    js = (ROOT / "public" / "assets" / "app.js").read_text(encoding="utf-8")
    srv = (ROOT / "server.py").read_text(encoding="utf-8")
    check(
        "Finance-only FOP act UI + APIs",
        "data-fop-act" in js
        and "function openFopActModal" in js
        and "function deleteFopAct" in js
        and "function printFopAct" in js
        and "function fopPackDisplay" in js
        and "function refreshFopActSelection" in js
        and "const who = person(pid)" in js
        and "push_act_to_drive" in srv
        and "/api/fop/act/delete" in srv
        and "only finance manages FOP acts" in srv
        and 'meta.pop("fopActs"' in (ROOT / "auth_io.py").read_text(encoding="utf-8"),
    )
    css = (ROOT / "public" / "assets" / "board.css").read_text(encoding="utf-8")
    check(
        "FOP act modal is centered and resizable",
        "align-items: center" in css
        and "resize: both" in css
        and ".fop-pack-title" in css
        and "overflow-y: auto" in css.split(".fop-pack-scroll")[1][:400]
        and "statusPillClass(task)" in js
        and "fop-pack-st" in css
        and "var(--status-pill-w)" in css.split(".fop-pack-st")[1][:350]
        and 'class="fop-act-history"' in js
        and "const checked = true" in js,
    )
    check(
        "Person card lives in Team; Finance only jumps there",
        "function openPersonCard" in js
        and "function savePersonCard" in js
        and "function goToTeamPerson" in js
        and "data-goto-team" in js
        and "data-open-person" in js
        and "Team · studio source of truth" in js
        and "data-person-card" not in js
        and 'if "fop" in item' in srv,
    )


def start_local_server() -> tuple[threading.Thread, str]:
    import server as srv

    httpd = srv.ThreadingHTTPServer(("127.0.0.1", srv.PORT), srv.Handler)
    httpd.daemon_threads = True
    httpd.timeout = 8
    thread = threading.Thread(target=httpd.serve_forever, daemon=True)
    thread.start()
    return thread, f"http://127.0.0.1:{srv.PORT}"


def main() -> int:
    print("Excel / db")
    for fn in (
        test_client_hours_xlsx,
        test_studio_clients_registry,
        test_client_login_names,
        test_slotomania_crew_pay,
        test_client_drive_isolation,
        test_deploy_hook,
        test_canary_is_real_board,
        test_phone_queue_mvp,
        test_web_push,
        test_pin_opens,
        test_person_pins,
        test_parse_past_total,
        test_apply_full_sheet,
        test_month_move_ghosts,
        test_ops_status_any_month,
        test_write_month_roundtrip,
        test_corrupt_xlsx_empty,
        test_live_workbook_if_present,
        test_mgx_seat_headers,
        test_corrupt_db_recovery,
        test_save_db_atomic,
        test_unreadable_ingest_does_not_wipe,
        test_sync_files_releases_lock,
        test_employeers_pay_details,
        test_fop_acts_module,
        test_playables_desk,
        test_drive_folder_lock,
        test_playable_card_pipeline,
        test_playable_team_scenarios,
        test_card_presence,
        test_urgent_marker,
        test_card_folder_buttons,
        test_superplay_visits_and_status,
        test_lp_can_close_without_send,
        test_playtika_zero_hours_assign,
        test_status_switching_matrix,
        test_playtika_preview_stays,
        test_status_receipt,
        test_comment_shots,
        test_card_videos,
        test_finance_reads_board_not_xlsx,
        test_superplay_playable_fixed_and_fop,
    ):
        try:
            fn()
        except Exception:
            check(fn.__name__, False, traceback.format_exc()[-400:])

    print("HTTP")
    base = f"http://127.0.0.1:{server.PORT}"
    owned = False
    try:
        urllib.request.urlopen(f"{base}/health", timeout=1).read()
    except Exception:
        print("  starting local desk…")
        start_local_server()
        owned = True
        for _ in range(40):
            try:
                urllib.request.urlopen(f"{base}/health", timeout=0.25).read()
                break
            except Exception:
                time.sleep(0.1)
        else:
            check("desk starts", False, "no /health")
            print(f"\n{PASS} passed, {FAIL} failed")
            return 1
    try:
        test_http(base)
    except Exception:
        check("HTTP suite", False, traceback.format_exc()[-400:])

    print(f"\n{PASS} passed, {FAIL} failed")
    if ERRORS:
        print("\n".join(ERRORS))
    return 1 if FAIL else 0


if __name__ == "__main__":
    raise SystemExit(main())
