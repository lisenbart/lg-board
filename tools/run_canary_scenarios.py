#!/usr/bin/env python3
"""HTTP scenarios against a running canary desk (default http://127.0.0.1:43161).

Requires: bash deploy/canary/run-local.sh already up.
Run: python3 tools/run_canary_scenarios.py
"""
from __future__ import annotations

import hashlib
import http.cookiejar
import json
import os
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BASE = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:43161"
DB = ROOT / "data" / "canary-desk" / "db.json"

PASS = 0
FAIL = 0


def check(name: str, ok: bool, detail: str = "") -> None:
    global PASS, FAIL
    if ok:
        PASS += 1
        print(f"  ok  {name}")
    else:
        FAIL += 1
        print(f"  FAIL  {name}" + (f" — {detail}" if detail else ""))


def main() -> int:
    cj = http.cookiejar.CookieJar()
    opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(cj))

    def call(method: str, path: str, payload=None):
        data = None if payload is None else json.dumps(payload).encode()
        req = urllib.request.Request(
            BASE + path,
            data=data,
            headers={"Content-Type": "application/json"} if payload is not None else {},
            method=method,
        )
        try:
            with opener.open(req, timeout=45) as r:
                body = r.read().decode()
                return r.status, json.loads(body) if body else {}
        except urllib.error.HTTPError as e:
            body = e.read().decode()
            try:
                j = json.loads(body)
            except Exception:
                j = {"raw": body[:400]}
            return e.code, j
        except urllib.error.URLError as e:
            return 0, {"error": str(e)}

    print(f"Canary scenarios → {BASE}")
    code, ver = call("GET", "/api/version")
    check("version canary", code == 200 and ver.get("canary") is True, str(ver)[:160])
    check(
        "constructor writes on",
        code == 200 and ver.get("constructorWrites") is True,
        str(ver)[:160],
    )
    check("not a mirror process", code == 200 and ver.get("mirror") is not True, str(ver)[:120])
    if code != 200 or ver.get("canary") is not True:
        print("Canary not reachable. Start: bash deploy/canary/run-local.sh")
        return 1

    pins_path = ROOT / "data" / "secrets" / "pins.json"
    pin = ""
    if pins_path.is_file():
        try:
            pins = json.loads(pins_path.read_text(encoding="utf-8"))
            pin = str(pins.get("manager") or pins.get("finance") or "").strip()
        except Exception:
            pin = ""
    if not pin:
        pin = str(os.environ.get("LG_BOARD_CANARY_PIN") or "").strip()

    code, login = call("POST", "/api/login", {"door": "studio", "role": "manager", "pin": pin})
    if login.get("needSeat"):
        seats = login.get("seats") or []
        seat_id = (seats[0] or {}).get("id") if seats else ""
        code, login = call(
            "POST",
            "/api/login",
            {"door": "studio", "role": "manager", "pin": pin, "seatId": seat_id},
        )
    sess = login.get("session") or {}
    role = sess.get("role") or "manager"
    actor = sess.get("personId") or "manager"
    people = (login.get("state") or {}).get("people") or []
    check("studio login", code == 200 and bool(sess), str(list(login.keys()) if isinstance(login, dict) else login))
    artist = next((p for p in people if p.get("role") in ("artist", "designer", "art_director")), None)
    aid = (artist or {}).get("id") or ""
    designers = [p for p in people if p.get("role") == "designer"]
    d1 = (designers[0] or {}).get("id") if designers else aid
    d2 = (designers[1] or {}).get("id") if len(designers) > 1 else ""
    art_dirs = [p for p in people if p.get("role") == "art_director"]
    programmers = [p for p in people if p.get("role") == "programmer"]
    ad1 = (art_dirs[0] or {}).get("id") if art_dirs else ""
    ad2 = (art_dirs[1] or {}).get("id") if len(art_dirs) > 1 else ""
    dev1 = (programmers[0] or {}).get("id") if programmers else ""

    sha_before = hashlib.sha256(DB.read_bytes()).hexdigest() if DB.exists() else ""

    code, shown = call("GET", "/api/constructor?cabinet=slotomania&month=2026-10")
    check("slotomania constructor", code == 200, str(shown.get("error") or "")[:80])

    name = f"DD-CANARY_{int(time.time()) % 100000}"
    code, created = call(
        "POST",
        "/api/tasks/create",
        {"role": role, "name": name, "line": "DD", "month": "2026-10", "actorId": actor, "clientId": "superplay"},
    )
    check("create card", code == 200 and created.get("ok"), created.get("error"))
    task = created.get("task") or {}
    tid = task.get("id") or ""

    code, upd = call(
        "POST",
        "/api/tasks/update",
        {
            "id": tid,
            "role": role,
            "actorId": actor,
            "shifts": 1.25,
            "assigneeId": aid,
            "brief": "canary brief",
            "studioStatus": "wip",
            "fromStatus": str(task.get("studioStatus") or "new"),
            "note": "canary status",
        },
    )
    check("update shifts/who/brief/status", code == 200 and not upd.get("error"), upd.get("error"))
    t = upd.get("task") or {}
    check("status wip", str(t.get("studioStatus") or "") == "wip", str(t.get("studioStatus")))
    check("brief survives constructor sync", str(t.get("brief") or "") == "canary brief", str(t.get("brief")))

    code, com = call(
        "POST",
        "/api/tasks/comment",
        {"id": tid, "role": role, "actorId": actor, "body": "canary client note"},
    )
    check("comment", code == 200 and not com.get("error"), com.get("error"))

    # --- Playtika LP Who · hours contract (Closed + empty lengths + clear lengths) ---
    if d1:
        pt_name = f"13143544985_CANARY_{int(time.time()) % 100000}"
        code, pt_created = call(
            "POST",
            "/api/tasks/create",
            {
                "role": role,
                "name": pt_name,
                "line": "SGH",
                "month": "2026-10",
                "actorId": actor,
                "clientId": "playtika",
            },
        )
        check("playtika create", code == 200 and pt_created.get("ok"), pt_created.get("error"))
        pt = pt_created.get("task") or {}
        pt_id = pt.get("id") or ""

        code, plain = call(
            "POST",
            "/api/tasks/update",
            {
                "id": pt_id,
                "role": role,
                "actorId": actor,
                "studioStatus": "closed",
                "fromStatus": str(pt.get("studioStatus") or "new"),
                "assigneeId": d1,
                "assigneeHours": 13,
                "lengthHours": [],
                "brief": "playtika hours brief",
                "urgent": True,
                "note": "plain total on Closed",
            },
        )
        pt1 = plain.get("task") or {}
        check(
            "playtika Closed plain total keeps 13h",
            code == 200
            and abs(float(pt1.get("assigneeHours") or 0) - 13) < 0.01
            and abs(float(pt1.get("hours") or 0) - 13) < 0.01
            and not (pt1.get("lengthHours") or []),
            str({k: pt1.get(k) for k in ("assigneeHours", "hours", "lengthHours", "studioStatus")}),
        )
        check(
            "playtika Closed still editable path (status closed, hours set)",
            str(pt1.get("studioStatus") or "") == "closed",
            str(pt1.get("studioStatus")),
        )
        check(
            "playtika brief survives hours save",
            str(pt1.get("brief") or "") == "playtika hours brief",
            str(pt1.get("brief")),
        )
        # Closed clears urgent on server by design — hours must remain.
        check(
            "playtika Closed drops urgent but keeps hours",
            pt1.get("urgent") is False and abs(float(pt1.get("assigneeHours") or 0) - 13) < 0.01,
            str({k: pt1.get(k) for k in ("urgent", "assigneeHours")}),
        )

        code, rolled = call(
            "POST",
            "/api/tasks/update",
            {
                "id": pt_id,
                "role": role,
                "actorId": actor,
                "assigneeHours": 99,
                "lengthHours": [{"sec": 30, "hours": 4}, {"sec": 15, "hours": 9}],
            },
        )
        pt2 = rolled.get("task") or {}
        check(
            "playtika non-empty lengths override typed total",
            code == 200 and abs(float(pt2.get("assigneeHours") or 0) - 13) < 0.01,
            str(pt2.get("assigneeHours")),
        )

        help_payload = []
        if d2:
            help_payload = [{"id": d2, "hours": 5, "lengthHours": [{"sec": 10, "hours": 5}]}]
        code, with_help = call(
            "POST",
            "/api/tasks/update",
            {
                "id": pt_id,
                "role": role,
                "actorId": actor,
                "assigneeHours": 8,
                "lengthHours": [{"sec": 30, "hours": 8}],
                "help": help_payload,
            },
        )
        pt3 = with_help.get("task") or {}
        help_ok = True
        if d2:
            help_row = (pt3.get("help") or [{}])[0]
            help_ok = (
                help_row.get("id") == d2
                and abs(float(help_row.get("hours") or 0) - 5) < 0.01
                and (help_row.get("lengthHours") or [{}])[0].get("sec") == 10
            )
        check(
            "playtika help lengthHours survive sync",
            code == 200 and help_ok and abs(float(pt3.get("hours") or 0) - (13 if d2 else 8)) < 0.01,
            str({"help": pt3.get("help"), "hours": pt3.get("hours")}),
        )

        code, cleared = call(
            "POST",
            "/api/tasks/update",
            {
                "id": pt_id,
                "role": role,
                "actorId": actor,
                "assigneeHours": 7,
                "lengthHours": [],
                "help": [{"id": d2, "hours": 3}] if d2 else [],
            },
        )
        pt4 = cleared.get("task") or {}
        check(
            "playtika clear lengths unlocks typed total",
            code == 200
            and abs(float(pt4.get("assigneeHours") or 0) - 7) < 0.01
            and not (pt4.get("lengthHours") or []),
            str({k: pt4.get(k) for k in ("assigneeHours", "hours", "lengthHours", "help")}),
        )

    # --- MGX Hours split must survive Save + constructor sync (not help:[]) ---
    mgx_id = ""
    if aid and d2:
        mgx_name = f"DD-HELP_{int(time.time()) % 100000}"
        code, mgx_created = call(
            "POST",
            "/api/tasks/create",
            {
                "role": role,
                "name": mgx_name,
                "line": "DD",
                "month": "2026-10",
                "actorId": actor,
                "clientId": "superplay",
            },
        )
        check("mgx create", code == 200 and mgx_created.get("ok"), mgx_created.get("error"))
        mgx = mgx_created.get("task") or {}
        mgx_id = mgx.get("id") or ""
        code, mgx_help = call(
            "POST",
            "/api/tasks/update",
            {
                "id": mgx_id,
                "role": role,
                "actorId": actor,
                "assigneeId": aid,
                "shifts": 2,
                "help": [{"id": d2, "hours": 4}],
                "brief": "mgx help brief",
                "studioStatus": "wip",
                "fromStatus": str(mgx.get("studioStatus") or "new"),
            },
        )
        m1 = mgx_help.get("task") or {}
        check(
            "mgx help split saved",
            code == 200
            and (m1.get("help") or [{}])[0].get("id") == d2
            and abs(float((m1.get("help") or [{}])[0].get("hours") or 0) - 4) < 0.01,
            str(m1.get("help")),
        )
        # Second save: status-only style payload that still includes help from the form.
        code, mgx_again = call(
            "POST",
            "/api/tasks/update",
            {
                "id": mgx_id,
                "role": role,
                "actorId": actor,
                "studioStatus": "revision",
                "fromStatus": "wip",
                "assigneeId": aid,
                "help": [{"id": d2, "hours": 4}],
                "note": "mgx second save",
            },
        )
        m2 = mgx_again.get("task") or {}
        check(
            "mgx help survives second save + sync",
            code == 200
            and str(m2.get("studioStatus") or "") == "revision"
            and (m2.get("help") or [{}])[0].get("id") == d2
            and abs(float((m2.get("help") or [{}])[0].get("hours") or 0) - 4) < 0.01
            and str(m2.get("brief") or "") == "mgx help brief",
            str({k: m2.get(k) for k in ("studioStatus", "help", "brief")}),
        )

    # --- Playables seats: AD / DEV / MD / help / DEV help ---
    play_id = ""
    if ad1 and dev1:
        play_name = f"SL-SEATS_{int(time.time()) % 100000}"
        code, play_created = call(
            "POST",
            "/api/tasks/create",
            {
                "role": role,
                "name": play_name,
                "line": "SL",
                "month": "2026-10",
                "actorId": actor,
                "clientId": "slotomania",
                "direction": "playables",
            },
        )
        check("playables create", code == 200 and play_created.get("ok"), play_created.get("error"))
        play = play_created.get("task") or {}
        play_id = play.get("id") or ""
        md_id = d1 or ""
        help_id = d2 or ""
        prog_help = [{"id": ad2, "hours": 2}] if ad2 and ad2 != ad1 else []
        code, play_upd = call(
            "POST",
            "/api/tasks/update",
            {
                "id": play_id,
                "role": role,
                "actorId": actor,
                "assigneeId": ad1,
                "assigneeHours": 5,
                "programmerId": dev1,
                "programmerHours": 8,
                "motionId": md_id,
                "motionHours": 3 if md_id else 0,
                "help": [{"id": help_id, "hours": 1}] if help_id else [],
                "programmerHelp": prog_help,
                "brief": "playables seats brief",
                "studioStatus": "wip",
                "fromStatus": str(play.get("studioStatus") or "new"),
            },
        )
        p1 = play_upd.get("task") or {}
        seats_ok = (
            code == 200
            and p1.get("assigneeId") == ad1
            and abs(float(p1.get("assigneeHours") or 0) - 5) < 0.01
            and p1.get("programmerId") == dev1
            and abs(float(p1.get("programmerHours") or 0) - 8) < 0.01
        )
        if md_id:
            seats_ok = seats_ok and p1.get("motionId") == md_id
        if help_id:
            seats_ok = seats_ok and (p1.get("help") or [{}])[0].get("id") == help_id
        if prog_help:
            seats_ok = seats_ok and (p1.get("programmerHelp") or [{}])[0].get("id") == ad2
        check(
            "playables seats saved",
            seats_ok,
            str(
                {
                    k: p1.get(k)
                    for k in (
                        "assigneeId",
                        "assigneeHours",
                        "programmerId",
                        "programmerHours",
                        "motionId",
                        "help",
                        "programmerHelp",
                    )
                }
            ),
        )
        code, play_again = call(
            "POST",
            "/api/tasks/update",
            {
                "id": play_id,
                "role": role,
                "actorId": actor,
                "studioStatus": "revision",
                "fromStatus": "wip",
                "assigneeId": ad1,
                "assigneeHours": 5,
                "programmerId": dev1,
                "programmerHours": 8,
                "motionId": md_id,
                "motionHours": 3 if md_id else 0,
                "help": [{"id": help_id, "hours": 1}] if help_id else [],
                "programmerHelp": prog_help,
                "note": "playables second save",
            },
        )
        p2 = play_again.get("task") or {}
        check(
            "playables seats survive second save + sync",
            code == 200
            and p2.get("assigneeId") == ad1
            and p2.get("programmerId") == dev1
            and str(p2.get("brief") or "") == "playables seats brief"
            and (not prog_help or (p2.get("programmerHelp") or [{}])[0].get("id") == ad2)
            and (not help_id or (p2.get("help") or [{}])[0].get("id") == help_id),
            str(
                {
                    k: p2.get(k)
                    for k in ("studioStatus", "assigneeId", "programmerId", "help", "programmerHelp", "brief")
                }
            ),
        )

    if DB.exists() and tid:
        sys.path.insert(0, str(ROOT))
        import board_env
        import client_io
        import constructor_io

        import copy

        import excel_io

        db = json.loads(DB.read_text(encoding="utf-8"))
        row = next(x for x in db["tasks"] if x["id"] == tid)
        order = constructor_io.project_order(row, client_io.of_task(row), constructor_io._people(db))
        check("ctor hours match card", float(order["values"]["hours"]) == float(row.get("hours") or 0))
        who_ids = {w.get("personId") for w in order["values"].get("who") or []}
        if aid:
            check("ctor who has assignee", aid in who_ids, str(who_ids))
        sha_after = hashlib.sha256(DB.read_bytes()).hexdigest()
        check("canary db changed", sha_after != sha_before)
        check("meta mode canary", (db.get("meta") or {}).get("mode") == "canary", str((db.get("meta") or {}).get("mode")))

        # Excel ingest → constructor sync must not wipe portal seats / brief / help.
        if mgx_id:
            snap = copy.deepcopy(db)
            mgx_row = next(x for x in snap["tasks"] if x["id"] == mgx_id)
            before_help = copy.deepcopy(mgx_row.get("help") or [])
            before_brief = str(mgx_row.get("brief") or "")
            before_status = str(mgx_row.get("studioStatus") or "")
            before_assignee = str(mgx_row.get("assigneeId") or "")
            parsed = {
                "sheet": "October",
                "rows": [
                    {
                        "name": str(mgx_row.get("name") or ""),
                        "line": str(mgx_row.get("line") or "DD"),
                        "hours": 99,
                        "shifts": 9,
                        "assigneeId": d2 or before_assignee,
                        "assigneeName": "Other",
                        "excelStatus": "closed",
                        "help": [],
                        "deadline": "2026-10-01",
                    }
                ],
            }
            excel_io.apply_to_db(snap, parsed, "2026-10")
            constructor_io.sync_task(snap, mgx_row)
            check(
                "excel ingest does not rewrite MGX seats/hours/status",
                str(mgx_row.get("studioStatus") or "") == before_status
                and str(mgx_row.get("assigneeId") or "") == before_assignee
                and mgx_row.get("help") == before_help
                and abs(float(mgx_row.get("hours") or 0) - 99) > 0.5,
                str(
                    {
                        k: mgx_row.get(k)
                        for k in ("studioStatus", "assigneeId", "help", "hours", "brief")
                    }
                ),
            )
            check(
                "excel→sync keeps MGX brief and help",
                str(mgx_row.get("brief") or "") == before_brief and mgx_row.get("help") == before_help,
                str({"brief": mgx_row.get("brief"), "help": mgx_row.get("help")}),
            )

        if play_id:
            snap = copy.deepcopy(db)
            play_row = next(x for x in snap["tasks"] if x["id"] == play_id)
            before = {
                "assigneeId": play_row.get("assigneeId"),
                "programmerId": play_row.get("programmerId"),
                "help": copy.deepcopy(play_row.get("help") or []),
                "programmerHelp": copy.deepcopy(play_row.get("programmerHelp") or []),
                "brief": play_row.get("brief"),
                "assigneeHours": play_row.get("assigneeHours"),
            }
            constructor_io.sync_task(snap, play_row)
            check(
                "playables ctor sync keeps AD/DEV/help/DEV-help",
                play_row.get("assigneeId") == before["assigneeId"]
                and play_row.get("programmerId") == before["programmerId"]
                and play_row.get("help") == before["help"]
                and play_row.get("programmerHelp") == before["programmerHelp"]
                and play_row.get("brief") == before["brief"]
                and abs(float(play_row.get("assigneeHours") or 0) - float(before["assigneeHours"] or 0)) < 0.01,
                str(
                    {
                        k: play_row.get(k)
                        for k in (
                            "assigneeId",
                            "programmerId",
                            "help",
                            "programmerHelp",
                            "brief",
                            "assigneeHours",
                        )
                    }
                ),
            )

        # Live gate must stay off when this process is not canary/mirror.
        saved = {k: os.environ.get(k) for k in ("LG_BOARD_CANARY", "LG_BOARD_MIRROR", "LG_BOARD_CONSTRUCTOR_WRITES")}
        try:
            os.environ.pop("LG_BOARD_CANARY", None)
            os.environ.pop("LG_BOARD_MIRROR", None)
            os.environ.pop("LG_BOARD_CONSTRUCTOR_WRITES", None)
            check("live default constructor writes off", board_env.constructor_writes() is False)
            check("live_constructor_writes helper off", board_env.live_constructor_writes() is False)
            os.environ["LG_BOARD_CONSTRUCTOR_WRITES"] = "1"
            check("live flag enables constructor writes", board_env.live_constructor_writes() is True)
        finally:
            for k, v in saved.items():
                if v is None:
                    os.environ.pop(k, None)
                else:
                    os.environ[k] = v

    print(f"\n{PASS} passed, {FAIL} failed")
    return 1 if FAIL else 0


if __name__ == "__main__":
    raise SystemExit(main())
