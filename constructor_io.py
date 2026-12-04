"""Constructor read model. Cabinet and Order project the live desk.

Layers, in order: cabinet → order → place → conveyor → field → update.
This slice builds cabinet + order. Place, conveyor, field, and update stay
reserved so task cards and client cabinets are not rewritten.

An order is the same card: order id == task id. Nothing here writes db.json.
"""
from __future__ import annotations

import board_env
import client_io
import direction_io

# Ukrainian names on the track: Кабінет, Замовлення, Місця, Конвеєр, Поля, Оновлення.
LAYERS = ("cabinet", "order", "place", "conveyor", "field", "update")
BUILT = ("cabinet", "order")
RESERVED = tuple(layer for layer in LAYERS if layer not in BUILT)
LAYER_STATE = {
    "cabinet": "live",
    "order": "projected",
    "place": "reserved",
    "conveyor": "reserved",
    "field": "reserved",
    "update": "reserved",
}


def _hours(task: dict) -> float:
    try:
        return round(float(task.get("hours") or 0), 2)
    except (TypeError, ValueError):
        return 0.0


def project_cabinet(row: dict) -> dict:
    """One client desk. Reads client_io; does not store a second cabinet."""
    cid = str(row.get("id") or "")
    item = client_io.spec(cid)
    drive_lines = item.get("driveLines") or {}
    return {
        "kind": "cabinet",
        "id": cid,
        "label": item.get("label") or row.get("label") or cid,
        "archived": bool(row.get("archived")),
        "builtin": bool(row.get("builtin")),
        "money": item.get("money") or "month_end",
        "directions": list(item.get("directions") or ()),
        "rates": {str(k): float(v) for k, v in (item.get("rates") or {}).items()},
        "lines": {str(k): list(v) for k, v in (item.get("lines") or {}).items()},
        "lineDefault": {str(k): str(v) for k, v in (item.get("lineDefault") or {}).items()},
        "excelKind": item.get("excelKind") or "hours",
        "login": item.get("login") or item.get("label") or cid,
        "aliases": list(item.get("aliases") or []),
        "drive": {
            "root": item.get("driveRoot") or "",
            "docs": item.get("driveDocs") or "",
            "calc": item.get("driveCalc") or "",
            "lines": {str(k): str(v) for k, v in drive_lines.items() if v},
            "mode": "read" if board_env.mirror_on() else "live",
        },
        "layers": dict(LAYER_STATE),
    }


def cabinets(db: dict) -> list[dict]:
    client_io.load_cabinets(db)
    return [project_cabinet(row) for row in client_io.cabinet_list()]


def project_order(task: dict, cabinet_id: str) -> dict:
    """One card, read as an order. line/status are keys for later layers, not records."""
    status = str(task.get("studioStatus") or "new")
    return {
        "kind": "order",
        "id": str(task.get("id") or ""),
        "taskId": str(task.get("id") or ""),
        "cabinetId": cabinet_id,
        "name": str(task.get("name") or "").strip(),
        "month": str(task.get("month") or ""),
        "direction": direction_io.of_task(task),
        "line": client_io.line_of(task),
        "status": status,
        "statusLabel": direction_io.studio_status_label(task),
        "hours": _hours(task),
        "urgent": bool(task.get("urgent")),
    }


def project_orders(db: dict, cabinet_id: str, month: str = "") -> list[dict]:
    """Tasks whose client is this cabinet. Unknown ids return nothing (not SuperPlay)."""
    client_io.load_cabinets(db)
    want = str(cabinet_id or "").strip().lower()
    if want not in client_io.known_ids():
        return []
    want_month = str(month or "").strip()
    out: list[dict] = []
    for task in db.get("tasks") or []:
        if not isinstance(task, dict):
            continue
        if client_io.of_task(task) != want:
            continue
        if want_month and str(task.get("month") or "") != want_month:
            continue
        out.append(project_order(task, want))
    out.sort(key=lambda row: (row["month"], row["name"].lower(), row["id"]))
    return out


def _counts(orders: list[dict]) -> dict:
    by_status: dict[str, int] = {}
    by_direction: dict[str, int] = {}
    by_line: dict[str, int] = {}
    for row in orders:
        by_status[row["status"]] = by_status.get(row["status"], 0) + 1
        by_direction[row["direction"]] = by_direction.get(row["direction"], 0) + 1
        by_line[row["line"]] = by_line.get(row["line"], 0) + 1
    return {
        "orders": len(orders),
        "byStatus": by_status,
        "byDirection": by_direction,
        "byLine": by_line,
    }


def view(db: dict, cabinet_id: str = "", month: str = "") -> dict:
    """Read model for GET /api/constructor. Does not write the db."""
    rows = cabinets(db)
    ids = [row["id"] for row in rows]
    want = str(cabinet_id or "").strip().lower()
    if not want:
        return {
            "ok": True,
            "track": "constructor",
            "layers": list(LAYERS),
            "built": list(BUILT),
            "reserved": list(RESERVED),
            "cabinetIds": ids,
            "cabinets": rows,
            "cabinet": None,
            "orders": [],
            "counts": _counts([]),
        }
    picked = next((row for row in rows if row["id"] == want), None)
    if picked is None:
        return {
            "ok": False,
            "error": "unknown cabinet",
            "track": "constructor",
            "cabinetIds": ids,
        }
    orders = project_orders(db, want, month)
    return {
        "ok": True,
        "track": "constructor",
        "layers": list(LAYERS),
        "built": list(BUILT),
        "reserved": list(RESERVED),
        "cabinetIds": ids,
        "cabinets": [picked],
        "cabinet": picked,
        "orders": orders,
        "counts": _counts(orders),
    }
