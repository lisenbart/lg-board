#!/usr/bin/env python3
"""Pipeline sheet + status pop structure lock — Work UI only (cold UI)."""
from __future__ import annotations

import json
import sys
import time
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
ROOT = Path(__file__).resolve().parent.parent


def main() -> int:
    fails: list[str] = []

    def ok(msg: str) -> None:
        print("ok  ", msg)

    def fail(msg: str) -> None:
        fails.append(msg)
        print("FAIL", msg)

    js = (ROOT / "public/assets/app.js").read_text(encoding="utf-8")
    html = (ROOT / "public/index.html").read_text(encoding="utf-8")
    work = (ROOT / "system" / "WORK.md").read_text(encoding="utf-8")

    if "function openStatusPop" not in js or "function bindStatusPop" not in js:
        fail("status pop helpers missing")
    elif 'data-status-pop="1"' not in js:
        fail("status chips missing data-status-pop")
    elif "status pop never opens the card" not in work.lower() and "never fall through to `openTask`" not in work:
        if "Never fall through to `openTask`" not in work:
            fail("WORK.md status chip rule missing")
        else:
            ok("static WORK.md status chip rule")
    else:
        ok("static WORK.md status chip rule")

    if "id=\"statusPopBg\"" not in html and 'id="statusPopBg"' not in html:
        fail("statusPopBg missing in shell")
    else:
        ok("static status pop shell")

    # Status click must stopPropagation before openTask row handlers
    bind = js.split("function bindStatusPop", 1)[1].split("function paintStatusButtons", 1)[0]
    if "stopPropagation" not in bind or "openStatusPop" not in bind:
        fail("bindStatusPop does not isolate status clicks")
    elif "openTask" in bind:
        fail("bindStatusPop still opens task")
    else:
        ok("bindStatusPop opens status pop only")

    try:
        urllib.request.urlopen(BASE + "/api/version", timeout=3).read()
        ver = json.load(urllib.request.urlopen(CDP + "/json/version", timeout=3))
    except Exception as exc:
        print(f"SKIP cold UI {exc}")
        return 1 if fails else 0

    bws = websocket.create_connection(ver["webSocketDebuggerUrl"], timeout=30)
    n = {"i": 1}
    sid = {"v": None}
    tid = {"v": None}

    def call(method, params=None, timeout=45):
        msg = {"id": n["i"], "method": method, "params": params or {}}
        n["i"] += 1
        if sid["v"]:
            msg["sessionId"] = sid["v"]
        bws.send(json.dumps(msg))
        want = msg["id"]
        end = time.time() + timeout
        while time.time() < end:
            data = json.loads(bws.recv())
            if data.get("id") == want:
                if "error" in data:
                    raise RuntimeError(data["error"])
                return data.get("result") or {}
        raise TimeoutError(method)

    def close_target():
        if tid["v"]:
            try:
                prev = sid["v"]
                sid["v"] = None
                call("Target.closeTarget", {"targetId": tid["v"]}, timeout=5)
                sid["v"] = prev
            except Exception:
                pass
            tid["v"] = None
            sid["v"] = None

    def attach():
        close_target()
        tid["v"] = call("Target.createTarget", {"url": "about:blank"})["targetId"]
        sid["v"] = call("Target.attachToTarget", {"targetId": tid["v"], "flatten": True})["sessionId"]
        call("Page.enable")
        call("Runtime.enable")
        call("Network.enable")

    def ev(expr, a=False):
        res = call(
            "Runtime.evaluate",
            {"expression": expr, "returnByValue": True, "awaitPromise": a},
        )
        if res.get("exceptionDetails"):
            raise RuntimeError(str(res["exceptionDetails"])[:400])
        return (res.get("result") or {}).get("value")

    def boot_role(role: str):
        attach()
        call("Network.clearBrowserCookies")
        call("Page.navigate", {"url": "about:blank"})
        try:
            ev("try { localStorage.clear(); sessionStorage.clear(); } catch (e) {}")
        except RuntimeError:
            pass
        call("Page.navigate", {"url": BASE + "/"})
        for _ in range(80):
            time.sleep(0.25)
            try:
                if (
                    ev(
                        "typeof submitDoorLogin === 'function' && !!document.querySelector('#doorStudio')"
                    )
                    is True
                ):
                    time.sleep(0.15)
                    break
            except RuntimeError:
                continue
        return ev(
            f"""(async () => {{
              document.querySelector('#doorStudio').click();
              await new Promise(r => setTimeout(r, 150));
              const roleBtn = document.querySelector('.login-seat[data-role="{role}"]');
              if (!roleBtn) return {{ err: 'no role' }};
              roleBtn.click();
              await new Promise(r => setTimeout(r, 700));
              const seat = document.querySelector('.login-seat[data-seat]');
              if (seat && loginGate && !loginGate.hidden) {{
                seat.click();
                await new Promise(r => setTimeout(r, 1800));
              }} else {{
                await new Promise(r => setTimeout(r, 1400));
              }}
              return {{ role: state.session?.role }};
            }})()""",
            True,
        )

    # LP on Pipeline board: status chip → pop, not card
    lp = boot_role("manager")
    if not lp or lp.get("role") != "manager":
        fail(f"LP boot {lp}")
    else:
        pipe = ev(
            """(async () => {
              state.view = 'board';
              const tasks = state.db?.tasks || [];
              // Anchor on a real Work row so client×dir×month are coherent.
              const sample = tasks.find(t => t && t.id && (t.studioStatus || t.status)) || tasks[0];
              if (sample) {
                const cid = String(sample.clientId || sample.client || 'superplay').toLowerCase();
                let dir = String(sample.directionId || sample.direction || '').toLowerCase();
                if (/playable/.test(dir) || sample.department === 'Playables') dir = 'playables';
                else if (/mgx/.test(dir)) dir = 'mgx';
                const ym = String(sample.month || sample.ym || '').slice(0, 7);
                const nav = document.querySelector(`#boardsNav [data-nav="board"][data-client="${cid}"][data-dir="${dir}"]`)
                  || document.querySelector(`#boardsNav [data-nav="board"][data-client="${cid}"]`)
                  || document.querySelector('#boardsNav [data-nav="board"]');
                if (nav) { nav.click(); await new Promise(r => setTimeout(r, 350)); }
                if (ym) state.month = ym;
                if (typeof setBoardClient === 'function') setBoardClient(cid);
                if (dir && state.direction !== undefined) state.direction = dir;
              }
              render();
              await new Promise(r => setTimeout(r, 800));
              let pills = [...document.querySelectorAll('#board [data-status-pop]')];
              // Fallback: walk board navs × recent months until a pill exists.
              if (!pills.length) {
                const navs = [...document.querySelectorAll('#boardsNav [data-nav="board"]')];
                const months = [...new Set(tasks.map(t => String(t.month || '').slice(0, 7)).filter(Boolean))].sort().reverse();
                outer: for (const nav of navs) {
                  nav.click();
                  await new Promise(r => setTimeout(r, 200));
                  for (const ym of months.slice(0, 6)) {
                    state.month = ym;
                    state.view = 'board';
                    render();
                    await new Promise(r => setTimeout(r, 350));
                    pills = [...document.querySelectorAll('#board [data-status-pop]')];
                    if (pills.length) break outer;
                  }
                }
              }
              const deadSpans = [...document.querySelectorAll('#board .cell-status span.pill:not(button), #board .status-pop-btn:not(button)')].length;
              if (!pills.length) {
                return {
                  err: 'no status pills',
                  month: state.month,
                  sample: sample ? { id: sample.id, clientId: sample.clientId, month: sample.month, dir: sample.directionId || sample.department } : null,
                  taskCount: tasks.length,
                  rows: document.querySelectorAll('#board [data-id]').length,
                  view: state.view,
                  boardText: (document.querySelector('#board')?.innerText || '').slice(0, 120),
                };
              }
              const beforeOpen = state.openId;
              pills[0].click();
              await new Promise(r => setTimeout(r, 400));
              const pop = document.querySelector('#statusPopBg');
              const popShown = pop && (pop.classList.contains('show') || getComputedStyle(pop).display !== 'none');
              const afterOpen = state.openId;
              if (pop) pop.click();
              return {
                view: state.view,
                month: state.month,
                pills: pills.length,
                deadSpans,
                beforeOpen,
                afterOpen,
                popShown,
                openedCard: Boolean(afterOpen) && afterOpen !== beforeOpen,
              };
            })()""",
            True,
        )
        if (
            pipe
            and pipe.get("pills", 0) >= 1
            and pipe.get("deadSpans", 1) == 0
            and pipe.get("popShown")
            and not pipe.get("openedCard")
        ):
            ok("LP Pipeline status pill → status pop only")
        else:
            fail(f"LP Pipeline status {pipe}")

        # Sheet open is separate control (row click), board is Work view
        sheet = ev(
            """(() => ({
              view: state.view,
              moneyOnBoard: !!document.querySelector('#board .fin-kpis, #board .money-page'),
              hoursOnBoard: !!document.querySelector('#board .hours-page, #board .pt-bank-block'),
              hasRows: document.querySelectorAll('#board .row[data-id], #board [data-id].row, #board .task-row, #board .cols').length > 0
                || document.querySelectorAll('#board [data-id]').length > 0,
            }))()"""
        )
        if sheet and sheet.get("view") == "board" and not sheet.get("moneyOnBoard") and not sheet.get("hoursOnBoard"):
            ok("Pipeline board is Work sheet (not Money/Hours)")
        else:
            fail(f"Pipeline sheet {sheet}")

    close_target()
    try:
        bws.close()
    except Exception:
        pass

    if fails:
        print(f"\n{len(fails)} failed")
        return 1
    print("\nPIPELINE STRUCTURE PASS")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
