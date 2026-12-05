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

    if DB.exists() and tid:
        sys.path.insert(0, str(ROOT))
        import board_env
        import client_io
        import constructor_io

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
