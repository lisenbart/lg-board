#!/usr/bin/env python3
"""HTTP scenarios against a running mirror desk (default http://127.0.0.1:43151).

Requires: bash deploy/mirror/run-local.sh already up.
Run: python3 tools/run_mirror_scenarios.py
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
BASE = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:43151"
DB = ROOT / "data" / "mirror-desk" / "db.json"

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

    print(f"Mirror scenarios → {BASE}")
    code, ver = call("GET", "/api/version")
    check("version mirror", code == 200 and ver.get("mirror") is True, str(ver)[:120])
    if code != 200:
        print("Mirror not reachable. Start: bash deploy/mirror/run-local.sh")
        return 1

    pins_path = ROOT / "data" / "secrets" / "pins.json"
    pin = ""
    if pins_path.is_file():
        try:
            pin = str(json.loads(pins_path.read_text(encoding="utf-8")).get("manager") or "").strip()
        except Exception:
            pin = ""
    if not pin:
        pin = str(os.environ.get("LG_BOARD_MIRROR_PIN") or "").strip()
    code, login = call("POST", "/api/login", {"door": "mirror", "pin": pin})
    sess = login.get("session") or {}
    role = sess.get("role") or "manager"
    actor = sess.get("personId") or "manager"
    people = (login.get("state") or {}).get("people") or []
    check("mirror login", code == 200 and bool(sess), str(list(login.keys()) if isinstance(login, dict) else login))
    artist = next((p for p in people if p.get("role") in ("artist", "designer", "art_director")), None)
    aid = (artist or {}).get("id") or ""

    sha_before = hashlib.sha256(DB.read_bytes()).hexdigest() if DB.exists() else ""

    code, shown = call("GET", "/api/constructor?cabinet=slotomania&month=2026-10")
    check("slotomania constructor", code == 200, str(shown.get("error") or "")[:80])
    if code == 200:
        orders = shown.get("orders") or []
        places = shown.get("places") or []
        fields = [f.get("key") for f in shown.get("fields") or []]
        check("fields hours/deadline/who", fields[:3] == ["hours", "deadline", "who"], str(fields))
        check(
            "places sum == orders",
            sum(p.get("orders") or 0 for p in places) == len(orders),
        )
        check(
            "updates align",
            len(shown.get("updates") or []) == sum(len(o.get("updates") or []) for o in orders),
        )
        dump = json.dumps(shown)
        check("no pin secret", "\"pin\"" not in dump)

    code, bad = call("GET", "/api/constructor?cabinet=no-such&month=2026-10")
    check("unknown cabinet 404", code == 404, str(bad)[:80])

    code, empty = call("GET", "/api/constructor?cabinet=slotomania&month=2099-01")
    check("empty month", code == 200 and empty.get("orders") == [], str(empty.get("error")))

    for cid, need in (
        ("playtika", ("playtika:mgx:SGH", "playtika:mgx:JPT")),
        ("superplay", ("superplay:mgx:DD", "superplay:playables:DD")),
    ):
        code, pack = call("GET", f"/api/constructor?cabinet={cid}&month=2026-10")
        ids = [p.get("id") for p in (pack.get("places") or [])]
        check(f"{cid} shelves", code == 200 and all(x in ids for x in need), str(ids))

    # Typical writes: create → shifts/who/brief/status → constructor agrees
    name = f"DD-SCEN_{int(time.time()) % 100000}"
    code, created = call(
        "POST",
        "/api/tasks/create",
        {"role": role, "name": name, "line": "DD", "month": "2026-10", "actorId": actor},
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
            "shifts": 1.5,
            "assigneeId": aid,
            "brief": "scenario brief",
            "studioStatus": "wip",
            "fromStatus": str(task.get("studioStatus") or "new"),
            "note": "scenario status",
        },
    )
    check("update shifts/who/brief/status", code == 200 and not upd.get("error"), upd.get("error"))
    t = upd.get("task") or {}
    check("shifts landed", float(t.get("shifts") or 0) == 1.5, str(t.get("shifts")))
    check("hours from shifts", float(t.get("hours") or 0) > 0, str(t.get("hours")))
    check("assignee landed", (not aid) or t.get("assigneeId") == aid, str(t.get("assigneeId")))
    check("brief landed", str(t.get("brief") or "") == "scenario brief", str(t.get("brief")))
    check("status wip", str(t.get("studioStatus") or "") == "wip", str(t.get("studioStatus")))

    code, com = call(
        "POST",
        "/api/tasks/comment",
        {"id": tid, "role": role, "actorId": actor, "body": "scenario client note"},
    )
    check("comment", code == 200 and not com.get("error"), com.get("error"))

    if DB.exists() and tid:
        import sys as _sys

        _sys.path.insert(0, str(ROOT))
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
        check("mirror db changed", sha_after != sha_before)

    print(f"\n{PASS} passed, {FAIL} failed")
    return 1 if FAIL else 0


if __name__ == "__main__":
    raise SystemExit(main())
