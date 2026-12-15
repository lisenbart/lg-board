#!/usr/bin/env python3
"""Sidebar structure lock — Pipeline vs Cabinet by role (cold UI)."""
from __future__ import annotations

import json
import sys
import time
import urllib.request

try:
    import websocket
except ImportError:
    import subprocess

    subprocess.check_call([sys.executable, "-m", "pip", "install", "websocket-client", "-q"])
    import websocket

BASE = "http://127.0.0.1:43161"
CDP = "http://127.0.0.1:9222"


def main() -> int:
    fails: list[str] = []
    try:
        urllib.request.urlopen(BASE + "/api/version", timeout=3).read()
        ver = json.load(urllib.request.urlopen(CDP + "/json/version", timeout=3))
    except Exception as exc:
        print(f"SKIP {exc}")
        return 0

    bws = websocket.create_connection(ver["webSocketDebuggerUrl"], timeout=30)
    n = {"i": 1}
    sid = {"v": None}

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

    def attach():
        sid["v"] = None
        tid = call("Target.createTarget", {"url": "about:blank"})["targetId"]
        sid["v"] = call("Target.attachToTarget", {"targetId": tid, "flatten": True})["sessionId"]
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
        call("Page.navigate", {"url": BASE + "/"})
        for _ in range(40):
            time.sleep(0.2)
            if ev("typeof submitDoorLogin") == "function":
                break
        return ev(
            f"""(async () => {{
              document.querySelector('#doorStudio').click();
              await new Promise(r => setTimeout(r, 150));
              document.querySelector('.login-seat[data-role="{role}"]').click();
              await new Promise(r => setTimeout(r, 700));
              const seat = document.querySelector('.login-seat[data-seat]');
              if (seat && loginGate && !loginGate.hidden) {{
                seat.click();
                await new Promise(r => setTimeout(r, 1600));
              }} else {{
                await new Promise(r => setTimeout(r, 1200));
              }}
              const side = (document.querySelector('aside.sidebar')?.innerText || '')
                .split('\\n').map(s => s.trim()).filter(Boolean);
              return {{
                role: state.session?.role,
                side,
                boardNavs: [...document.querySelectorAll('#boardsNav [data-nav="board"]')].map(b => ({{
                  client: b.dataset.client, dir: b.dataset.dir
                }})),
                money: !!(document.querySelector('#navCabMoney') && !document.querySelector('#navCabMoney').hidden),
                hours: !!(document.querySelector('#navCabHours') && !document.querySelector('#navCabHours').hidden),
                settings: !!(document.querySelector('#navCabSettings') && !document.querySelector('#navCabSettings').hidden),
                studio: !!(document.querySelector('#studioNav') && !document.querySelector('#studioNav').hidden),
                legacy: document.querySelectorAll('[data-nav="cabinet"],[data-nav="finance"],[data-nav="hours"]').length,
              }};
            }})()""",
            True,
        )

    def ok(msg):
        print("ok  ", msg)

    def fail(msg):
        fails.append(msg)
        print("FAIL", msg)

    dl = boot_role("finance")
    if (
        dl
        and dl.get("role") == "finance"
        and dl.get("money")
        and dl.get("hours")
        and dl.get("settings")
        and dl.get("legacy") == 0
        and any(b.get("client") == "superplay" for b in dl.get("boardNavs") or [])
    ):
        ok("DL Pipeline + Cabinet Money/Hours/Settings")
    else:
        fail(f"DL {dl}")

    lp = boot_role("manager")
    if (
        lp
        and lp.get("role") == "manager"
        and not lp.get("money")
        and not lp.get("hours")
        and lp.get("settings")
        and lp.get("studio")
    ):
        ok("LP Pipeline + Cabinet Settings only")
    else:
        fail(f"LP {lp}")

    md = boot_role("designer")
    if md and md.get("role") == "designer" and not md.get("studio") and not md.get("money"):
        ok("MD Pipeline only (no Cabinet)")
    else:
        fail(f"MD {md}")

    # Static: no legacy nested cabinet under Pipeline
    from pathlib import Path

    js = (Path(__file__).resolve().parent.parent / "public/assets/app.js").read_text(encoding="utf-8")
    if 'nav === "cabinet"' in js or 'data-nav="cabinet"' in js:
        fail("legacy cabinet nav still in app.js")
    else:
        ok("no legacy Pipeline→Cabinet nesting")

    try:
        bws.close()
    except Exception:
        pass
    if fails:
        print(f"\n{len(fails)} failed")
        return 1
    print("\nSIDEBAR STRUCTURE PASS")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
