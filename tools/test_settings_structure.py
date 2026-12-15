#!/usr/bin/env python3
"""Settings Team/Crew structure lock — Employees SoT vs board Crew (cold UI)."""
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
    server = (ROOT / "server.py").read_text(encoding="utf-8")

    if "function renderTeam" not in js or "function renderCrew" not in js:
        fail("Team/Crew render missing")
    elif 'seg("clients", "Clients")' not in js or 'seg("team", "Team")' not in js or 'seg("crew", "Crew")' not in js:
        fail("Settings tabs missing")
    elif 'id="navCabSettings"' not in html:
        fail("navCabSettings missing")
    elif "only LP or DL can edit crew" not in server:
        fail("server crew edit gate missing")
    else:
        ok("static Settings Team/Crew helpers")

    # Crew must not be the pay surface
    crew_fn = js.split("function renderCrew", 1)[1].split("function cloneCrewRows", 1)[0]
    if "stampCrewPaid" in crew_fn or "employee-paid" in crew_fn:
        fail("Crew render mixes pay stamps")
    else:
        ok("Crew render is membership, not pay")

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
                await new Promise(r => setTimeout(r, 1600));
              }} else {{
                await new Promise(r => setTimeout(r, 1200));
              }}
              return {{ role: state.session?.role }};
            }})()""",
            True,
        )

    # DL Settings: Clients + Team + Crew
    dl = boot_role("finance")
    if not dl or dl.get("role") != "finance":
        fail(f"DL boot {dl}")
    else:
        settings = ev(
            """(async () => {
              if (typeof openCabinetSettings === 'function') openCabinetSettings();
              render();
              await new Promise(r => setTimeout(r, 800));
              const tabs = [...document.querySelectorAll('[data-cab-tab]')].map(b => ({
                id: b.dataset.cabTab,
                on: b.classList.contains('is-on'),
                text: (b.textContent || '').trim(),
              }));
              // Open Team
              const teamBtn = document.querySelector('[data-cab-tab="team"]');
              if (teamBtn) teamBtn.click();
              await new Promise(r => setTimeout(r, 700));
              const teamView = state.view;
              const teamTiles = document.querySelectorAll('[data-open-person], .team-tile, .team-chip').length;
              const peopleCount = (state.db?.people || []).length;
              // Open Crew
              const crewBtn = document.querySelector('[data-cab-tab="crew"]');
              if (crewBtn) crewBtn.click();
              await new Promise(r => setTimeout(r, 700));
              const crewView = state.view;
              const crewCards = document.querySelectorAll('[data-crew-board]').length;
              const payInCrew = /Pay this pack|stampCrewPaid|To pay/i.test(document.querySelector('#board')?.innerText || '');
              return {
                firstTabs: tabs,
                teamView,
                teamTiles,
                peopleCount,
                crewView,
                crewCards,
                payInCrew,
              };
            })()""",
            True,
        )
        tab_ids = {t["id"] for t in (settings or {}).get("firstTabs") or []}
        # openCabinetSettings for DL opens Clients hub
        if (
            settings
            and {"clients", "team", "crew"} <= tab_ids
            and settings.get("teamView") == "team"
            and settings.get("peopleCount", 0) >= 1
            and settings.get("crewView") == "crew"
            and settings.get("crewCards", 0) >= 1
            and not settings.get("payInCrew")
        ):
            ok("DL Settings Clients/Team/Crew; Team=people SoT; Crew=boards")
        else:
            fail(f"DL Settings {settings}")

    # LP Settings: Crew only (no Team/Clients tabs)
    lp = boot_role("manager")
    if not lp or lp.get("role") != "manager":
        fail(f"LP boot {lp}")
    else:
        lp_set = ev(
            """(async () => {
              const nav = document.querySelector('#navCabSettings');
              const navOk = nav && !nav.hidden;
              if (typeof openCabinetSettings === 'function') openCabinetSettings();
              render();
              await new Promise(r => setTimeout(r, 700));
              const tabs = [...document.querySelectorAll('[data-cab-tab]')].map(b => b.dataset.cabTab);
              const crewView = state.view;
              const crewCards = document.querySelectorAll('[data-crew-board]').length;
              const addBtn = !!document.querySelector('[data-crew-add]');
              // Team/Clients are DL-only entry points.
              const openedTeam = typeof openStudioTeam === 'function' ? openStudioTeam() : null;
              const openedClients = typeof openStudioClientsHub === 'function' ? openStudioClientsHub() : null;
              return {
                navOk,
                tabs,
                crewView,
                crewCards,
                addBtn,
                openedTeam,
                openedClients,
              };
            })()""",
            True,
        )
        tabs = set((lp_set or {}).get("tabs") or [])
        if (
            lp_set
            and lp_set.get("navOk")
            and tabs == {"crew"}
            and lp_set.get("crewView") == "crew"
            and lp_set.get("crewCards", 0) >= 1
            and lp_set.get("addBtn")
            and lp_set.get("openedTeam") is False
            and lp_set.get("openedClients") is False
        ):
            ok("LP Settings = Crew only (editable boards)")
        else:
            fail(f"LP Settings {lp_set}")

    # MD: no Settings
    md = boot_role("designer")
    if not md or md.get("role") != "designer":
        fail(f"MD boot {md}")
    else:
        md_set = ev(
            """(() => {
              const nav = document.querySelector('#navCabSettings');
              const navHidden = !nav || nav.hidden;
              const opened = typeof openCabinetSettings === 'function' ? openCabinetSettings() : null;
              return { navHidden, opened, view: state.view, canOps: typeof canOps === 'function' ? canOps() : null };
            })()"""
        )
        if md_set and md_set.get("navHidden") and md_set.get("canOps") is False:
            ok("MD has no Settings / Crew")
        else:
            fail(f"MD Settings {md_set}")

    close_target()
    try:
        bws.close()
    except Exception:
        pass

    if fails:
        print(f"\n{len(fails)} failed")
        return 1
    print("\nSETTINGS STRUCTURE PASS")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
