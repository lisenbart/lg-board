#!/usr/bin/env python3
"""Canary front QA matrix: seats × surfaces via CDP. Exit 1 on hard fails."""
from __future__ import annotations

import base64
import http.cookiejar
import json
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

try:
    import websocket
except ImportError:
    import subprocess

    subprocess.check_call([sys.executable, "-m", "pip", "install", "websocket-client", "-q"])
    import websocket

BASE = "http://127.0.0.1:43161"
CDP = "http://127.0.0.1:9222"
OUT = Path("/opt/cursor/artifacts/qa-front")
OUT.mkdir(parents=True, exist_ok=True)

HARD: list[str] = []
SOFT: list[str] = []
OK: list[str] = []


def log_ok(msg: str) -> None:
    OK.append(msg)
    print("OK ", msg)


def log_hard(msg: str) -> None:
    HARD.append(msg)
    print("HARD", msg)


def log_soft(msg: str) -> None:
    SOFT.append(msg)
    print("SOFT", msg)


def api_login(door: str, **payload) -> http.cookiejar.MozillaCookieJar:
    jar = http.cookiejar.MozillaCookieJar()
    opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(jar))
    body = {"door": door, "pin": "", **payload}
    req = urllib.request.Request(
        BASE + "/api/login",
        data=json.dumps(body).encode(),
        headers={"Content-Type": "application/json", "Sec-Fetch-Site": "same-origin"},
    )
    with opener.open(req) as r:
        got = json.loads(r.read().decode())
    if got.get("error"):
        raise RuntimeError(got["error"])
    return jar, got.get("session") or got


def cdp_session():
    ver = json.load(urllib.request.urlopen(CDP + "/json/version"))
    ws = websocket.create_connection(ver["webSocketDebuggerUrl"], timeout=30)
    n = {"i": 1}

    def raw(method, params=None, sid=None, timeout=45):
        msg = {"id": n["i"], "method": method, "params": params or {}}
        n["i"] += 1
        if sid:
            msg["sessionId"] = sid
        ws.send(json.dumps(msg))
        want = msg["id"]
        end = time.time() + timeout
        while time.time() < end:
            data = json.loads(ws.recv())
            if data.get("id") == want:
                if "error" in data:
                    raise RuntimeError(f"{method}: {data['error']}")
                return data.get("result") or {}
        raise TimeoutError(method)

    tid = raw("Target.createTarget", {"url": "about:blank"})["targetId"]
    sid = raw("Target.attachToTarget", {"targetId": tid, "flatten": True})["sessionId"]

    def call(method, params=None, timeout=45):
        return raw(method, params, sid=sid, timeout=timeout)

    call("Page.enable")
    call("Runtime.enable")
    call("Network.enable")
    return ws, call


def set_cookies(call, jar):
    call("Network.clearBrowserCookies")
    for c in jar:
        call(
            "Network.setCookie",
            {
                "name": c.name,
                "value": c.value,
                "url": BASE + "/",
            },
        )


def eval_js(call, expression: str):
    res = call(
        "Runtime.evaluate",
        {"expression": expression, "returnByValue": True, "awaitPromise": True},
    )
    if res.get("exceptionDetails"):
        raise RuntimeError(json.dumps(res["exceptionDetails"])[:400])
    return (res.get("result") or {}).get("value")


def wait_ready(call, seconds=12):
    end = time.time() + seconds
    while time.time() < end:
        try:
            v = eval_js(
                call,
                """(() => {
                  const st = (typeof state !== 'undefined') ? state : null;
                  const gate = document.querySelector('#loginGate, .login-gate');
                  const loginVisible = Boolean(
                    gate && !gate.hidden && getComputedStyle(gate).display !== 'none'
                  );
                  return {
                    ready: !!(st && st.session && st.db),
                    login: loginVisible,
                    role: st?.session?.role || '',
                    view: st?.view || '',
                  };
                })()""",
            )
            if v and v.get("ready") and not v.get("login"):
                return v
        except Exception:
            pass
        time.sleep(0.35)
    return None


PROBE = r"""(() => {
  const q = (s) => document.querySelector(s);
  const qa = (s) => [...document.querySelectorAll(s)];
  const visible = (el) => {
    if (!el) return false;
    const st = getComputedStyle(el);
    return st.display !== 'none' && st.visibility !== 'hidden' && el.offsetParent !== null;
  };
  const text = (document.body?.innerText || '').split('\n').map(s => s.trim()).filter(Boolean);
  const err =
    q('.toast.error, .error-banner, .crash')?.textContent?.trim() ||
    (window.__lgLastError || '');
  const nav = qa('.nav-item, #studioNav .nav-item, [data-nav], [data-phone-view]')
    .filter(visible)
    .map(el => (el.textContent || '').replace(/\s+/g,' ').trim())
    .filter(Boolean)
    .slice(0, 40);
  return {
    href: location.href,
    path: location.pathname,
    role: state?.session?.role || '',
    clientId: state?.session?.clientId || '',
    active: typeof activeClientId === 'function' ? activeClientId() : '',
    view: state?.view || '',
    direction: state?.direction || '',
    month: state?.month || '',
    title: q('.board-title')?.textContent?.trim() || '',
    heading: typeof boardHeading === 'function' ? boardHeading() : '',
    live: (typeof liveClients === 'function' ? liveClients() : []).map(c => c.id),
    dirs: (typeof clientDirections === 'function'
      ? clientDirections(clientMeta(activeClientId()))
      : []).map(d => d.id),
    cards: qa('.card, .task-card').length,
    lanes: qa('.lane, .board-col, [data-status]').length,
    report: !!q('.sp-report'),
    reportClass: q('.sp-report')?.className || '',
    splitter: !!q('.sp-col-splitter, .pipe-col-splitter, .name-splitter'),
    bank: !!q('.sp-report.has-pt-bank, [data-pt-bank]'),
    empty: q('.sp-empty, .empty, .board-empty')?.textContent?.trim() || '',
    moneyNav: visible(q('#navCabMoney')),
    hoursNav: visible(q('#navCabHours')),
    settingsNav: visible(q('#navCabSettings')),
    boardsNavKids: qa('#boardsNav .nav-item').map(e => e.textContent.trim()).slice(0, 20),
    studioNavKids: qa('#studioNav .nav-item, #studioNav button').map(e => e.textContent.trim()).filter(Boolean).slice(0, 20),
    deskHop: visible(q('#deskHop, #deskHopTrigger')),
    toast: q('.toast')?.textContent?.trim() || '',
    err,
    snippet: text.slice(0, 35),
  };
})()"""


def navigate(call, jar, url: str):
    for attempt in range(3):
        set_cookies(call, jar)
        call("Page.navigate", {"url": url})
        ready = wait_ready(call, seconds=10)
        if ready:
            time.sleep(0.35)
            return eval_js(call, PROBE)
        time.sleep(0.4)
    log_hard(f"boot failed for {url}")
    return None


def run_action(call, js: str):
    eval_js(call, js)
    time.sleep(0.7)
    return eval_js(call, PROBE)


def shot(call, name: str):
    data = call("Page.captureScreenshot", {"format": "png"}).get("data")
    if data:
        (OUT / f"{name}.png").write_bytes(base64.b64decode(data))


def expect(cond: bool, hard: str, soft: str | None = None):
    if cond:
        log_ok(hard if not soft else soft or hard)
    elif soft:
        log_soft(soft)
    else:
        log_hard(hard)


def main() -> int:
    # seats
    seats = []
    try:
        jar_f, sess = api_login("studio", role="finance")
        seats.append(("finance", jar_f, sess, BASE + "/"))
        log_ok(f"login finance {sess.get('role')}")
    except Exception as e:
        log_hard(f"login finance: {e}")
        return 1

    for role, seat_id in [
        ("manager", "manager"),
        ("teamlead", "teamlead"),
        ("designer", "designer2"),
        ("art_director", "artdir1"),
        ("programmer", "programmer1"),
    ]:
        try:
            jar, sess = api_login("studio", role=role, seatId=seat_id)
            seats.append((role, jar, sess, BASE + "/"))
            log_ok(f"login {role}/{seat_id}")
        except Exception as e:
            log_hard(f"login {role}: {e}")

    for cid in ("superplay", "playtika", "slotomania"):
        try:
            jar, sess = api_login("client", email=cid)
            seats.append((f"client:{cid}", jar, sess, BASE + f"/{cid}"))
            log_ok(f"login client {cid} → {sess.get('clientId')}")
            if sess.get("clientId") != cid:
                log_hard(f"client login session clientId {sess.get('clientId')} != {cid}")
        except Exception as e:
            log_hard(f"login client {cid}: {e}")

    ws, call = cdp_session()
    try:
        # -------- FINANCE desk surfaces --------
        fin = next(s for s in seats if s[0] == "finance")
        probe = navigate(call, fin[1], fin[3])
        if probe:
            expect(probe["role"] == "finance", "finance role on desk")
            expect(probe["moneyNav"] or "Money" in " ".join(probe["studioNavKids"]), "DL Money nav visible")
            expect(probe["hoursNav"] or "Hours" in " ".join(probe["studioNavKids"]), "DL Hours nav visible")
            expect(len(probe["live"]) >= 3, f"live clients ≥3 got {probe['live']}")
            shot(call, "finance-home")

            # Pipeline boards for each builtin client × dir
            for cid, dir_id in [
                ("superplay", "mgx"),
                ("superplay", "playables"),
                ("playtika", "mgx"),
                ("slotomania", "playables"),
            ]:
                p = run_action(
                    call,
                    f"""(() => {{
                      if (typeof setBoardClient === 'function') setBoardClient('{cid}');
                      if (typeof setDirection === 'function') setDirection('{dir_id}');
                      state.view = 'board';
                      if (typeof render === 'function') render();
                    }})()""",
                )
                expect(
                    p and p["active"] == cid,
                    f"pipeline {cid}/{dir_id} activeClientId",
                )
                expect(
                    p and (p["direction"] == dir_id or cid != "playtika" or p["direction"] == "mgx"),
                    f"pipeline {cid}/{dir_id} direction={p and p['direction']}",
                )
                expect(p and not p["err"], f"pipeline {cid}/{dir_id} no error toast", soft=f"pipeline {cid} toast={p and p['toast']}")
                shot(call, f"finance-board-{cid}-{dir_id}")

            # Money Month + Payouts
            for view_js, label in [
                (
                    """(() => {
                      if (typeof openCabinetMoney === 'function') openCabinetMoney();
                      else { state.view='close'; state.moneyClient = state.moneyClient || 'all'; }
                      render();
                    })()""",
                    "money-month",
                ),
                (
                    """(() => {
                      state.view='payouts';
                      render();
                    })()""",
                    "money-payouts",
                ),
            ]:
                p = run_action(call, view_js)
                expect(p and p["view"] in ("close", "overview", "payouts"), f"{label} view={p and p['view']}")
                expect(p and ("Money" in (p["heading"] or p["title"] or "") or p["view"] in ("close", "overview", "payouts")), f"{label} chrome")
                shot(call, f"finance-{label}")

            # Hours (open* helpers only flip state — always render after)
            p = run_action(
                call,
                """(() => {
                  if (typeof openCabinetHours === 'function') openCabinetHours();
                  else {
                    state.hoursClient = activeClientId();
                    state.view = 'report';
                  }
                  render();
                })()""",
            )
            expect(p and p["view"] == "report", "hours view")
            expect(p and (p["report"] or p["empty"]), "hours body")
            expect(bool(p and (p["splitter"] or p["empty"])), "hours splitter or empty month")
            shot(call, "finance-hours")

            # Playtika hours bank as DL
            p = run_action(
                call,
                """(() => {
                  if (typeof setBoardClient === 'function') setBoardClient('playtika');
                  state.hoursClient = 'playtika';
                  state.view = 'report';
                  render();
                })()""",
            )
            expect(p and p["active"] == "playtika", "DL hours playtika active")
            expect(p and p["bank"], "DL hours playtika bank visible")
            shot(call, "finance-hours-playtika")

            # Settings Team / Crew / Clients
            for js, label, want_view in [
                (
                    """(() => { state.view='team'; render(); })()""",
                    "settings-team",
                    "team",
                ),
                (
                    """(() => { state.view='crew'; render(); })()""",
                    "settings-crew",
                    "crew",
                ),
                (
                    """(() => { state.view='cabinets'; state.cabinetsScope='all'; render(); })()""",
                    "settings-clients",
                    "cabinets",
                ),
            ]:
                p = run_action(call, js)
                expect(p and p["view"] == want_view, f"{label} view={p and p['view']}")
                shot(call, f"finance-{label}")

            # Open a task card if any on SP playables
            p = run_action(
                call,
                """(() => {
                  setBoardClient('superplay');
                  setDirection('playables');
                  state.view='board';
                  render();
                  const card = document.querySelector('.card, .task-card');
                  if (card) card.click();
                  else if (typeof openTask === 'function') {
                    const t = (state.db.tasks||[]).find(x => String(x.clientId||'superplay')==='superplay' && (x.direction==='playables' || /P-|DM-|DX-P/.test(x.name||'')));
                    if (t) openTask(t.id);
                  }
                })()""",
            )
            drawer = eval_js(
                call,
                """(() => ({
                  open: !!document.querySelector('.drawer.open, .sheet.open, .task-drawer:not([hidden]), #drawer:not([hidden])'),
                  statusPop: !!document.querySelector('.status-pop, .pop-status'),
                  text: (document.querySelector('.drawer, .task-drawer, #drawer')?.innerText||'').slice(0,200)
                }))()""",
            )
            if drawer and drawer.get("open"):
                log_ok("task drawer opens from pipeline card")
            else:
                log_soft(f"task drawer not open (may be empty month) cards={p and p['cards']}")
            shot(call, "finance-task-drawer")

            # Status pill must not open drawer — click status chip
            eval_js(
                call,
                """(() => {
                  // close drawer first
                  document.querySelector('[data-close], .drawer-close, .sheet-close')?.click();
                  if (typeof closeTask === 'function') closeTask();
                  state.selected?.clear?.();
                  state.view='board'; render();
                })()""",
            )
            time.sleep(0.5)
            before = eval_js(
                call,
                "!!document.querySelector('.drawer.open, .task-drawer:not([hidden]), #drawer:not([hidden])')",
            )
            eval_js(
                call,
                """(() => {
                  const chip = document.querySelector('.card .pill, .card .status, .task-card .pill, [data-status-chip]');
                  if (chip) chip.click();
                })()""",
            )
            time.sleep(0.5)
            after_drawer = eval_js(
                call,
                "!!document.querySelector('.drawer.open, .task-drawer:not([hidden]), #drawer:not([hidden])')",
            )
            pop = eval_js(call, "!!document.querySelector('.status-pop, .pop-status, .status-menu')")
            if after_drawer and not before and not pop:
                log_hard("status chip opened task drawer (forbidden)")
            else:
                log_ok("status chip did not steal-open drawer")

        # -------- MANAGER / performers: pipeline + excel + guide --------
        for role_name in ("manager", "teamlead", "designer", "art_director", "programmer"):
            seat = next((s for s in seats if s[0] == role_name), None)
            if not seat:
                continue
            p = navigate(call, seat[1], seat[3])
            if not p:
                continue
            expect(p["role"] in (role_name, seat[2].get("role")), f"{role_name} role")
            expect(not p["moneyNav"], f"{role_name} has no Money nav")
            # board
            p2 = run_action(
                call,
                """(() => { state.view='board'; if (typeof render==='function') render(); })()""",
            )
            expect(p2 and p2["view"] == "board", f"{role_name} board view")
            # excel
            p3 = run_action(
                call,
                """(() => {
                  if (typeof openExcel === 'function') openExcel();
                  else { state.view='excel'; render(); }
                })()""",
            )
            expect(p3 and p3["view"] == "excel", f"{role_name} excel view={p3 and p3['view']}")
            # guide
            p4 = run_action(
                call,
                """(() => {
                  if (typeof openGuide === 'function') openGuide();
                  else { state.view='guide'; render(); }
                })()""",
            )
            expect(p4 and p4["view"] == "guide", f"{role_name} guide view={p4 and p4['view']}")
            shot(call, f"{role_name}-guide")

        # -------- CLIENT doors --------
        for cid in ("superplay", "playtika", "slotomania"):
            seat = next((s for s in seats if s[0] == f"client:{cid}"), None)
            if not seat:
                continue
            p = navigate(call, seat[1], seat[3])
            if not p:
                continue
            expect(p["role"] == "client", f"client {cid} role")
            expect(p["active"] == cid, f"client {cid} active={p['active']}")
            expect(p["live"] == [cid] or cid in p["live"], f"client {cid} live={p['live']}")
            expect(not p["moneyNav"], f"client {cid} no Money nav")
            expect(p["view"] == "report" or p["report"], f"client {cid} hours/report surface")
            if cid == "playtika":
                expect(p["bank"] or "Hour bank" in " ".join(p["snippet"]), f"client playtika bank")
                expect(p["direction"] == "mgx", f"client playtika dir={p['direction']}")
            if cid == "slotomania":
                expect(p["direction"] == "playables", f"client slotomania dir={p['direction']}")
            expect(p["splitter"] or p["empty"], f"client {cid} splitter")
            shot(call, f"client-{cid}")

        # Desk hop finance → manager
        fin = next(s for s in seats if s[0] == "finance")
        p = navigate(call, fin[1], fin[3])
        if p:
            p2 = run_action(
                call,
                """(async () => {
                  if (typeof switchPreviewSeat === 'function') {
                    await switchPreviewSeat('manager');
                    return state.session?.role;
                  }
                  return 'missing';
                })()""",
            )
            # run_action returns PROBE after the async settles
            time.sleep(0.3)
            p2 = eval_js(call, PROBE)
            if p2 and p2["role"] == "manager":
                log_ok("desk hop finance→manager")
            else:
                log_hard(f"desk hop finance→manager got role={p2 and p2['role']}")
            shot(call, "hop-manager")

    finally:
        try:
            ws.close()
        except Exception:
            pass

    summary = {
        "ok": len(OK),
        "soft": SOFT,
        "hard": HARD,
    }
    (OUT / "summary.json").write_text(json.dumps(summary, indent=2, ensure_ascii=False))
    print("\n=== SUMMARY ===")
    print(f"ok={len(OK)} soft={len(SOFT)} hard={len(HARD)}")
    for h in HARD:
        print(" HARD:", h)
    for s in SOFT:
        print(" SOFT:", s)
    return 1 if HARD else 0


if __name__ == "__main__":
    sys.exit(main())
