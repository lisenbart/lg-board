"""Monobank personal API — read-only client for owner Finance.

Token: MONOBANK_TOKEN in process env only (never front / never git).
Public FX: GET /bank/currency (no token). Personal calls need X-Token.

Rate limit: ≤1 personal request / 60s. Statement window ≤31 days.
"""

from __future__ import annotations

import json
import os
import threading
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone
from typing import Any

API = "https://api.monobank.ua"
UAH = 980
USD = 840
PERSONAL_COOLDOWN_SEC = 60
STATEMENT_MAX_SEC = 31 * 24 * 3600  # 31 days

_lock = threading.Lock()
_last_personal_at = 0.0
_fx_cache: dict[str, Any] = {"at": 0.0, "usdUah": None, "raw": None}
_FX_TTL_SEC = 30 * 60


def token() -> str:
    return str(os.environ.get("MONOBANK_TOKEN") or "").strip()


def configured() -> bool:
    return bool(token())


def _wait_personal_slot() -> None:
    global _last_personal_at
    with _lock:
        now = time.time()
        wait = PERSONAL_COOLDOWN_SEC - (now - _last_personal_at)
        if wait > 0:
            time.sleep(wait)
        _last_personal_at = time.time()


def _request(
    method: str,
    path: str,
    *,
    body: dict | None = None,
    personal: bool = False,
    timeout: float = 30.0,
) -> Any:
    headers = {"Accept": "application/json", "User-Agent": "lisenbart-board/owner-finance"}
    data = None
    if personal:
        tok = token()
        if not tok:
            raise RuntimeError("MONOBANK_TOKEN is not set")
        headers["X-Token"] = tok
        _wait_personal_slot()
    if body is not None:
        data = json.dumps(body).encode("utf-8")
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(f"{API}{path}", data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            raw = resp.read()
            if not raw:
                return {}
            return json.loads(raw.decode("utf-8"))
    except urllib.error.HTTPError as e:
        detail = e.read().decode("utf-8", errors="replace")[:400]
        raise RuntimeError(f"monobank {e.code}: {detail or e.reason}") from e
    except urllib.error.URLError as e:
        raise RuntimeError(f"monobank unreachable: {e.reason}") from e


def fetch_usd_uah(*, force: bool = False) -> dict:
    """Public USD→UAH from /bank/currency.

    Studio converts USD pay → UAH by **selling** dollars: use ``rateBuy``
    (Monobank buys USD from you). ``rateSell`` is when you buy USD — higher,
    wrong for payroll. Fallback: ``rateCross``, then ``rateSell``.
    """
    now = time.time()
    if not force and _fx_cache.get("usdUah") and (now - float(_fx_cache.get("at") or 0)) < _FX_TTL_SEC:
        return {
            "ok": True,
            "usdUah": float(_fx_cache["usdUah"]),
            "source": "monobank",
            "side": str(_fx_cache.get("side") or "rateBuy"),
            "cached": True,
            "at": datetime.fromtimestamp(float(_fx_cache["at"]), tz=timezone.utc).isoformat(),
        }
    rows = _request("GET", "/bank/currency", personal=False)
    rate = None
    side = ""
    if isinstance(rows, list):
        for row in rows:
            if not isinstance(row, dict):
                continue
            if int(row.get("currencyCodeA") or 0) == USD and int(row.get("currencyCodeB") or 0) == UAH:
                # Client sells USD → UAH: bank's buy rate first.
                for key in ("rateBuy", "rateCross", "rateSell"):
                    try:
                        val = float(row.get(key) or 0)
                    except (TypeError, ValueError):
                        val = 0.0
                    if val > 0:
                        rate = val
                        side = key
                        break
                break
    if not rate:
        raise RuntimeError("monobank currency: USD/UAH missing")
    _fx_cache["at"] = now
    _fx_cache["usdUah"] = rate
    _fx_cache["side"] = side
    _fx_cache["raw"] = rows
    return {
        "ok": True,
        "usdUah": rate,
        "source": "monobank",
        "side": side,
        "cached": False,
        "at": datetime.fromtimestamp(now, tz=timezone.utc).isoformat(),
    }


def client_info() -> dict:
    return _request("GET", "/personal/client-info", personal=True)


def statement(account_id: str, ts_from: int, ts_to: int | None = None) -> list:
    acc = str(account_id or "").strip()
    if not acc:
        raise ValueError("account id required")
    ts_from = int(ts_from)
    ts_to = int(ts_to or time.time())
    if ts_to < ts_from:
        ts_from, ts_to = ts_to, ts_from
    if (ts_to - ts_from) > STATEMENT_MAX_SEC:
        raise ValueError("statement window must be ≤ 31 days")
    path = f"/personal/statement/{acc}/{ts_from}/{ts_to}"
    rows = _request("GET", path, personal=True)
    return rows if isinstance(rows, list) else []


def set_webhook(url: str) -> dict:
    target = str(url or "").strip()
    if not target.startswith("https://"):
        raise ValueError("webhook must be https://")
    return _request("POST", "/personal/webhook", body={"webHookUrl": target}, personal=True)


def is_fop_account(acc: dict | None) -> bool:
    if not isinstance(acc, dict):
        return False
    kind = str(acc.get("type") or "").strip().lower()
    if kind == "fop":
        return True
    # Some cards expose IBAN only; keep type==fop as primary filter.
    return False


def money_from_cents(cents: int | float | None) -> float:
    try:
        return round(float(cents or 0) / 100.0, 2)
    except (TypeError, ValueError):
        return 0.0


def currency_code(code: int | None) -> str:
    n = int(code or 0)
    if n == UAH:
        return "UAH"
    if n == USD:
        return "USD"
    return str(n or "")
