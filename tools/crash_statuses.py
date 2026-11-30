#!/usr/bin/env python3
"""Crash-test every board status marker and Playables/MGX transition logic.

Run:  python3 tools/crash_statuses.py
Optional live desk (already on :43141):  python3 tools/crash_statuses.py --live
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import urllib.error
import urllib.request
from http.cookiejar import CookieJar
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import direction_io as d  # noqa: E402
import excel_io  # noqa: E402

fails: list[tuple[str, str]] = []
oks: list[str] = []


def check(name: str, cond: bool, detail: str = "") -> None:
    if cond:
        oks.append(name)
        print(f"  ok  {name}")
    else:
        fails.append((name, detail))
        print(f" FAIL {name}" + (f" — {detail}" if detail else ""))


def card(**kw):
    base = {
        "id": "t-crash",
        "name": "DX-P-Crash",
        "department": "Playables",
        "direction": "playables",
        "line": "DX",
        "assigneeId": "artdir1",
        "programmerId": "programmer1",
        "motionId": "",
        "studioStatus": "new",
        "playableHtml": False,
        "resultUrl": "",
        "htmlUrl": "",
        "storyboardUrl": "",
        "sequenceUrl": "",
        "sequenceReady": False,
        "statusLog": [],
        "handedToLp": False,
        "handedBy": "",
    }
    base.update(kw)
    return base


def offline() -> None:
    js = (ROOT / "public/assets/app.js").read_text(encoding="utf-8")
    css = (ROOT / "public/assets/board.css").read_text(encoding="utf-8")
    notices = (ROOT / "public/assets/notices.js").read_text(encoding="utf-8")
    srv = (ROOT / "server.py").read_text(encoding="utf-8")

    pills = [
        "status-new",
        "status-wip",
        "status-htmlwip",
        "status-mdwip",
        "status-revision",
        "status-htmlfix",
        "status-tlcheck",
        "status-check",
        "status-done",
        "status-todev",
        "status-approve",
        "status-sentart",
        "status-senthtml",
        "status-finalart",
        "status-closed",
        "status-paused",
        "status-cancelled",
    ]
    for cls in pills:
        check(f"CSS .{cls}", f".{cls}" in css)

    for st in [
        "ready",
        "wip",
        "htmlwip",
        "mdwip",
        "fix",
        "htmlfix",
        "tlcheck",
        "check",
        "done",
        "appr",
        "closed",
        "quote",
        "artok",
        "sentart",
        "senthtml",
        "paused",
        "cancelled",
    ]:
        check(f"CSS status-btn st-{st}", f"st-{st}" in css)

    tone = js.split("function statusTonePill")[1].split("function statusChip")[0]
    for key in [
        "ready",
        "wip",
        "htmlwip",
        "mdwip",
        "fix",
        "htmlfix",
        "check",
        "done",
        "artok",
        "sentart",
        "senthtml",
        "appr",
        "closed",
        "paused",
        "cancelled",
    ]:
        check(f"statusTonePill maps {key}", f"{key}:" in tone)

    block = js.split("const STATUS = {")[1].split("};")[0]
    for m in re.finditer(r'(\w+):\s*\{\s*label:\s*"([^"]+)",\s*cls:\s*"([^"]+)"', block):
        _key, _label, cls = m.group(1), m.group(2), m.group(3)
        check(f"STATUS {_key} cls in CSS", f".{cls}" in css)

    for mark in sorted(set(re.findall(r'mark:\s*"(\w+)"', notices))):
        if not mark:
            continue
        check(f"notice-{mark} CSS", f".notice-{mark}" in css or f"notice-{mark}" in css)

    check("guide/excel use Pipeline pills", "statusTonePill" in js and "pill ${statusTonePill" in js)
    check("fromStatus race guard", "status changed on the desk" in srv and "fromStatus" in js)
    check("force_html path", "force_html" in srv and "force_html" in Path(ROOT / "direction_io.py").read_text(encoding="utf-8"))

    cases = [
        ("new", False, False, "Ready"),
        ("wip", False, False, "WIP · Art"),
        ("wip", True, True, "WIP · HTML"),
        ("check", False, False, "Check · Art"),
        ("check", True, True, "Check · HTML"),
        ("revision", False, False, "Need Fixing · Art"),
        ("revision", True, True, "Need Fixing · HTML"),
        ("clientart", False, False, "Sent · Art"),
        ("artready", True, True, "to DEV"),
        ("done", True, True, "Done"),
        ("approve", True, True, "Sent · HTML"),
        ("closed", True, False, "Closed"),
        ("paused", True, True, "On Pause"),
        ("cancelled", True, False, "Cancelled"),
    ]
    for st, html, expect, label in cases:
        t = card(studioStatus=st, playableHtml=html)
        if st in {"artready", "done", "approve"}:
            t["playableHtml"] = True
        got = d.playable_in_html(t)
        if st in {"closed", "cancelled"}:
            expect = False
        check(f"playable_in_html {st} html={html}", got is expect, f"got {got}")
        receipt = d.playable_status_receipt_label(t, st)
        check(f"receipt {st}", label in receipt, f"got {receipt!r}")

    md = card(studioStatus="wip", playableHtml=True, motionId="designer3", sequenceReady=False)
    check("WIP · MD pending", d.playable_md_pending(md))
    check("WIP · MD receipt", "MD" in d.playable_status_receipt_label(md, "wip"))

    t = card(studioStatus="revision", playableHtml=False)
    d.touch_playable_html(t, prev="closed", force_html=True)
    check("Closed→HTML force_html", t.get("playableHtml") is True)
    d.touch_playable_html(t, prev="closed")
    check("touch(prev=closed) keeps HTML", t.get("playableHtml") is True)
    d.touch_playable_html(t, prev="revision", force_art=True)
    check("force_art clears HTML", t.get("playableHtml") is False)

    art_html = card(
        studioStatus="revision",
        playableHtml=True,
        statusLog=[{"to": "revision", "from": "clientart"}],
    )
    d.touch_playable_html(art_html)  # ensure_crew: no prev
    check("Art→HTML survives heal", art_html.get("playableHtml") is True)
    d.touch_playable_html(art_html, prev="clientart")
    check("touch(prev=clientart) keeps HTML", art_html.get("playableHtml") is True)

    path = [
        ("new", False, None),
        ("wip", False, "art"),
        ("check", False, "art"),
        ("clientart", False, None),
        ("revision", False, "art"),
        ("check", False, "art"),
        ("artready", True, None),
        ("wip", True, "html"),
        ("check", True, "html"),
        ("done", True, None),
        ("approve", True, None),
        ("revision", True, "html"),
        ("closed", False, None),
    ]
    t = card()
    for st, expect_html, flavor in path:
        before = t.get("studioStatus")
        t["studioStatus"] = st
        if flavor == "art":
            d.touch_playable_html(t, prev=before, force_art=True)
        elif flavor == "html":
            d.touch_playable_html(t, prev=before, force_html=True)
        else:
            d.touch_playable_html(t, prev=before)
        check(
            f"path {before}->{st} ({flavor})",
            d.playable_in_html(t) is expect_html,
            f"flag={t.get('playableHtml')}",
        )

    for st in list(d.PLAY_STATUS) + ["tlcheck"]:
        check(f"excel fill {st}", excel_io.line_fill_for_status(st) is not None)

    ok_ad, _ = d.playable_can_set(
        "art_director", card(studioStatus="check", assigneeId="artdir1"), "revision", actor_id="artdir1"
    )
    check("AD cannot Need Fixing", not ok_ad)
    ok_dev, _ = d.playable_can_set(
        "programmer",
        card(studioStatus="check", playableHtml=True, programmerId="programmer1"),
        "revision",
        actor_id="programmer1",
    )
    check("DEV cannot Need Fixing", not ok_dev)

    art = card(studioStatus="clientart")
    check("note bounce Art", d.apply_client_note_bounce(art, "manager") and not d.playable_in_html(art))
    html = card(studioStatus="approve", playableHtml=True)
    check("note bounce HTML", d.apply_client_note_bounce(html, "manager") and d.playable_in_html(html))
    closed = card(studioStatus="closed")
    check("note bounce skips Closed", not d.apply_client_note_bounce(closed, "manager"))


def live(base: str = "http://127.0.0.1:43141") -> None:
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
            with opener.open(req, timeout=30) as res:
                return res.status, json.loads(res.read().decode() or "{}")
        except urllib.error.HTTPError as e:
            body = e.read().decode()
            try:
                return e.code, json.loads(body or "{}")
            except Exception:
                return e.code, {"error": body}
        except Exception as e:
            return 0, {"error": str(e)}

    code, out = api("/api/version")
    check("desk up", code == 200 and out.get("ok"), str(out)[:120])
    if code != 200:
        return

    code, out = api("/api/login", {"door": "studio", "role": "manager", "pin": "1726"})
    check("LP login", code == 200, str(out.get("error")))
    people = (out.get("state") or {}).get("people") or []
    actor = next((p["id"] for p in people if p.get("role") == "manager"), "manager")

    import time

    name = f"DX-P-CRASH-{int(time.time()) % 100000}"
    code, out = api(
        "/api/tasks/create",
        {
            "name": name,
            "direction": "playables",
            "department": "Playables",
            "line": "DX",
            "month": "2026-11",
            "role": "manager",
            "actorId": actor,
            "assigneeId": "artdir1",
            "programmerId": "programmer1",
            "hours": 4,
        },
    )
    task = out.get("task") or next(
        (t for t in (out.get("state") or {}).get("tasks") or [] if t.get("name") == name), None
    )
    tid = (task or {}).get("id")
    check("create playable", code == 200 and bool(tid), str(out.get("error")))

    def upd(**kw):
        return api("/api/tasks/update", {"id": tid, "actorId": actor, "role": "manager", **kw})

    code, out = upd(studioStatus="artready", fromStatus="new", note="skip to DEV")
    check("to DEV", code == 200 and out.get("acceptedStatus") == "artready", str(out.get("error")))
    check("to DEV HTML lock", (out.get("task") or {}).get("playableHtml") is True)

    code, out = upd(studioStatus="wip", fromStatus="artready", htmlWip=True, note="WIP HTML")
    check("WIP HTML", code == 200 and (out.get("task") or {}).get("playableHtml") is True)

    code, out = upd(
        studioStatus="check",
        fromStatus="wip",
        htmlWip=True,
        resultUrl="https://play.example/crash",
        htmlUrl="https://play.example/crash",
        note="Check HTML",
    )
    check("Check HTML", code == 200 and out.get("acceptedStatus") == "check")

    code, out = upd(studioStatus="done", fromStatus="check", note="Done")
    check("Done", code == 200 and out.get("acceptedStatus") == "done")

    code, out = api("/api/export-monday", {"ids": [tid], "role": "manager", "actorId": actor})
    st = next(
        (t.get("studioStatus") for t in (out.get("state") or {}).get("tasks") or [] if t.get("id") == tid),
        None,
    )
    check("Sent HTML", st == "approve", f"st={st}")

    code, out = upd(studioStatus="revision", fromStatus="approve", htmlWip=True, note="Fix HTML")
    check("Need Fixing HTML", code == 200 and (out.get("task") or {}).get("playableHtml") is True)

    code, out = upd(studioStatus="closed", fromStatus="revision", note="close")
    check("Closed", code == 200 and out.get("acceptedStatus") == "closed")
    code, out = upd(studioStatus="revision", fromStatus="closed", htmlWip=True, note="Fix HTML from Closed")
    check("Closed→Fix HTML sticks", code == 200 and (out.get("task") or {}).get("playableHtml") is True)

    code, out = upd(studioStatus="revision", fromStatus="revision", note="noop")
    check("noop keeps HTML", (out.get("task") or {}).get("playableHtml") is True)

    code, out = upd(studioStatus="closed", fromStatus="approve", note="stale")
    check("stale fromStatus 409", code == 409, f"code={code}")

    code, out = upd(studioStatus="revision", fromStatus="revision", artBounce=True, note="Fix Art")
    check("switch Fix Art", code == 200 and (out.get("task") or {}).get("playableHtml") is False)

    api("/api/tasks/delete", {"id": tid, "role": "manager", "actorId": actor})

    # MGX smoke
    name = f"DD-MGX-CRASH-{int(time.time()) % 100000}"
    code, out = api(
        "/api/tasks/create",
        {
            "name": name,
            "direction": "mgx",
            "department": "MGX",
            "line": "DD",
            "month": "2026-11",
            "role": "manager",
            "actorId": actor,
            "assigneeId": "designer1",
            "shifts": 1,
        },
    )
    task = out.get("task") or next(
        (t for t in (out.get("state") or {}).get("tasks") or [] if t.get("name") == name), None
    )
    mid = (task or {}).get("id")
    check("create MGX", code == 200 and bool(mid), str(out.get("error")))
    for nxt, fr, extra in [
        ("wip", "new", {}),
        ("tlcheck", "wip", {"resultUrl": "https://drive.example/x"}),
        ("done", "tlcheck", {}),
        ("closed", "done", {}),
    ]:
        code, out = api(
            "/api/tasks/update",
            {
                "id": mid,
                "actorId": actor,
                "role": "manager",
                "studioStatus": nxt,
                "fromStatus": fr,
                "note": f"MGX {nxt}",
                **extra,
            },
        )
        check(f"MGX {fr}→{nxt}", code == 200 and out.get("acceptedStatus") == nxt, str(out.get("error")))
    api("/api/tasks/delete", {"id": mid, "role": "manager", "actorId": actor})


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--live", action="store_true", help="Also hit the desk on :43141")
    args = ap.parse_args()
    print("== offline ==")
    offline()
    if args.live:
        print("== live ==")
        live()
    print(f"\n{len(oks)} passed, {len(fails)} failed")
    for name, detail in fails:
        print(f"  FAIL  {name}: {detail}")
    return 1 if fails else 0


if __name__ == "__main__":
    raise SystemExit(main())
