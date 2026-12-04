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

    code, com = call(
        "POST",
        "/api/tasks/comment",
        {"id": tid, "role": role, "actorId": actor, "body": "canary client note"},
    )
    check("comment", code == 200 and not com.get("error"), com.get("error"))

    if DB.exists() and tid:
        sys.path.insert(0, str(ROOT))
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

    print(f"\n{PASS} passed, {FAIL} failed")
    return 1 if FAIL else 0


if __name__ == "__main__":
    raise SystemExit(main())
