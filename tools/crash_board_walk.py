#!/usr/bin/env python3
"""Full live board walk: AD → LP → DEV → LP → client, plus MGX and Playtika.

Run against a desk already on :43141:
  python3 tools/crash_board_walk.py
"""
from __future__ import annotations

import json
import sys
import time
import urllib.error
import urllib.request
from http.cookiejar import CookieJar
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import auth_io  # noqa: E402

fails: list[tuple[str, str]] = []
oks: list[str] = []


def _desk_pin(role: str) -> str:
    pins = auth_io.ensure_pins()
    key = {
        "finance": "finance",
        "manager": "manager",
        "teamlead": "teamlead",
        "designer": "designer",
        "art_director": "art_director",
        "programmer": "programmer",
    }.get(role, role)
    return str(pins.get(key) or "")


def check(name: str, cond: bool, detail: str = "") -> None:
    if cond:
        oks.append(name)
        print(f"  ok  {name}")
    else:
        fails.append((name, detail))
        print(f" FAIL {name}" + (f" — {detail}" if detail else ""))


def main(base: str = "http://127.0.0.1:43141") -> int:
    jar = CookieJar()
    opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(jar))

    def api(path: str, payload=None):
        data = None
        headers = {"Accept": "application/json"}
        if payload is not None:
            data = json.dumps(payload).encode()
            headers["Content-Type"] = "application/json"
        req = urllib.request.Request(
            base + path, data=data, headers=headers, method="POST" if data else "GET"
        )
        try:
            with opener.open(req, timeout=45) as res:
                return res.status, json.loads(res.read().decode() or "{}")
        except urllib.error.HTTPError as e:
            body = e.read().decode()
            try:
                return e.code, json.loads(body or "{}")
            except Exception:
                return e.code, {"error": body}
        except Exception as e:
            return 0, {"error": str(e)}

    def login(role: str, pin: str, **extra):
        api("/api/logout", {})
        return api("/api/login", {"door": "studio", "role": role, "pin": pin, **extra})

    stamp = int(time.time()) % 100000
    board = f"https://drive.google.com/drive/folders/walk-board-{stamp}"
    html = f"https://play.example/walk-html-{stamp}"
    seq = f"https://drive.google.com/file/d/walk-seq-{stamp}/view"

    code, out = api("/api/version")
    check("desk up", code == 200 and out.get("ok"), str(out)[:120])
    if code != 200:
        return 1

    # --- Playables full loop with MD ---
    code, out = login("manager", _desk_pin("manager"))
    check("LP login", code == 200, str(out.get("error")))
    name = f"DX-P-WALK-{stamp}"
    code, out = api(
        "/api/tasks/create",
        {
            "name": name,
            "direction": "playables",
            "department": "Playables",
            "line": "DX",
            "month": "2026-11",
            "role": "manager",
            "hours": 8,
        },
    )
    task = out.get("task") or next(
        (t for t in (out.get("state") or {}).get("tasks") or [] if t.get("name") == name),
        None,
    )
    tid = (task or {}).get("id")
    check("create Playables", code == 200 and bool(tid), str(out.get("error")))

    def lp(**kw):
        return api("/api/tasks/update", {"id": tid, "role": "manager", "actorId": "manager", **kw})

    code, out = lp(
        assigneeId="artdir1",
        programmerId="programmer1",
        motionId="designer3",
        fromStatus="new",
        note="seat AD DEV MD",
    )
    t = out.get("task") or {}
    check(
        "seat AD+DEV+MD",
        code == 200
        and t.get("assigneeId") == "artdir1"
        and t.get("programmerId") == "programmer1"
        and t.get("motionId") == "designer3",
        str(t),
    )

    # AD art loop
    code, out = login("art_director", _desk_pin("designer"), seatId="artdir1")
    sess = out.get("session") or {}
    check("AD login", code == 200 and sess.get("role") == "art_director", str(out.get("error")))
    ad = sess.get("personId") or "artdir1"
    code, out = api(
        "/api/tasks/update",
        {
            "id": tid,
            "role": "art_director",
            "actorId": ad,
            "fromStatus": "new",
            "studioStatus": "wip",
            "resultUrl": board,
            "note": "AD WIP",
        },
    )
    check("AD WIP", code == 200 and out.get("acceptedStatus") == "wip", str(out.get("error")))
    code, out = api(
        "/api/tasks/update",
        {
            "id": tid,
            "role": "art_director",
            "actorId": ad,
            "fromStatus": "wip",
            "studioStatus": "check",
            "resultUrl": board,
            "handed": True,
            "note": "AD Send to LP",
        },
    )
    check("AD Send to LP", code == 200 and out.get("acceptedStatus") == "check", str(out.get("error")))

    # LP → to DEV
    code, out = login("manager", _desk_pin("manager"))
    check("LP back", code == 200)
    code, out = lp(studioStatus="artready", fromStatus="check", note="to DEV")
    check("to DEV", code == 200 and (out.get("task") or {}).get("playableHtml") is True, str(out.get("error")))

    # MD sequence then Send to DEV
    code, out = login("designer", _desk_pin("designer"), seatId="designer3")
    sess = out.get("session") or {}
    check("MD login", code == 200 and sess.get("role") == "designer", str(out.get("error") or sess))
    md = sess.get("personId") or "designer3"
    code, out = api(
        "/api/tasks/update",
        {
            "id": tid,
            "role": "designer",
            "actorId": md,
            "fromStatus": "artready",
            "studioStatus": "wip",
            "sequenceUrl": seq,
            "note": "MD WIP sequence",
        },
    )
    # artready→wip may be blocked for MD; try revision/wip path via LP first
    if code != 200:
        login("manager", _desk_pin("manager"))
        lp(studioStatus="wip", fromStatus="artready", htmlWip=True, mdWip=True, note="WIP MD")
        code, out = login("designer", _desk_pin("designer"), seatId="designer3")
        sess = out.get("session") or {}
        md = sess.get("personId") or "designer3"
        code, out = api(
            "/api/tasks/update",
            {
                "id": tid,
                "role": "designer",
                "actorId": md,
                "fromStatus": "wip",
                "studioStatus": "check",
                "sequenceUrl": seq,
                "handed": True,
                "note": "MD Send to DEV",
            },
        )
    else:
        # if WIP worked, hand sequence
        fr = (out.get("task") or {}).get("studioStatus") or "wip"
        code, out = api(
            "/api/tasks/update",
            {
                "id": tid,
                "role": "designer",
                "actorId": md,
                "fromStatus": fr,
                "studioStatus": "check",
                "sequenceUrl": seq,
                "handed": True,
                "note": "MD Send to DEV",
            },
        )
    check(
        "MD Send to DEV",
        code == 200 and (out.get("task") or {}).get("sequenceUrl") == seq,
        str(out.get("error") or out.get("task")),
    )

    # DEV HTML (distinct URL) Send to LP
    code, out = login("programmer", _desk_pin("designer"), seatId="programmer1")
    sess = out.get("session") or {}
    check("DEV login", code == 200 and sess.get("role") == "programmer", str(out.get("error")))
    dev = sess.get("personId") or "programmer1"
    fr = "check"
    # ensure WIP HTML
    code, out = api(
        "/api/tasks/update",
        {
            "id": tid,
            "role": "programmer",
            "actorId": dev,
            "fromStatus": fr,
            "studioStatus": "wip",
            "resultUrl": html,
            "htmlUrl": html,
            "note": "DEV WIP HTML",
        },
    )
    if code != 200:
        # maybe still artready/wip from MD path
        login("manager", _desk_pin("manager"))
        lp(studioStatus="wip", fromStatus=(out.get("task") or {}).get("studioStatus") or "check", htmlWip=True)
        login("programmer", _desk_pin("designer"), seatId="programmer1")
        code, out = api(
            "/api/tasks/update",
            {
                "id": tid,
                "role": "programmer",
                "actorId": dev,
                "fromStatus": "wip",
                "studioStatus": "wip",
                "resultUrl": html,
                "htmlUrl": html,
                "note": "DEV paste HTML",
            },
        )
    check("DEV paste HTML", code == 200 and (out.get("task") or {}).get("htmlUrl") == html, str(out.get("error")))
    code, out = api(
        "/api/tasks/update",
        {
            "id": tid,
            "role": "programmer",
            "actorId": dev,
            "fromStatus": "wip",
            "studioStatus": "check",
            "resultUrl": html,
            "htmlUrl": html,
            "handed": True,
            "note": "DEV Send to LP",
        },
    )
    check("DEV Send to LP", code == 200 and out.get("acceptedStatus") == "check", str(out.get("error")))

    # LP Done → client → Closed (shared-Drive paste covered in crash_statuses.py)
    login("manager", _desk_pin("manager"))
    code, out = lp(studioStatus="done", fromStatus="check", note="Done")
    check("Done", code == 200 and out.get("acceptedStatus") == "done", str(out.get("error")))
    code, out = api("/api/export-monday", {"ids": [tid], "role": "manager", "actorId": "manager"})
    st = next(
        (t.get("studioStatus") for t in (out.get("state") or {}).get("tasks") or [] if t.get("id") == tid),
        None,
    )
    check("HTML · Client", st == "approve", f"st={st}")
    code, out = lp(studioStatus="closed", fromStatus="approve", note="Closed")
    check("Closed", code == 200 and out.get("acceptedStatus") == "closed", str(out.get("error")))

    # Need Fixing HTML from Closed
    code, out = lp(studioStatus="revision", fromStatus="closed", htmlWip=True, note="reopen HTML")
    check("Closed→Need Fixing HTML", code == 200 and (out.get("task") or {}).get("playableHtml") is True)

    api("/api/tasks/delete", {"id": tid, "role": "manager", "actorId": "manager"})

    # Dedicated ConnectTunes-style card: shared Drive folder as HTML
    shared_name = f"DS-P-WALK-SHARE-{stamp}"
    code, out = api(
        "/api/tasks/create",
        {
            "name": shared_name,
            "direction": "playables",
            "department": "Playables",
            "line": "DS",
            "month": "2026-11",
            "role": "manager",
            "hours": 4,
        },
    )
    sid = (out.get("task") or {}).get("id")
    check("create shared-Drive card", code == 200 and bool(sid), str(out.get("error")))
    if sid:
        lp_s = lambda **kw: api("/api/tasks/update", {"id": sid, "role": "manager", "actorId": "manager", **kw})
        lp_s(assigneeId="artdir1", programmerId="programmer1", fromStatus="new")
        lp_s(studioStatus="wip", fromStatus="new", resultUrl=board, note="art")
        lp_s(studioStatus="check", fromStatus="wip", resultUrl=board, handed=True)
        lp_s(studioStatus="artready", fromStatus="check", note="to DEV")
        lp_s(studioStatus="wip", fromStatus="artready", htmlWip=True)
        login("programmer", _desk_pin("designer"), seatId="programmer1")
        code, out = api(
            "/api/tasks/update",
            {
                "id": sid,
                "role": "programmer",
                "actorId": "programmer1",
                "fromStatus": "wip",
                "resultUrl": board,
                "htmlUrl": board,
                "note": "shared Drive paste",
            },
        )
        check(
            "shared Drive HTML paste sticks",
            code == 200 and (out.get("task") or {}).get("htmlUrl") == board,
            str(out.get("error") or out.get("task")),
        )
        code, out = api(
            "/api/tasks/update",
            {
                "id": sid,
                "role": "programmer",
                "actorId": "programmer1",
                "fromStatus": "wip",
                "studioStatus": "check",
                "resultUrl": board,
                "htmlUrl": board,
                "handed": True,
                "note": "shared Drive Send to LP",
            },
        )
        check("shared Drive Send to LP", code == 200 and out.get("acceptedStatus") == "check", str(out.get("error")))
        login("manager", _desk_pin("manager"))
        api("/api/tasks/delete", {"id": sid, "role": "manager", "actorId": "manager"})

    # --- MGX MD → TL Check → Done ---
    mgx = f"DD-WALK-{stamp}"
    code, out = api(
        "/api/tasks/create",
        {"name": mgx, "direction": "mgx", "department": "MGX", "line": "DD", "month": "2026-11", "role": "manager"},
    )
    mid = (out.get("task") or {}).get("id")
    check("create MGX", code == 200 and bool(mid), str(out.get("error")))
    api("/api/tasks/update", {"id": mid, "role": "manager", "actorId": "manager", "assigneeId": "designer3", "fromStatus": "new"})
    login("designer", _desk_pin("designer"), seatId="designer3")
    code, out = api(
        "/api/tasks/update",
        {
            "id": mid,
            "role": "designer",
            "actorId": "designer3",
            "fromStatus": "new",
            "studioStatus": "wip",
            "resultUrl": "https://drive.example/mgx-walk",
            "note": "MGX WIP",
        },
    )
    check("MGX WIP", code == 200, str(out.get("error")))
    code, out = api(
        "/api/tasks/update",
        {
            "id": mid,
            "role": "designer",
            "actorId": "designer3",
            "fromStatus": "wip",
            "studioStatus": "tlcheck",
            "resultUrl": "https://drive.example/mgx-walk",
            "handed": True,
            "note": "MGX TL Check",
        },
    )
    check("MGX TL Check", code == 200 and out.get("acceptedStatus") == "tlcheck", str(out.get("error")))
    login("manager", _desk_pin("manager"))
    # TL does Done; LP can also
    code, out = api(
        "/api/tasks/update",
        {
            "id": mid,
            "role": "manager",
            "actorId": "manager",
            "fromStatus": "tlcheck",
            "studioStatus": "done",
            "note": "MGX Done",
        },
    )
    check("MGX Done", code == 200 and out.get("acceptedStatus") == "done", str(out.get("error")))
    api("/api/tasks/delete", {"id": mid, "role": "manager", "actorId": "manager"})

    # --- Playtika: hours (not shifts), no TL, designer → LP Done ---
    code, out = api(
        "/api/tasks/create",
        {
            "name": f"1999{str(stamp).zfill(6)[-6:]}",
            "direction": "mgx",
            "department": "MGX",
            "clientId": "playtika",
            "line": "SGH",
            "month": "2026-11",
            "role": "manager",
            "actorId": "manager",
        },
    )
    pt = out.get("task") or {}
    pid = pt.get("id")
    check(
        "create Playtika MGX",
        code == 200 and bool(pid) and pt.get("clientId") == "playtika" and pt.get("line") == "SGH",
        str(out.get("error") or pt),
    )
    if pid:
        code, out = api(
            "/api/tasks/update",
            {
                "id": pid,
                "actorId": "manager",
                "role": "manager",
                "assigneeId": "designer1",
                "assigneeHours": 12,
                "fromStatus": "new",
                "note": "Playtika hours + seat Sergey",
            },
        )
        task = out.get("task") or {}
        check(
            "Playtika people hours sync to bank",
            code == 200
            and float(task.get("assigneeHours") or 0) == 12
            and float(task.get("hours") or 0) == 12
            and float(task.get("shifts") or 0) == 0,
            str({k: task.get(k) for k in ("hours", "assigneeHours", "shifts")} | {"err": out.get("error")}),
        )
        code, out = api(
            "/api/tasks/update",
            {
                "id": pid,
                "actorId": "manager",
                "role": "manager",
                "assigneeId": "designer1",
                "assigneeHours": 8,
                "help": [{"id": "designer2", "hours": 4}],
                "fromStatus": (out.get("task") or task).get("studioStatus") or "new",
                "note": "Playtika Who · hours split",
            },
        )
        task = out.get("task") or {}
        check(
            "Playtika Who · hours split",
            code == 200
            and float(task.get("assigneeHours") or 0) == 8
            and len(task.get("help") or []) == 1
            and float((task.get("help") or [{}])[0].get("hours") or 0) == 4
            and float(task.get("hours") or 0) == 12,
            str({k: task.get(k) for k in ("hours", "assigneeHours", "help")} | {"err": out.get("error")}),
        )
        code, out = api(
            "/api/tasks/update",
            {
                "id": pid,
                "actorId": "manager",
                "role": "manager",
                "assigneeHours": 10,
                "help": [{"id": "designer2", "hours": 5}],
                "fromStatus": task.get("studioStatus") or "new",
                "note": "Playtika bank = people total",
            },
        )
        task = out.get("task") or {}
        check(
            "Playtika bank hours follow people total",
            code == 200
            and float(task.get("assigneeHours") or 0) == 10
            and float(task.get("hours") or 0) == 15,
            str({k: task.get(k) for k in ("hours", "assigneeHours", "help")} | {"err": out.get("error")}),
        )
        code, out = api(
            "/api/tasks/update",
            {
                "id": pid,
                "actorId": "manager",
                "role": "manager",
                "shifts": 2,
                "fromStatus": task.get("studioStatus") or "new",
            },
        )
        check(
            "Playtika rejects shifts",
            code == 400 and "hours" in str(out.get("error") or "").lower(),
            str(out.get("error")),
        )
        code, out = api(
            "/api/tasks/update",
            {
                "id": pid,
                "actorId": "designer1",
                "role": "designer",
                "studioStatus": "wip",
                "fromStatus": "new",
                "note": "Sergey WIP",
            },
        )
        check("Playtika WIP", code == 200 and out.get("acceptedStatus") == "wip", str(out.get("error")))
        code, out = api(
            "/api/tasks/update",
            {
                "id": pid,
                "actorId": "designer1",
                "role": "designer",
                "studioStatus": "done",
                "fromStatus": "wip",
                "resultUrl": "https://drive.google.com/drive/folders/playtika-pack",
                "note": "Sergey Send to LP — no TL",
            },
        )
        check(
            "Playtika designer Done without TL",
            code == 200 and out.get("acceptedStatus") == "done",
            str(out.get("error")),
        )
        api("/api/tasks/delete", {"id": pid, "role": "manager", "actorId": "manager"})

    # routes
    for path, label in [("/playtika", "Playtika page"), ("/slotomania", "Slotomania page"), ("/superplay", "SuperPlay page")]:
        try:
            req = urllib.request.Request(base + path, headers={"Accept": "text/html"})
            with opener.open(req, timeout=20) as res:
                body = res.read().decode()
                check(label, res.status == 200 and "boardsNav" in body, f"status={res.status}")
        except Exception as e:
            check(label, False, str(e))

    print(f"\n{len(oks)} passed, {len(fails)} failed")
    for name, detail in fails:
        print(f"  FAIL  {name}: {detail}")
    return 1 if fails else 0


if __name__ == "__main__":
    raise SystemExit(main())
