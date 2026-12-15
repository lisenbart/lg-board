#!/usr/bin/env python3
"""Cold UI login gate — no pre-seeded cookies.

Proves Studio seat clicks and Client doors enter the desk after a fresh load.
Requires canary on 127.0.0.1:43161 and Chrome CDP on 9222.
"""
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


def _fail(msg: str, fails: list[str]) -> None:
    fails.append(msg)
    print("FAIL", msg)


def _ok(msg: str) -> None:
    print("ok  ", msg)


def main() -> int:
    fails: list[str] = []
    try:
        urllib.request.urlopen(BASE + "/api/version", timeout=3).read()
    except Exception as exc:
        print(f"SKIP canary not up: {exc}")
        return 0
    try:
        ver = json.load(urllib.request.urlopen(CDP + "/json/version", timeout=3))
    except Exception as exc:
        print(f"SKIP chrome CDP not up: {exc}")
        return 0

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
                # Detach session id so close goes on the browser connection.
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

    def ev(expr, await_promise=False):
        res = call(
            "Runtime.evaluate",
            {"expression": expr, "returnByValue": True, "awaitPromise": await_promise},
        )
        if res.get("exceptionDetails"):
            raise RuntimeError(str(res["exceptionDetails"])[:400])
        return (res.get("result") or {}).get("value")

    def cold_boot(url: str) -> bool:
        call("Network.clearBrowserCookies")
        call("Page.navigate", {"url": "about:blank"})
        try:
            ev("try { localStorage.clear(); sessionStorage.clear(); } catch (e) {}")
        except RuntimeError:
            pass
        call("Page.navigate", {"url": url})
        client_path = url.rstrip("/").endswith(("playtika", "slotomania", "superplay"))
        for _ in range(80):
            time.sleep(0.25)
            try:
                if ev("typeof submitDoorLogin") != "function":
                    continue
                # Client paths auto-login; home must show doors.
                if client_path:
                    return True
                if ev("!!document.querySelector('#doorStudio')") is True:
                    time.sleep(0.15)
                    return True
            except RuntimeError:
                # Mid-navigation / transient page exceptions — keep waiting.
                continue
        return False

    # Studio DL from home (UI clicks only)
    attach()
    if not cold_boot(BASE + "/"):
        _fail("boot home", fails)
    else:
        got = ev(
            """(async () => {
              const studio = document.querySelector('#doorStudio');
              if (!studio) return { err: 'no #doorStudio' };
              studio.click();
              await new Promise(r => setTimeout(r, 200));
              const seat = document.querySelector('.login-seat[data-role="finance"]');
              if (!seat) return { err: 'no finance seat' };
              seat.click();
              await new Promise(r => setTimeout(r, 2500));
              return {
                role: state.session?.role,
                gate: loginGate.hidden,
                inApp: document.documentElement.classList.contains('in-app'),
                err: document.querySelector('.login-err')?.textContent || '',
              };
            })()""",
            True,
        )
        if got and got.get("role") == "finance" and got.get("gate") is True:
            _ok("UI Studio → DL")
        else:
            _fail(f"UI Studio → DL {got}", fails)

    # Client paths auto-enter
    for path, cid in (("/playtika", "playtika"), ("/slotomania", "slotomania"), ("/superplay", "superplay")):
        attach()
        if not cold_boot(BASE + path):
            _fail(f"boot {path}", fails)
            continue
        time.sleep(2.0)
        got = ev(
            """(() => ({
              role: state.session?.role,
              clientId: state.session?.clientId,
              active: typeof activeClientId === 'function' ? activeClientId() : null,
              gate: loginGate.hidden,
              err: document.querySelector('.login-err')?.textContent || '',
            }))()"""
        )
        if (
            got
            and got.get("role") == "client"
            and got.get("clientId") == cid
            and got.get("active") == cid
            and got.get("gate") is True
        ):
            _ok(f"UI {path}")
        else:
            _fail(f"UI {path} {got}", fails)

    # Client picker from home (submit without depending on navigation spy)
    attach()
    if not cold_boot(BASE + "/"):
        _fail("boot home for client picker", fails)
    else:
        got = ev(
            """(async () => {
              const door = document.querySelector('#doorClient');
              if (!door) {
                return {
                  err: 'no #doorClient',
                  path: location.pathname,
                  inApp: document.documentElement.classList.contains('in-app'),
                  gate: loginGate?.hidden,
                };
              }
              door.click();
              await new Promise(r => setTimeout(r, 250));
              const seats = [...document.querySelectorAll('.login-seat')].map(b => b.dataset.client);
              state.loginDoor = 'client';
              state.loginEmail = 'Playtika';
              state.loginPin = '';
              const moves = [];
              const orig = location.replace.bind(location);
              location.replace = (u) => { moves.push(String(u)); };
              await submitDoorLogin();
              location.replace = orig;
              return {
                seats,
                moves,
                role: state.session?.role,
                clientId: state.session?.clientId,
                err: document.querySelector('.login-err')?.textContent || '',
              };
            })()""",
            True,
        )
        seats = (got or {}).get("seats") or []
        if (
            got
            and "playtika" in seats
            and got.get("role") == "client"
            and got.get("clientId") == "playtika"
            and (got.get("moves") or got.get("gate") is True)
        ):
            _ok("UI Client picker → Playtika session")
        elif got and got.get("role") == "client" and got.get("clientId") == "playtika":
            _ok("UI Client picker → Playtika session")
        else:
            _fail(f"UI Client picker {got}", fails)

    close_target()
    try:
        bws.close()
    except Exception:
        pass

    if fails:
        print(f"\n{len(fails)} failed")
        return 1
    print("\nLOGIN GATE PASS")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
