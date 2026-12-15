#!/usr/bin/env python3
"""Hours structure lock — reconciliation list + Playtika bank (cold UI)."""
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

    if "function renderClientReport" not in js or "function hoursPageChrome" not in js:
        fail("Hours render helpers missing")
    elif "Not a second Money calculator" not in js and "не другий" not in js:
        # Comment may be English only
        if "Hours = projects + hours" not in js and "reconciliation" not in js.lower():
            if "Hour bank (Playtika prepaid)" not in js:
                fail("Hours contract comments/helpers weak")
            else:
                ok("static Hours helpers + Playtika bank")
        else:
            ok("static Hours reconciliation helpers")
    else:
        ok("static Hours reconciliation helpers")

    if 'id="navCabHours"' not in html:
        fail("navCabHours missing")
    elif "function canEditPlaytikaBank" not in js or "return isFinance()" not in js.split("function canEditPlaytikaBank", 1)[1][:120]:
        fail("Playtika bank edit not DL-only")
    else:
        ok("static Hours nav + DL-only bank edit")

    # Hours must not reuse Money Month/Payouts tabs
    chrome = js.split("function hoursPageChrome", 1)[1].split("function cabinetFieldRow", 1)[0]
    if "cabinetSectionTabsHtml" in chrome or "data-cab-tab" in chrome:
        fail("Hours chrome still embeds Money tabs")
    else:
        ok("Hours chrome has no Money tabs")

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

    def cold_home():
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
                    return True
            except RuntimeError:
                continue
        return False

    def boot_role(role: str):
        if not cold_home():
            return {"err": "boot home"}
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
                await new Promise(r => setTimeout(r, 1600));
              }} else {{
                await new Promise(r => setTimeout(r, 1200));
              }}
              return {{ role: state.session?.role }};
            }})()""",
            True,
        )

    # DL Hours: client switch + list, no Money tabs; Playtika bank editable
    dl = boot_role("finance")
    if not dl or dl.get("role") != "finance":
        fail(f"DL boot {dl}")
    else:
        hours = ev(
            """(async () => {
              if (typeof openCabinetHours === 'function') openCabinetHours();
              state.hoursClient = 'playtika';
              if (typeof setBoardClient === 'function') setBoardClient('playtika');
              render();
              await new Promise(r => setTimeout(r, 1000));
              const title = (document.querySelector('.ios-page-title')?.textContent || '').trim();
              const moneyTabs = document.querySelectorAll('[data-cab-tab="month"],[data-cab-tab="payouts"]').length;
              const clients = [...document.querySelectorAll('[data-money-client]')].map(b => b.dataset.moneyClient);
              const bank = !!document.querySelector('.pt-bank-block');
              const bankEdit = !!document.querySelector('.pt-bank-block.is-edit, .pt-bank-tile.is-edit input');
              const finKpis = !!document.querySelector('.fin-kpis, .money-overview');
              return {
                view: state.view,
                title,
                moneyTabs,
                clients,
                bank,
                bankEdit,
                finKpis,
                canEdit: typeof canEditPlaytikaBank === 'function' ? canEditPlaytikaBank() : null,
              };
            })()""",
            True,
        )
        if (
            hours
            and hours.get("view") == "report"
            and hours.get("moneyTabs") == 0
            and not hours.get("finKpis")
            and "playtika" in (hours.get("clients") or [])
            and hours.get("bank")
            and hours.get("bankEdit")
            and hours.get("canEdit") is True
        ):
            ok("DL Hours · Playtika list + editable bank, no Money chrome")
        else:
            fail(f"DL Hours {hours}")

        # SuperPlay Hours: list without bank (month_end client)
        sp = ev(
            """(async () => {
              state.hoursClient = 'superplay';
              if (typeof setBoardClient === 'function') setBoardClient('superplay');
              state.view = 'report';
              render();
              await new Promise(r => setTimeout(r, 700));
              return {
                view: state.view,
                bank: !!document.querySelector('.pt-bank-block'),
                moneyTabs: document.querySelectorAll('[data-cab-tab]').length,
                hasList: !!(document.querySelector('#board table, #board .sp-empty, #board .report, #board .hours-page')),
                boardHasHoursWord: /h\\b|hours|Projects/i.test(document.querySelector('#board')?.innerText || ''),
              };
            })()""",
            True,
        )
        if sp and sp.get("view") == "report" and not sp.get("bank") and sp.get("moneyTabs") == 0:
            ok("DL Hours · SuperPlay list without Playtika bank")
        else:
            fail(f"DL Hours SuperPlay {sp}")

    # LP: no Hours nav / openCabinetHours false
    lp = boot_role("manager")
    if not lp or lp.get("role") != "manager":
        fail(f"LP boot {lp}")
    else:
        blocked = ev(
            """(() => {
              const nav = document.querySelector('#navCabHours');
              const navHidden = !nav || nav.hidden;
              const opened = typeof openCabinetHours === 'function' ? openCabinetHours() : null;
              return { navHidden, opened, view: state.view };
            })()"""
        )
        if blocked and blocked.get("navHidden") and blocked.get("opened") is False:
            ok("LP blocked from Cabinet Hours")
        else:
            fail(f"LP Hours gate {blocked}")

    # Client Playtika: hours + bank read-only; Client SuperPlay: names only
    def boot_client(path: str, cid: str):
        attach()
        call("Network.clearBrowserCookies")
        call("Page.navigate", {"url": "about:blank"})
        try:
            ev("try { localStorage.clear(); sessionStorage.clear(); } catch (e) {}")
        except RuntimeError:
            pass
        call("Page.navigate", {"url": BASE + path})
        for _ in range(60):
            time.sleep(0.2)
            try:
                if ev("typeof submitDoorLogin") == "function":
                    break
            except RuntimeError:
                continue
        time.sleep(1.5)
        return ev(
            f"""(async () => {{
              // Prefer Hours surface if client has report view entry
              if (typeof openStudioHours === 'function') {{ /* DL only */ }}
              state.view = 'report';
              render();
              await new Promise(r => setTimeout(r, 800));
              const bank = document.querySelector('.pt-bank-block');
              const bankEdit = !!document.querySelector('.pt-bank-tile.is-edit input');
              const hideHours = typeof isClient === 'function' && isClient() && activeClientId() !== 'playtika';
              // Heuristic: hours cells present
              const text = document.querySelector('#board')?.innerText || '';
              return {{
                role: state.session?.role,
                clientId: state.session?.clientId,
                active: typeof activeClientId === 'function' ? activeClientId() : null,
                view: state.view,
                bank: !!bank,
                bankEdit,
                canEdit: typeof canEditPlaytikaBank === 'function' ? canEditPlaytikaBank() : null,
                textSample: text.slice(0, 160),
              }};
            }})()""",
            True,
        )

    pt = boot_client("/playtika", "playtika")
    if (
        pt
        and pt.get("role") == "client"
        and pt.get("clientId") == "playtika"
        and pt.get("bank")
        and pt.get("bankEdit") is False
        and pt.get("canEdit") is False
    ):
        ok("Client Playtika Hours: bank visible, not editable")
    else:
        fail(f"Client Playtika Hours {pt}")

    spc = boot_client("/superplay", "superplay")
    if (
        spc
        and spc.get("role") == "client"
        and spc.get("clientId") == "superplay"
        and not spc.get("bank")
        and spc.get("canEdit") is False
    ):
        ok("Client SuperPlay Hours: no bank / no $ edits")
    else:
        fail(f"Client SuperPlay Hours {spc}")

    close_target()
    try:
        bws.close()
    except Exception:
        pass

    if fails:
        print(f"\n{len(fails)} failed")
        return 1
    print("\nHOURS STRUCTURE PASS")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
