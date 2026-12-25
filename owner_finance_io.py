"""Owner-only Finance cabinet — FOP balances, client inflows, team debt, tax reserve.

Access: DL owner session only (see ``session_is_owner``). Never expose via normal
finance snapshot. Monobank token stays in env; statements live under
``data/owner_finance/`` (gitignored).
"""

from __future__ import annotations

import json
import os
import re
import threading
import time
from datetime import date, datetime, timezone
from pathlib import Path
from typing import Any

import monobank_io

ROOT = Path(__file__).resolve().parent
DATA_DIR = ROOT / "data" / "owner_finance"
STORE_PATH = DATA_DIR / "store.json"
_lock = threading.Lock()

DEFAULT_TAX_RESERVE_PCT = 0.06
MATCH_DATE_SLACK_DAYS = 7

# Counterparty → client / payer bucket (Playtika payer covers Playtika + Slotomania).
COUNTERPARTY_RULES: list[tuple[str, re.Pattern[str]]] = [
    ("superplay", re.compile(r"super\s*play|суперплей|superplay", re.I)),
    ("playtika_payer", re.compile(r"playtika|плейтіка|плейтика|slotomania|слотоманія|слотомания", re.I)),
]

OWNER_EMAILS = {
    "dmytro@lisenbart.games",
    "lisenbart.games@gmail.com",
    "lisenbart@gmail.com",
}


def session_is_owner(sess: dict | None) -> bool:
    """Server gate: DL owner desk only — never manager/crew home seats."""
    if not isinstance(sess, dict):
        return False
    email = str(sess.get("email") or "").strip().lower()
    if email and email in OWNER_EMAILS:
        return True
    home_role = str(sess.get("homeRole") or "").strip()
    home_seat = str(sess.get("homeSeatId") or "").strip()
    role = str(sess.get("role") or "").strip()
    seat = str(sess.get("seatId") or sess.get("personId") or "").strip()
    if sess.get("ownerAuth") and (home_role == "finance" or role == "finance"):
        return True
    # Classic DL PIN login: finance is the owner seat (email may be blank on old cookies).
    if home_role == "finance" and home_seat in {"finance", "dl", "owner"}:
        return True
    if home_role == "finance" and seat == "finance" and role == "finance":
        return True
    return False


def _utc_now() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def _empty_store() -> dict:
    return {
        "settings": {"taxReservePct": DEFAULT_TAX_RESERVE_PCT},
        "accounts": [],
        "balancesAt": "",
        "statements": {},  # accountId -> [txn,...]
        "matches": {},  # txnId -> {invoiceId, at, manual}
        "invoices": [],
        "lastSyncAt": "",
        "webhookUrl": "",
        "syncCursor": {},  # accountId -> last txn unix time pulled
        "sample": False,
    }


def ensure_store() -> dict:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    if not STORE_PATH.exists():
        store = _empty_store()
        _write_store(store)
        return store
    try:
        raw = json.loads(STORE_PATH.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        store = _empty_store()
        _write_store(store)
        return store
    if not isinstance(raw, dict):
        store = _empty_store()
        _write_store(store)
        return store
    base = _empty_store()
    base.update({k: raw.get(k, base[k]) for k in base})
    if not isinstance(base.get("settings"), dict):
        base["settings"] = {"taxReservePct": DEFAULT_TAX_RESERVE_PCT}
    if "taxReservePct" not in base["settings"]:
        base["settings"]["taxReservePct"] = DEFAULT_TAX_RESERVE_PCT
    return base


def _write_store(store: dict) -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    tmp = STORE_PATH.with_suffix(".tmp")
    tmp.write_text(json.dumps(store, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    tmp.replace(STORE_PATH)


def tax_reserve_pct(store: dict | None = None) -> float:
    store = store or ensure_store()
    try:
        n = float((store.get("settings") or {}).get("taxReservePct") or DEFAULT_TAX_RESERVE_PCT)
    except (TypeError, ValueError):
        n = DEFAULT_TAX_RESERVE_PCT
    if n > 1:
        n = n / 100.0
    return max(0.0, min(n, 1.0))


def set_tax_reserve_pct(pct: float) -> dict:
    with _lock:
        store = ensure_store()
        n = float(pct)
        if n > 1:
            n = n / 100.0
        n = max(0.0, min(n, 1.0))
        store.setdefault("settings", {})["taxReservePct"] = n
        _write_store(store)
        return {"ok": True, "taxReservePct": n}


def _fx_uah(fallback: float | None = None) -> dict:
    try:
        pack = monobank_io.fetch_usd_uah()
        return pack
    except Exception as e:
        rate = float(fallback or 0) or 41.2
        return {
            "ok": True,
            "usdUah": rate,
            "source": "fallback",
            "cached": False,
            "error": str(e)[:200],
            "at": _utc_now(),
        }


def _sample_accounts() -> list[dict]:
    return [
        {
            "id": "sample-uah",
            "currencyCode": monobank_io.UAH,
            "currency": "UAH",
            "balance": 185_000_00,
            "balanceMoney": 185000.0,
            "type": "fop",
            "iban": "UA000000000000000000000000001",
            "maskedPan": [],
            "label": "ФОП · UAH (sample)",
        },
        {
            "id": "sample-usd",
            "currencyCode": monobank_io.USD,
            "currency": "USD",
            "balance": 4_200_00,
            "balanceMoney": 4200.0,
            "type": "fop",
            "iban": "UA000000000000000000000000002",
            "maskedPan": [],
            "label": "ФОП · USD (sample)",
        },
    ]


def _sample_txns() -> list[dict]:
    now = int(time.time())
    return [
        {
            "id": "sample-txn-sp",
            "time": now - 3 * 86400,
            "description": "SuperPlay LLC",
            "amount": 1_100_00,
            "operationAmount": 1_100_00,
            "currencyCode": monobank_io.USD,
            "comment": "Invoice playables",
            "accountId": "sample-usd",
            "counterEdrpou": "",
            "counterIban": "",
        },
        {
            "id": "sample-txn-pt",
            "time": now - 10 * 86400,
            "description": "Playtika UK",
            "amount": 7_000_00,
            "operationAmount": 7_000_00,
            "currencyCode": monobank_io.USD,
            "comment": "PO hours",
            "accountId": "sample-usd",
            "counterEdrpou": "",
            "counterIban": "",
        },
    ]


def refresh_accounts(*, use_sample_if_missing: bool = True) -> dict:
    with _lock:
        store = ensure_store()
        if not monobank_io.configured():
            if use_sample_if_missing:
                store["accounts"] = _sample_accounts()
                store["sample"] = True
                store["balancesAt"] = _utc_now()
                if not store.get("statements"):
                    for txn in _sample_txns():
                        aid = txn["accountId"]
                        store.setdefault("statements", {}).setdefault(aid, [])
                        if not any(t.get("id") == txn["id"] for t in store["statements"][aid]):
                            store["statements"][aid].append(txn)
                _write_store(store)
                return {"ok": True, "sample": True, "accounts": store["accounts"], "at": store["balancesAt"]}
            raise RuntimeError("MONOBANK_TOKEN is not set")
        info = monobank_io.client_info()
        accounts = []
        for acc in info.get("accounts") or []:
            if not monobank_io.is_fop_account(acc):
                continue
            code = int(acc.get("currencyCode") or 0)
            accounts.append(
                {
                    "id": str(acc.get("id") or ""),
                    "currencyCode": code,
                    "currency": monobank_io.currency_code(code),
                    "balance": int(acc.get("balance") or 0),
                    "balanceMoney": monobank_io.money_from_cents(acc.get("balance")),
                    "creditLimit": int(acc.get("creditLimit") or 0),
                    "type": str(acc.get("type") or ""),
                    "iban": str(acc.get("iban") or ""),
                    "maskedPan": list(acc.get("maskedPan") or []),
                    "label": f"ФОП · {monobank_io.currency_code(code)}",
                }
            )
        store["accounts"] = accounts
        store["sample"] = False
        store["balancesAt"] = _utc_now()
        store["clientName"] = str(info.get("name") or "")
        store["webhookUrl"] = str(info.get("webHookUrl") or store.get("webhookUrl") or "")
        _write_store(store)
        return {"ok": True, "sample": False, "accounts": accounts, "at": store["balancesAt"]}


def _upsert_txns(store: dict, account_id: str, rows: list[dict]) -> int:
    bucket = store.setdefault("statements", {}).setdefault(account_id, [])
    by_id = {str(t.get("id") or ""): t for t in bucket if t.get("id")}
    added = 0
    for raw in rows:
        if not isinstance(raw, dict):
            continue
        tid = str(raw.get("id") or "").strip()
        if not tid:
            continue
        row = {
            "id": tid,
            "time": int(raw.get("time") or 0),
            "description": str(raw.get("description") or ""),
            "mcc": int(raw.get("mcc") or 0),
            "hold": bool(raw.get("hold")),
            "amount": int(raw.get("amount") or 0),
            "operationAmount": int(raw.get("operationAmount") or 0),
            "currencyCode": int(raw.get("currencyCode") or 0),
            "commissionRate": int(raw.get("commissionRate") or 0),
            "cashbackAmount": int(raw.get("cashbackAmount") or 0),
            "balance": int(raw.get("balance") or 0),
            "comment": str(raw.get("comment") or ""),
            "counterEdrpou": str(raw.get("counterEdrpou") or ""),
            "counterIban": str(raw.get("counterIban") or ""),
            "invoiceIdMono": str(raw.get("invoiceId") or ""),
            "accountId": account_id,
        }
        if tid in by_id:
            by_id[tid].update(row)
        else:
            bucket.append(row)
            by_id[tid] = row
            added += 1
    bucket.sort(key=lambda t: int(t.get("time") or 0), reverse=True)
    # Cap memory: keep ~24 months of activity per account.
    if len(bucket) > 8000:
        del bucket[8000:]
    return added


def ingest_webhook(payload: dict) -> dict:
    """Monobank StatementItem webhook — no session (URL secrecy)."""
    if not isinstance(payload, dict):
        return {"ok": False, "error": "bad payload"}
    data = payload.get("data") if payload.get("type") == "StatementItem" else payload.get("data") or payload
    if not isinstance(data, dict):
        return {"ok": False, "error": "no data"}
    account_id = str(data.get("account") or "").strip()
    item = data.get("statementItem") or data.get("statement") or {}
    if not account_id or not isinstance(item, dict):
        return {"ok": False, "error": "missing account/item"}
    with _lock:
        store = ensure_store()
        # Ignore non-FOP accounts if we already know the roster.
        known = {str(a.get("id") or "") for a in store.get("accounts") or []}
        if known and account_id not in known:
            return {"ok": True, "skipped": "not fop account"}
        added = _upsert_txns(store, account_id, [item])
        store["lastSyncAt"] = _utc_now()
        _write_store(store)
    return {"ok": True, "added": added}


def pull_statements(*, months_back: int = 3, pause: bool = True) -> dict:
    """Incremental statement pull for all FOP accounts. Chunks ≤31 days with cooldown."""
    with _lock:
        store = ensure_store()
        accounts = list(store.get("accounts") or [])
    if not accounts:
        refresh_accounts()
        with _lock:
            store = ensure_store()
            accounts = list(store.get("accounts") or [])
    if store.get("sample") or not monobank_io.configured():
        return {"ok": True, "sample": True, "added": 0}

    now = int(time.time())
    start = now - max(1, int(months_back)) * 31 * 86400
    total_added = 0
    errors: list[str] = []

    for acc in accounts:
        aid = str(acc.get("id") or "")
        if not aid:
            continue
        cursor = int((store.get("syncCursor") or {}).get(aid) or 0)
        # Overlap a day so we don't miss edge txns.
        from_ts = max(start, cursor - 86400) if cursor else start
        chunk_from = from_ts
        newest = cursor
        while chunk_from < now:
            chunk_to = min(chunk_from + monobank_io.STATEMENT_MAX_SEC, now)
            try:
                rows = monobank_io.statement(aid, chunk_from, chunk_to)
            except Exception as e:
                errors.append(f"{aid}: {e}")
                break
            with _lock:
                store = ensure_store()
                total_added += _upsert_txns(store, aid, rows)
                for row in rows:
                    newest = max(newest, int(row.get("time") or 0))
                store.setdefault("syncCursor", {})[aid] = max(newest, chunk_to)
                store["lastSyncAt"] = _utc_now()
                _write_store(store)
            # If API returned a full page (~500), step back from oldest in page.
            if len(rows) >= 500:
                oldest = min(int(r.get("time") or chunk_to) for r in rows)
                chunk_to = max(chunk_from + 1, oldest)
            chunk_from = chunk_to
            if pause and chunk_from < now:
                time.sleep(0.2)  # personal cooldown already inside monobank_io
    return {"ok": True, "added": total_added, "errors": errors, "at": _utc_now()}


def register_webhook(public_base: str) -> dict:
    base = str(public_base or "").rstrip("/")
    url = f"{base}/api/hooks/monobank"
    out = monobank_io.set_webhook(url)
    with _lock:
        store = ensure_store()
        store["webhookUrl"] = url
        _write_store(store)
    return {"ok": True, "url": url, "mono": out}


def classify_counterparty(txn: dict) -> str:
    blob = " ".join(
        str(txn.get(k) or "")
        for k in ("description", "comment", "counterEdrpou", "counterIban")
    )
    for key, rx in COUNTERPARTY_RULES:
        if rx.search(blob):
            return key
    return ""


def _txn_money(txn: dict) -> tuple[float, str]:
    code = int(txn.get("currencyCode") or 0)
    # Prefer operationAmount (txn currency) when present.
    cents = txn.get("operationAmount")
    if cents is None:
        cents = txn.get("amount")
    return monobank_io.money_from_cents(cents), monobank_io.currency_code(code)


def index_invoice(inv: dict) -> None:
    """Upsert an invoice into the local match catalog."""
    if not isinstance(inv, dict):
        return
    iid = str(inv.get("id") or "").strip()
    if not iid:
        return
    with _lock:
        store = ensure_store()
        rows = store.setdefault("invoices", [])
        for i, row in enumerate(rows):
            if str(row.get("id") or "") == iid:
                rows[i] = {**row, **inv}
                _write_store(store)
                return
        rows.append(dict(inv))
        _write_store(store)


def record_issued_superplay(pack: dict, month: str) -> None:
    amount = float(pack.get("amount") or 0)
    if amount <= 0:
        return
    direction = str(pack.get("direction") or "mgx").lower()
    line = str(pack.get("line") or "")
    day = str(pack.get("date") or "")  # DD.MM.YYYY
    iso = ""
    if re.match(r"\d{2}\.\d{2}\.\d{4}$", day):
        d, m, y = day.split(".")
        iso = f"{y}-{m}-{d}"
    else:
        iso = str(month or "")[:7] + "-01"
    index_invoice(
        {
            "id": f"sp:{direction}:{month}:{line}:{amount:.2f}:{pack.get('docxName') or pack.get('pdfName') or ''}",
            "clientId": "superplay",
            "project": "playables" if direction == "playables" else "mgx",
            "payer": "superplay",
            "amount": round(amount, 2),
            "currency": "USD",
            "date": iso,
            "label": pack.get("pdfName") or pack.get("docxName") or f"SuperPlay {line}",
            "source": "issued",
            "month": month,
        }
    )


def rebuild_invoice_catalog(db: dict) -> list[dict]:
    """Build matchable invoices from board SoT (Slotomania tasks + Playtika bank + stored issued)."""
    with _lock:
        store = ensure_store()
        existing = [dict(r) for r in store.get("invoices") or [] if str(r.get("source") or "") == "issued"]

    rows: list[dict] = list(existing)
    seen = {str(r.get("id") or "") for r in rows}

    for t in db.get("tasks") or []:
        if str(t.get("clientId") or t.get("client") or "") not in {"slotomania", "sl"} and not str(
            t.get("name") or ""
        ).upper().startswith("SL"):
            # Prefer explicit client; Slotomania money audit tasks always have clientId.
            if str(t.get("clientId") or "") != "slotomania":
                continue
        amount = t.get("invoiceAmount")
        try:
            amount_f = float(amount) if amount not in (None, "") else 0.0
        except (TypeError, ValueError):
            amount_f = 0.0
        if amount_f <= 0:
            continue
        date_raw = str(t.get("invoiceDate") or "")[:10]
        iid = f"sl:{t.get('id')}:{amount_f:.2f}:{date_raw}"
        if iid in seen:
            continue
        seen.add(iid)
        rows.append(
            {
                "id": iid,
                "clientId": "slotomania",
                "project": "slotomania",
                "payer": "playtika_payer",
                "amount": round(amount_f, 2),
                "currency": "USD",
                "date": date_raw,
                "label": str(t.get("invoiceNumber") or t.get("name") or "Slotomania invoice"),
                "source": "slotomania_task",
                "taskId": t.get("id"),
                "url": t.get("invoiceUrl") or t.get("invoiceDocUrl") or "",
            }
        )

    bank = ((db.get("meta") or {}).get("playtikaBank") or {})
    for i, order in enumerate(bank.get("orders") or []):
        if not isinstance(order, dict):
            continue
        hours = float(order.get("hours") or 0)
        # Board bills Playtika at $35/h when order has no explicit USD amount.
        amount_f = float(order.get("amountUsd") or 0) or round(hours * 35.0, 2)
        if amount_f <= 0:
            continue
        inv_label = str(order.get("invoice") or order.get("label") or f"Order {i + 1}")
        date_raw = str(order.get("at") or order.get("date") or "")[:10]
        iid = f"pt:{i}:{amount_f:.2f}:{inv_label}"
        if iid in seen:
            continue
        seen.add(iid)
        rows.append(
            {
                "id": iid,
                "clientId": "playtika",
                "project": "playtika",
                "payer": "playtika_payer",
                "amount": round(amount_f, 2),
                "currency": "USD",
                "date": date_raw,
                "label": inv_label,
                "source": "playtika_bank",
            }
        )

    with _lock:
        store = ensure_store()
        store["invoices"] = rows
        _write_store(store)
    return rows


def _parse_iso_date(raw: str) -> date | None:
    text = str(raw or "").strip()[:10]
    if not re.match(r"\d{4}-\d{2}-\d{2}$", text):
        return None
    try:
        return date.fromisoformat(text)
    except ValueError:
        return None


def _txn_date(txn: dict) -> date | None:
    try:
        return datetime.fromtimestamp(int(txn.get("time") or 0), tz=timezone.utc).date()
    except (TypeError, ValueError, OSError):
        return None


def auto_match(db: dict) -> dict:
    invoices = rebuild_invoice_catalog(db)
    with _lock:
        store = ensure_store()
        matches = dict(store.get("matches") or {})
        used_inv = {str(v.get("invoiceId") or "") for v in matches.values() if v.get("invoiceId")}

        txns: list[dict] = []
        for rows in (store.get("statements") or {}).values():
            txns.extend(rows)

        linked = 0
        for txn in txns:
            tid = str(txn.get("id") or "")
            if not tid or tid in matches:
                continue
            amount, currency = _txn_money(txn)
            if amount <= 0:
                continue  # only inflows
            payer = classify_counterparty(txn)
            if not payer:
                continue
            tday = _txn_date(txn)
            best = None
            best_score = 10**9
            for inv in invoices:
                iid = str(inv.get("id") or "")
                if not iid or iid in used_inv:
                    continue
                if str(inv.get("currency") or "USD") != currency:
                    continue
                if abs(float(inv.get("amount") or 0) - amount) > 0.05:
                    continue
                inv_payer = str(inv.get("payer") or inv.get("clientId") or "")
                if payer == "superplay" and inv_payer not in {"superplay", "superplay"}:
                    if str(inv.get("clientId") or "") != "superplay":
                        continue
                if payer == "playtika_payer" and str(inv.get("payer") or "") not in {
                    "playtika_payer",
                    "playtika",
                    "slotomania",
                } and str(inv.get("clientId") or "") not in {"playtika", "slotomania"}:
                    continue
                iday = _parse_iso_date(str(inv.get("date") or ""))
                slack = 0
                if tday and iday:
                    slack = abs((tday - iday).days)
                    if slack > MATCH_DATE_SLACK_DAYS:
                        continue
                elif tday or iday:
                    slack = MATCH_DATE_SLACK_DAYS  # weaker
                if slack < best_score:
                    best_score = slack
                    best = inv
            if best:
                matches[tid] = {
                    "invoiceId": best["id"],
                    "at": _utc_now(),
                    "manual": False,
                    "project": best.get("project"),
                    "clientId": best.get("clientId"),
                    "label": best.get("label"),
                }
                used_inv.add(str(best["id"]))
                linked += 1

        store["matches"] = matches
        _write_store(store)
    return {"ok": True, "linked": linked}


def manual_match(txn_id: str, invoice_id: str) -> dict:
    tid = str(txn_id or "").strip()
    iid = str(invoice_id or "").strip()
    if not tid:
        raise ValueError("txn id required")
    with _lock:
        store = ensure_store()
        inv = next((r for r in store.get("invoices") or [] if str(r.get("id") or "") == iid), None)
        if iid and not inv:
            raise ValueError("invoice not found")
        matches = store.setdefault("matches", {})
        if not iid:
            matches.pop(tid, None)
        else:
            matches[tid] = {
                "invoiceId": iid,
                "at": _utc_now(),
                "manual": True,
                "project": (inv or {}).get("project"),
                "clientId": (inv or {}).get("clientId"),
                "label": (inv or {}).get("label"),
            }
        _write_store(store)
    return {"ok": True, "match": matches.get(tid)}


def _is_employee_paid(db, client_id, month, person_id, direction, mode="hourly") -> bool:
    """Paid stamp lookup — canary keeps helpers on finance_io; live still on client_io."""
    try:
        import finance_io

        if hasattr(finance_io, "is_employee_paid"):
            return bool(
                finance_io.is_employee_paid(db, client_id, month, person_id, direction, mode=mode)
            )
    except Exception:
        pass
    try:
        import client_io

        return bool(client_io.is_employee_paid(db, client_id, month, person_id, direction, mode=mode))
    except Exception:
        return False


def board_months(db: dict, *, prefer: str | None = None) -> list[str]:
    """Every YYYY-MM that can hold accruals or Paid stamps on this board."""
    months: set[str] = set()
    meta = (db or {}).get("meta") or {}
    cur = str(prefer or meta.get("month") or "")[:7]
    if re.match(r"^\d{4}-\d{2}$", cur):
        months.add(cur)
    for task in (db or {}).get("tasks") or []:
        ym = str(task.get("month") or "")[:7]
        if re.match(r"^\d{4}-\d{2}$", ym):
            months.add(ym)
    paid_root = meta.get("employeePaid") or {}
    if isinstance(paid_root, dict):
        for by_month in paid_root.values():
            if not isinstance(by_month, dict):
                continue
            for ym in by_month:
                key = str(ym)[:7]
                if re.match(r"^\d{4}-\d{2}$", key):
                    months.add(key)
    if not months and re.match(r"^\d{4}-\d{2}$", cur):
        months.add(cur)
    return sorted(months)


def team_debt(db: dict, month: str, usd_uah: float) -> dict:
    """Accrued − Paid across all board months (not only the desk month).

    Paid stamps stay per-client / per-month / per-mode — unchanged.
    FOP cover is the unpaid fixed-DM ``fopUsd`` sum across those months.
    """
    import finance_io

    months = board_months(db, prefer=month)
    if not months and re.match(r"^\d{4}-\d{2}$", str(month or "")[:7]):
        months = [str(month)[:7]]

    fx = float(usd_uah or 0) or 41.2
    people: dict[str, dict] = {}
    fop_cover_usd = 0.0
    by_month: dict[str, float] = {}

    def add_row(
        person_id: str,
        name: str,
        usd: float,
        *,
        kind: str,
        client_id: str,
        mode: str,
        direction: str,
        ym: str,
    ):
        if usd <= 0.005:
            return
        pid = str(person_id or "").strip() or "unknown"
        paid = _is_employee_paid(db, client_id, ym, pid, direction, mode=mode)
        if paid:
            return
        cur = people.setdefault(
            f"{pid}:{kind}",
            {
                "personId": pid,
                "name": name,
                "kind": kind,
                "clientId": client_id,
                "usd": 0.0,
            },
        )
        cur["usd"] = round(cur["usd"] + usd, 2)
        by_month[ym] = round(by_month.get(ym, 0.0) + usd, 2)

    for ym in months:
        try:
            snap = finance_io.snapshot(db, ym)
        except Exception:
            continue
        if not fx or fx <= 0:
            fx = float((snap.get("nbu") or {}).get("rate") or 41.2)

        for row in snap.get("payroll") or []:
            pid = str(row.get("id") or "")
            name = str(row.get("name") or pid)
            mgx = float(row.get("payUsdMgx") or 0)
            play = float(row.get("payUsdPlay") or 0)
            pt = float(row.get("payUsdPt") or 0)
            if mgx:
                add_row(
                    pid,
                    name,
                    mgx,
                    kind="hourly",
                    client_id="superplay",
                    mode="hourly",
                    direction="mgx",
                    ym=ym,
                )
            if play:
                add_row(
                    pid,
                    name,
                    play,
                    kind="hourly",
                    client_id="superplay",
                    mode="hourly",
                    direction="playables",
                    ym=ym,
                )
            if pt:
                add_row(
                    pid,
                    name,
                    pt,
                    kind="hourly",
                    client_id="playtika",
                    mode="hourly",
                    direction="mgx",
                    ym=ym,
                )

        fixed = snap.get("spPlayableFixed") or {}
        for row in fixed.get("payroll") or []:
            pid = str(row.get("id") or "")
            name = str(row.get("name") or pid)
            base = float(row["payDueUsd"] if "payDueUsd" in row else row.get("payUsd") or 0)
            fop = float(row["fopDueUsd"] if "fopDueUsd" in row else row.get("fopUsd") or 0)
            paid = _is_employee_paid(db, "superplay", ym, pid, "playables", mode="fixed")
            if paid:
                continue
            if base:
                add_row(
                    pid,
                    name,
                    base,
                    kind="fixed",
                    client_id="superplay",
                    mode="fixed",
                    direction="playables",
                    ym=ym,
                )
            if fop:
                fop_cover_usd = round(fop_cover_usd + fop, 2)
                by_month[ym] = round(by_month.get(ym, 0.0) + fop, 2)

        sl = snap.get("slPay") or snap.get("slPlayables") or {}
        for pack in sl.get("playables") or []:
            if str(pack.get("crewStatus") or "") != "due":
                continue
            for person in pack.get("people") or []:
                if person.get("paid"):
                    continue
                pid = str(person.get("id") or "")
                name = str(person.get("name") or pid)
                usd = float(person.get("payUsd") or 0)
                if usd <= 0.005:
                    continue
                key = f"{pid}:sl"
                cur = people.setdefault(
                    key,
                    {
                        "personId": pid,
                        "name": name,
                        "kind": "slotomania",
                        "clientId": "slotomania",
                        "usd": 0.0,
                    },
                )
                cur["usd"] = round(cur["usd"] + usd, 2)
                by_month[ym] = round(by_month.get(ym, 0.0) + usd, 2)

    rows = sorted(people.values(), key=lambda r: (-r["usd"], r["name"]))
    for r in rows:
        r["uah"] = round(r["usd"] * fx, 2)
    total_usd = round(sum(r["usd"] for r in rows), 2)
    fop_uah = round(fop_cover_usd * fx, 2)
    return {
        "month": month,
        "scope": "all",
        "months": months,
        "byMonthUsd": {m: by_month.get(m, 0.0) for m in months},
        "usdUah": fx,
        "people": rows,
        "totalUsd": total_usd,
        "totalUah": round(total_usd * fx, 2),
        "fopCover": {
            "present": fop_cover_usd > 0.005,
            "usd": fop_cover_usd,
            "uah": fop_uah,
            "note": (
                "FOP 6% top-up on unpaid SuperPlay fixed DM seats across all months (board fopUsd)."
                if fop_cover_usd > 0.005
                else "No separate employer FOP-tax ledger beyond fixed DM fopUsd on unpaid seats."
            ),
        },
        "totalWithFopUsd": round(total_usd + fop_cover_usd, 2),
        "totalWithFopUah": round((total_usd + fop_cover_usd) * fx, 2),
    }


def _quarter_bounds(today: date | None = None) -> tuple[date, date]:
    today = today or datetime.now(timezone.utc).date()
    q = (today.month - 1) // 3
    start_month = q * 3 + 1
    start = date(today.year, start_month, 1)
    if start_month + 3 > 12:
        end = date(today.year + 1, 1, 1)
    else:
        end = date(today.year, start_month + 3, 1)
    return start, end


def tax_reserve(store: dict, usd_uah: float) -> dict:
    pct = tax_reserve_pct(store)
    start, end = _quarter_bounds()
    received_uah = 0.0
    received_usd = 0.0
    for rows in (store.get("statements") or {}).values():
        for txn in rows:
            amount, currency = _txn_money(txn)
            if amount <= 0:
                continue
            if not classify_counterparty(txn):
                continue
            tday = _txn_date(txn)
            if not tday or not (start <= tday < end):
                continue
            if currency == "UAH":
                received_uah += amount
            elif currency == "USD":
                received_usd += amount
                received_uah += amount * usd_uah
            else:
                continue
    received_uah = round(received_uah, 2)
    reserve_uah = round(received_uah * pct, 2)
    return {
        "pct": pct,
        "quarterStart": start.isoformat(),
        "quarterEnd": end.isoformat(),
        "receivedClientUah": received_uah,
        "receivedClientUsd": round(received_usd, 2),
        "reserveUah": reserve_uah,
        "reserveUsd": round(reserve_uah / usd_uah, 2) if usd_uah else 0.0,
    }


def _inflow_rows(store: dict, limit: int = 40) -> list[dict]:
    matches = store.get("matches") or {}
    inv_by_id = {str(i.get("id") or ""): i for i in store.get("invoices") or []}
    rows: list[dict] = []
    for account_rows in (store.get("statements") or {}).values():
        for txn in account_rows:
            amount, currency = _txn_money(txn)
            if amount <= 0:
                continue
            payer = classify_counterparty(txn)
            if not payer:
                continue
            tid = str(txn.get("id") or "")
            match = matches.get(tid) or {}
            inv = inv_by_id.get(str(match.get("invoiceId") or "")) if match else None
            rows.append(
                {
                    "id": tid,
                    "time": txn.get("time"),
                    "at": datetime.fromtimestamp(int(txn.get("time") or 0), tz=timezone.utc).isoformat()
                    if txn.get("time")
                    else "",
                    "description": txn.get("description") or "",
                    "comment": txn.get("comment") or "",
                    "amount": amount,
                    "currency": currency,
                    "payer": payer,
                    "matched": bool(match.get("invoiceId")),
                    "manual": bool(match.get("manual")),
                    "invoiceId": match.get("invoiceId") or "",
                    "invoiceLabel": (match.get("label") or (inv or {}).get("label") or ""),
                    "project": match.get("project") or (inv or {}).get("project") or "",
                    "clientId": match.get("clientId") or (inv or {}).get("clientId") or "",
                }
            )
    rows.sort(key=lambda r: int(r.get("time") or 0), reverse=True)
    return rows[:limit]


def summary(db: dict, month: str, *, nbu_fallback: float | None = None) -> dict:
    store = ensure_store()
    if not store.get("accounts"):
        try:
            refresh_accounts()
            store = ensure_store()
        except Exception:
            pass
    fx_pack = _fx_uah(nbu_fallback)
    usd_uah = float(fx_pack.get("usdUah") or 41.2)

    accounts = []
    total_uah = 0.0
    for acc in store.get("accounts") or []:
        money = float(acc.get("balanceMoney") or 0)
        cur = str(acc.get("currency") or "")
        if cur == "UAH":
            uah = money
        elif cur == "USD":
            uah = round(money * usd_uah, 2)
        else:
            uah = 0.0
        total_uah += uah
        accounts.append({**acc, "uahEquiv": round(uah, 2)})

    debt = team_debt(db, month, usd_uah)
    reserve = tax_reserve(store, usd_uah)
    debt_uah = float(debt.get("totalWithFopUah") or debt.get("totalUah") or 0)
    mine = round(total_uah - debt_uah - float(reserve.get("reserveUah") or 0), 2)

    unmatched = [r for r in _inflow_rows(store, limit=80) if not r.get("matched")]
    invoices = [
        {
            "id": i.get("id"),
            "label": i.get("label"),
            "amount": i.get("amount"),
            "currency": i.get("currency"),
            "date": i.get("date"),
            "project": i.get("project"),
            "clientId": i.get("clientId"),
        }
        for i in store.get("invoices") or []
    ]

    return {
        "ok": True,
        "sample": bool(store.get("sample")),
        "tokenConfigured": monobank_io.configured(),
        "updatedAt": store.get("lastSyncAt") or store.get("balancesAt") or "",
        "balancesAt": store.get("balancesAt") or "",
        "webhookUrl": store.get("webhookUrl") or "",
        "fx": fx_pack,
        "accounts": accounts,
        "totalOnAccountsUah": round(total_uah, 2),
        "teamDebt": debt,
        "taxReserve": reserve,
        "mineUah": mine,
        "mineNegative": mine < 0,
        "inflows": _inflow_rows(store),
        "unmatchedCount": len(unmatched),
        "invoices": invoices,
        "settings": {"taxReservePct": tax_reserve_pct(store)},
        "fopTaxNote": debt.get("fopCover", {}).get("note") or "",
    }


def sync_all(db: dict, month: str, *, public_base: str = "") -> dict:
    acc = refresh_accounts()
    pulled = pull_statements(months_back=4)
    rebuild_invoice_catalog(db)
    matched = auto_match(db)
    if public_base and monobank_io.configured() and not acc.get("sample"):
        try:
            register_webhook(public_base)
        except Exception as e:
            matched["webhookError"] = str(e)[:200]
    return {
        "ok": True,
        "accounts": acc,
        "statements": pulled,
        "matched": matched,
        "summary": summary(db, month),
    }
