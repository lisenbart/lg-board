"""Playtika prepaid hour bank — orders credit, board task hours debit."""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

import client_io
import excel_io

WARN_BELOW = 40.0


def _row_paid(row: dict | None) -> bool:
    raw = (row or {}).get("paid")
    if raw is True:
        return True
    if raw is False or raw is None:
        return False
    return str(raw).strip().lower() in {"1", "true", "yes", "paid"}


def _utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _round_h(n: float) -> float:
    return round(float(n) + 1e-9, 1)


def ensure(meta: dict | None) -> dict:
    """Return playtikaBank on meta, seeding the known 400h order once."""
    m = meta if isinstance(meta, dict) else {}
    bank = m.get("playtikaBank")
    if not isinstance(bank, dict):
        bank = {}
    orders = bank.get("orders")
    if not isinstance(orders, list):
        orders = []
    if not orders:
        orders = [
            {
                "id": "pb-carry",
                "at": _utc_now(),
                "hours": 0.0,
                "note": "Carry left from previous order — set when known",
                "kind": "carry",
            },
            {
                "id": "pb-order-400",
                "at": _utc_now(),
                "hours": 400.0,
                "note": "New order 400h",
                "kind": "order",
                "paid": False,
                "paidAt": "",
            },
        ]
    warn = bank.get("warnBelow")
    try:
        warn_below = float(warn) if warn is not None else WARN_BELOW
    except (TypeError, ValueError):
        warn_below = WARN_BELOW
    cleaned = []
    for row in orders:
        if not isinstance(row, dict):
            continue
        try:
            hours = float(str(row.get("hours") or "0").replace(",", "."))
        except (TypeError, ValueError):
            continue
        if hours < 0:
            hours = 0.0
        kind = str(row.get("kind") or "order").strip() or "order"
        cleaned.append(
            {
                "id": str(row.get("id") or f"pb-{len(cleaned)+1}"),
                "at": str(row.get("at") or _utc_now()),
                "hours": _round_h(hours),
                "note": str(row.get("note") or "").strip(),
                "kind": kind,
                "invoice": str(row.get("invoice") or "").strip(),
                "paid": _row_paid(row) if kind != "carry" else False,
                "paidAt": str(row.get("paidAt") or "").strip() if kind != "carry" and _row_paid(row) else "",
            }
        )
    if not any(r.get("kind") == "carry" for r in cleaned):
        cleaned.insert(
            0,
            {
                "id": "pb-carry",
                "at": _utc_now(),
                "hours": 0.0,
                "note": "Carry left from previous order — set when known",
                "kind": "carry",
                "invoice": "",
                "paid": False,
                "paidAt": "",
            },
        )
    out = {"orders": cleaned, "warnBelow": _round_h(max(0.0, warn_below))}
    m["playtikaBank"] = out
    return out


def ordered_hours(bank: dict) -> float:
    return _round_h(sum(float(r.get("hours") or 0) for r in (bank.get("orders") or [])))


def used_hours(db: dict, month: str = "") -> float:
    """Sum client hours on Playtika tasks. Empty month = all time (bank drain)."""
    tasks = client_io.tasks_for(db, client_io.PLAYTIKA, month)
    total = 0.0
    for t in tasks:
        total += excel_io.client_hours(t)
    return _round_h(total)


def snapshot(db: dict, month: str = "") -> dict[str, Any]:
    meta = db.get("meta") if isinstance(db.get("meta"), dict) else {}
    raw = meta.get("playtikaBank")
    if isinstance(raw, dict) and isinstance(raw.get("orders"), list) and raw.get("orders"):
        bank = raw
    else:
        # Defaults without mutating db — load_db seeds + saves the live ledger.
        bank = {
            "orders": [
                {
                    "id": "pb-carry",
                    "at": "",
                    "hours": 0.0,
                    "note": "Carry left from previous order — set when known",
                    "kind": "carry",
                },
                {
                    "id": "pb-order-400",
                    "at": "",
                    "hours": 400.0,
                    "note": "New order 400h",
                    "kind": "order",
                    "paid": False,
                    "paidAt": "",
                },
            ],
            "warnBelow": WARN_BELOW,
        }
    rows = list(bank.get("orders") or [])
    carry = _round_h(sum(float(r.get("hours") or 0) for r in rows if str(r.get("kind") or "") == "carry"))
    order_hours = _round_h(
        sum(float(r.get("hours") or 0) for r in rows if str(r.get("kind") or "") != "carry")
    )
    ordered = _round_h(carry + order_hours)
    used_all = used_hours(db, "")
    used_month = used_hours(db, month) if month else used_all
    left = _round_h(ordered - used_all)
    warn = float(bank.get("warnBelow") or WARN_BELOW)
    paid_hours = _round_h(
        sum(
            float(r.get("hours") or 0)
            for r in rows
            if str(r.get("kind") or "") != "carry" and _row_paid(r)
        )
    )
    unpaid_hours = _round_h(max(0.0, order_hours - paid_hours))
    rate = float(client_io.rate_of(client_io.PLAYTIKA, "mgx"))
    return {
        "clientId": client_io.PLAYTIKA,
        "orders": rows,
        "carry": carry,
        "orderHours": order_hours,
        "ordered": ordered,
        "paidHours": paid_hours,
        "unpaidHours": unpaid_hours,
        "used": used_all,
        "usedMonth": used_month,
        "left": left,
        "warnBelow": warn,
        "low": left <= warn,
        "month": str(month or ""),
        "rate": rate,
        "orderedUsd": round(ordered * rate, 2),
        "paidUsd": round(paid_hours * rate, 2),
        "unpaidUsd": round(unpaid_hours * rate, 2),
    }


def hours_public(snap: dict | None) -> dict:
    """Hours picture for Client / LP. No $/rate."""
    s = snap if isinstance(snap, dict) else {}
    keep = (
        "clientId",
        "orders",
        "carry",
        "orderHours",
        "ordered",
        "paidHours",
        "unpaidHours",
        "used",
        "usedMonth",
        "left",
        "warnBelow",
        "low",
        "month",
    )
    out = {k: s.get(k) for k in keep}
    # Orders may still carry invoice notes; drop USD-adjacent fields from rows.
    rows = []
    for row in out.get("orders") or []:
        if not isinstance(row, dict):
            continue
        rows.append(
            {
                "id": row.get("id"),
                "at": row.get("at"),
                "hours": row.get("hours"),
                "note": row.get("note"),
                "kind": row.get("kind"),
                "paid": _row_paid(row),
                "paidAt": row.get("paidAt") or "",
            }
        )
    out["orders"] = rows
    return out


def set_orders(meta: dict, orders: list, warn_below: float | None = None) -> dict:
    bank = ensure(meta)
    rows = []
    for row in orders or []:
        if not isinstance(row, dict):
            continue
        try:
            hours = float(str(row.get("hours") or "0").replace(",", "."))
        except (TypeError, ValueError):
            raise ValueError("order hours must be a number") from None
        if hours < 0:
            raise ValueError("order hours must be 0 or more")
        kind = str(row.get("kind") or "order").strip() or "order"
        paid = _row_paid(row) if kind != "carry" else False
        rows.append(
            {
                "id": str(row.get("id") or f"pb-{len(rows)+1}"),
                "at": str(row.get("at") or _utc_now()),
                "hours": _round_h(hours),
                "note": str(row.get("note") or "").strip(),
                "kind": kind,
                "invoice": str(row.get("invoice") or "").strip(),
                "paid": paid,
                "paidAt": str(row.get("paidAt") or "").strip() or (_utc_now() if paid else ""),
            }
        )
    # Carry (leftover from previous order) must always exist — accidental delete restores it at 0.
    if not any(str(r.get("kind") or "") == "carry" for r in rows):
        rows.insert(
            0,
            {
                "id": "pb-carry",
                "at": _utc_now(),
                "hours": 0.0,
                "note": "Carry left from previous order — set when known",
                "kind": "carry",
                "invoice": "",
            },
        )
    bank["orders"] = rows
    if warn_below is not None:
        bank["warnBelow"] = _round_h(max(0.0, float(warn_below)))
    meta["playtikaBank"] = bank
    return bank


def add_order(
    meta: dict,
    hours: float,
    note: str = "",
    kind: str = "order",
    invoice: str = "",
) -> dict:
    bank = ensure(meta)
    try:
        h = float(hours)
    except (TypeError, ValueError):
        raise ValueError("hours must be a number") from None
    if h < 0:
        raise ValueError("hours must be 0 or more")
    row = {
        "id": f"pb-{int(datetime.now(timezone.utc).timestamp())}",
        "at": _utc_now(),
        "hours": _round_h(h),
        "note": str(note or "").strip(),
        "kind": str(kind or "order").strip() or "order",
        "invoice": str(invoice or "").strip(),
        "paid": False,
        "paidAt": "",
    }
    bank.setdefault("orders", []).append(row)
    meta["playtikaBank"] = bank
    return row
