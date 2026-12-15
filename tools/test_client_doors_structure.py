#!/usr/bin/env python3
"""Client doors structure lock — same Hours contract, own clientId (cold UI)."""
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
    if "function renderClientReport" not in js:
        fail("shared Hours render missing for client doors")
    else:
        ok("static client doors share renderClientReport")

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

    def boot_client(path: str):
        attach()
        call("Network.clearBrowserCookies")
        call("Page.navigate", {"url": "about:blank"})
        try:
            ev("try { localStorage.clear(); sessionStorage.clear(); } catch (e) {}")
        except RuntimeError:
            pass
        call("Page.navigate", {"url": BASE + path})
        for _ in range(80):
            time.sleep(0.25)
            try:
                if ev("typeof submitDoorLogin") == "function":
                    break
            except RuntimeError:
                continue
        time.sleep(1.6)
        return ev(
            """(() => ({
              role: state.session?.role,
              clientId: state.session?.clientId,
              active: typeof activeClientId === 'function' ? activeClientId() : null,
              gate: loginGate?.hidden,
              moneyNav: !!(document.querySelector('#navCabMoney') && !document.querySelector('#navCabMoney').hidden),
              hoursNav: !!(document.querySelector('#navCabHours') && !document.querySelector('#navCabHours').hidden),
              settingsNav: !!(document.querySelector('#navCabSettings') && !document.querySelector('#navCabSettings').hidden),
            }))()"""
        )

    for path, cid in (("/playtika", "playtika"), ("/slotomania", "slotomania"), ("/superplay", "superplay")):
        got = boot_client(path)
        if not (
            got
            and got.get("role") == "client"
            and got.get("clientId") == cid
            and got.get("active") == cid
            and got.get("gate") is True
            and not got.get("moneyNav")
            and not got.get("settingsNav")
        ):
            fail(f"door {path} session/nav {got}")
            continue

        hours = ev(
            """(async () => {
              state.view = 'report';
              render();
              await new Promise(r => setTimeout(r, 700));
              const cid = typeof activeClientId === 'function' ? activeClientId() : null;
              const bank = !!document.querySelector('.pt-bank-block');
              const bankEdit = !!document.querySelector('.pt-bank-tile.is-edit input');
              const moneyTabs = document.querySelectorAll('[data-cab-tab="month"],[data-cab-tab="payouts"]').length;
              const canEdit = typeof canEditPlaytikaBank === 'function' ? canEditPlaytikaBank() : null;
              return {
                view: state.view,
                cid,
                bank,
                bankEdit,
                moneyTabs,
                canEdit,
                isClient: typeof isClient === 'function' ? isClient() : null,
              };
            })()""",
            True,
        )
        expect_bank = cid == "playtika"
        if (
            hours
            and hours.get("view") == "report"
            and hours.get("cid") == cid
            and hours.get("moneyTabs") == 0
            and hours.get("canEdit") is False
            and hours.get("bankEdit") is False
            and bool(hours.get("bank")) == expect_bank
        ):
            ok(f"Client {cid} Hours contract (bank={expect_bank})")
        else:
            fail(f"Client {cid} Hours {hours}")

    close_target()
    try:
        bws.close()
    except Exception:
        pass

    if fails:
        print(f"\n{len(fails)} failed")
        return 1
    print("\nCLIENT DOORS STRUCTURE PASS")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
