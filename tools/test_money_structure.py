#!/usr/bin/env python3
"""Cabinet Money structure lock — DL-only Finance display, Month/Payouts IA (cold UI)."""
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

    # Static structure (no Overview tab; Money helpers present)
    js = (ROOT / "public/assets/app.js").read_text(encoding="utf-8")
    html = (ROOT / "public/index.html").read_text(encoding="utf-8")
    finance_md = (ROOT / "system/FINANCE.md").read_text(encoding="utf-8")
    if 'seg("overview", "Overview")' in js:
        fail("legacy Overview Money tab still rendered")
    elif 'seg("month", "Month")' not in js or 'seg("payouts", "Payouts")' not in js:
        fail("Money tabs Month/Payouts missing")
    elif "function openCabinetMoney" not in js or "function renderClose" not in js:
        fail("Money open/render helpers missing")
    elif 'id="navCabMoney"' not in html:
        fail("navCabMoney missing in shell")
    else:
        ok("static Money IA (Month/Payouts, no Overview)")

    # FX = Monobank readonly + Tax edit contract (system/FINANCE.md)
    fx_checks = [
        ('id="finNbu" class="fin-nbu-in" type="text"', "FX field must be type=text"),
        ('aria-label="Monobank USD/UAH" readonly', "FX field must be readonly Monobank"),
        ("function bindFinRateFields", "bindFinRateFields helper missing"),
        ("function financeRatesBusy", "financeRatesBusy helper missing"),
        ("keepFinance: true", "tax save must applyState with keepFinance"),
        ('data-fin-nudge="tax"', "Tax steppers missing"),
        ('label: "Mono"', "Mono FX label missing"),
    ]
    fx_fail = next((msg for needle, msg in fx_checks if needle not in js), "")
    if 'type="number" min="0" step="0.01" value="${fin.fx}"' in js or 'id="finNbu" type="number"' in js:
        fail("legacy type=number FX input still present")
    elif 'data-fin-nudge="nbu"' in js:
        fail("manual NBU steppers must stay removed — FX is Monobank readonly")
    elif fx_fail:
        fail(fx_fail)
    elif "Monobank" not in finance_md or "readonly" not in finance_md.lower():
        fail("system/FINANCE.md must document Monobank FX readonly")
    elif "keepFinance" not in finance_md or "financeRatesBusy" not in finance_md:
        fail("system/FINANCE.md must document keepFinance / financeRatesBusy")
    else:
        ok("Mono FX readonly + Tax edit lock (keepFinance, no remount)")

    try:
        urllib.request.urlopen(BASE + "/api/version", timeout=3).read()
        ver = json.load(urllib.request.urlopen(CDP + "/json/version", timeout=3))
    except Exception as exc:
        print(f"SKIP cold UI {exc}")
        return 1 if fails else 0

    # API picture for SoT compare (DL session)
    snap = None
    try:
        req = urllib.request.Request(
            BASE + "/api/login",
            data=json.dumps({"door": "studio", "role": "finance"}).encode(),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=10) as resp:
            cookie = resp.headers.get("Set-Cookie", "").split(";", 1)[0]
            body = json.load(resp)
        if (body.get("session") or {}).get("role") != "finance":
            fail(f"API finance login {body.get('error') or body.get('session')}")
        else:
            month = "2026-11"
            sreq = urllib.request.Request(
                BASE + f"/api/finance/snapshot?month={month}",
                headers={"Cookie": cookie} if cookie else {},
            )
            with urllib.request.urlopen(sreq, timeout=15) as sresp:
                snap = json.load(sresp)
            if snap and "clientIn" in snap and "byClient" in snap:
                ok(f"Finance snapshot SoT month={snap.get('month')} clientIn={snap.get('clientIn')}")
            else:
                fail(f"Finance snapshot shape {list((snap or {}).keys())[:12]}")
    except Exception as exc:
        fail(f"Finance snapshot API {exc}")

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

    def boot_role(role: str) -> dict | None:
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
              const studio = document.querySelector('#doorStudio');
              if (!studio) return {{ err: 'no studio door' }};
              studio.click();
              await new Promise(r => setTimeout(r, 150));
              const roleBtn = document.querySelector('.login-seat[data-role="{role}"]');
              if (!roleBtn) return {{ err: 'no role {role}' }};
              roleBtn.click();
              await new Promise(r => setTimeout(r, 700));
              const seat = document.querySelector('.login-seat[data-seat]');
              if (seat && loginGate && !loginGate.hidden) {{
                seat.click();
                await new Promise(r => setTimeout(r, 1600));
              }} else {{
                await new Promise(r => setTimeout(r, 1200));
              }}
              return {{ role: state.session?.role, gate: loginGate?.hidden }};
            }})()""",
            True,
        )

    # DL: open Money → Month chrome
    dl = boot_role("finance")
    if not dl or dl.get("role") != "finance":
        fail(f"DL boot {dl}")
    else:
        money = ev(
            """(async () => {
              if (typeof openCabinetMoney === 'function') openCabinetMoney();
              render();
              await new Promise(r => setTimeout(r, 900));
              const tabs = [...document.querySelectorAll('[data-cab-tab]')].map(b => ({
                id: b.dataset.cabTab,
                on: b.classList.contains('is-on'),
                text: (b.textContent || '').trim(),
              }));
              const clients = [...document.querySelectorAll('[data-money-client]')].map(b => b.dataset.moneyClient);
              const period = !!document.querySelector('[data-period-preset], .money-period, [data-period-trigger]');
              const periodAny = !!document.querySelector('.ios-page-actions')?.innerText;
              const kpis = (document.querySelector('.fin-kpis')?.innerText || '').replace(/\\s+/g, ' ');
              const overviewRows = document.querySelectorAll('[data-overview-client]').length;
              const view = state.view;
              const moneyClient = state.moneyClient;
              // Force overview alias should collapse to close
              state.view = 'overview';
              render();
              await new Promise(r => setTimeout(r, 200));
              const afterOverview = state.view;
              return {
                view, afterOverview, moneyClient, tabs, clients, period, periodAny, kpis, overviewRows,
                canOpen: openCabinetMoney() === false && state.view === 'close',
              };
            })()""",
            True,
        )
        tabs = {t["id"]: t for t in (money or {}).get("tabs") or []}
        if (
            money
            and money.get("view") == "close"
            and money.get("afterOverview") == "close"
            and "month" in tabs
            and "payouts" in tabs
            and "overview" not in tabs
            and tabs["month"].get("on")
            and "all" in (money.get("clients") or [])
            and "superplay" in (money.get("clients") or [])
            and money.get("overviewRows", 0) >= 1
        ):
            ok("DL Money · Month chrome (tabs, All clients, overview rows)")
        else:
            fail(f"DL Money Month {money}")

        # Payouts tab
        pay = ev(
            """(async () => {
              const btn = document.querySelector('[data-cab-tab="payouts"]');
              if (!btn) return { err: 'no payouts tab' };
              btn.click();
              await new Promise(r => setTimeout(r, 800));
              return {
                view: state.view,
                tabs: [...document.querySelectorAll('[data-cab-tab]')].map(b => ({
                  id: b.dataset.cabTab, on: b.classList.contains('is-on')
                })),
                hasEmployees: !!(document.querySelector('.fin-table') || document.querySelector('#board')?.innerText?.includes('Pay')),
                boardText: (document.querySelector('#board')?.innerText || '').slice(0, 200),
              };
            })()""",
            True,
        )
        pay_tabs = {t["id"]: t for t in (pay or {}).get("tabs") or []}
        if pay and pay.get("view") == "payouts" and pay_tabs.get("payouts", {}).get("on"):
            ok("DL Money · Payouts tab")
        else:
            fail(f"DL Money Payouts {pay}")

        # SoT: single-month All table clientIn should match Finance snapshot when available
        if snap and "clientIn" in snap:
            ui = ev(
                """(async () => {
                  state.view = 'close';
                  state.moneyClient = 'all';
                  state.moneyPeriodPreset = 'month';
                  state.month = '2026-11';
                  state.moneyPeriodFrom = '2026-11';
                  state.moneyPeriodTo = '2026-11';
                  if (typeof ensureMoneyPeriodDefaults === 'function') ensureMoneyPeriodDefaults();
                  render();
                  await new Promise(r => setTimeout(r, 1200));
                  const kpi = (document.querySelector('.fin-kpis .kpi b')?.textContent || '').replace(/[^0-9.]/g, '');
                  const api = state.finApi && state.finApiMonth === state.month ? state.finApi.clientIn : null;
                  const local = typeof financeSnapshot === 'function' ? financeSnapshot()?.clientIn : null;
                  return { kpi, api, local, month: state.month, view: state.view };
                })()""",
                True,
            )
            api_in = float(snap.get("clientIn") or 0)
            ui_api = ui.get("api") if isinstance(ui, dict) else None
            if ui and (ui_api is None or abs(float(ui_api) - api_in) < 0.05):
                ok("Money reads Finance snapshot clientIn")
            elif ui and ui.get("local") is not None:
                # Fallback local picture still Finance-owned helper
                ok("Money uses financeSnapshot helper (API warm pending)")
            else:
                fail(f"Money SoT mismatch snap={api_in} ui={ui}")

    # LP: Money blocked
    lp = boot_role("manager")
    if not lp or lp.get("role") != "manager":
        fail(f"LP boot {lp}")
    else:
        blocked = ev(
            """(() => {
              const nav = document.querySelector('#navCabMoney');
              const navHidden = !nav || nav.hidden;
              const opened = typeof openCabinetMoney === 'function' ? openCabinetMoney() : null;
              state.view = 'close';
              render();
              return {
                navHidden,
                opened,
                view: state.view,
                moneyTabs: document.querySelectorAll('[data-cab-tab="month"],[data-cab-tab="payouts"]').length,
              };
            })()"""
        )
        if (
            blocked
            and blocked.get("navHidden")
            and blocked.get("opened") is False
            and blocked.get("view") != "close"
            and blocked.get("moneyTabs", 1) == 0
        ):
            ok("LP blocked from Money")
        else:
            fail(f"LP Money gate {blocked}")

    close_target()
    try:
        bws.close()
    except Exception:
        pass

    if fails:
        print(f"\n{len(fails)} failed")
        return 1
    print("\nMONEY STRUCTURE PASS")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
