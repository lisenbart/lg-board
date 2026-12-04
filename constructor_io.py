"""Constructor read model. Cabinet, Order, and Place project the live desk.

Layers, in order: cabinet → order → place → conveyor → field → update.
This slice builds cabinet, order, and place. Conveyor, field, and update stay
reserved so task cards and client cabinets are not rewritten.

An order is the same card: order id == task id. A place is a line the card
already sits on (DD, SGH, SL), one shelf per direction. Nothing here writes db.json.
"""
from __future__ import annotations

import board_env
import client_io
import direction_io

# Ukrainian names on the track: Кабінет, Замовлення, Місця, Конвеєр, Поля, Оновлення.
LAYERS = ("cabinet", "order", "place", "conveyor", "field", "update")
BUILT = ("cabinet", "order", "place")
RESERVED = tuple(layer for layer in LAYERS if layer not in BUILT)
LAYER_STATE = {
    "cabinet": "live",
    "order": "projected",
    "place": "projected",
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


def place_id(cabinet_id: str, direction: str, line: str) -> str:
    """Stable shelf id. The same line code in two directions is two places."""
    return f"{cabinet_id}:{direction}:{line}"


def project_order(task: dict, cabinet_id: str) -> dict:
    """One card, read as an order. status is a conveyor key, not a conveyor record."""
    status = str(task.get("studioStatus") or "new")
    direction = direction_io.of_task(task)
    line = client_io.line_of(task)
    return {
        "kind": "order",
        "id": str(task.get("id") or ""),
        "taskId": str(task.get("id") or ""),
        "cabinetId": cabinet_id,
        "placeId": place_id(cabinet_id, direction, line),
        "name": str(task.get("name") or "").strip(),
        "month": str(task.get("month") or ""),
        "direction": direction,
        "line": line,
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


def project_places(cabinet: dict, orders: list[dict]) -> list[dict]:
    """Shelves for one cabinet. Declared lines stay even when they hold no orders."""
    cid = str(cabinet.get("id") or "")
    lines = cabinet.get("lines") or {}
    drive_lines = (cabinet.get("drive") or {}).get("lines") or {}
    seen: set[tuple[str, str]] = set()
    slots: list[tuple[str, str, bool]] = []
    for direction in cabinet.get("directions") or []:
        for line in lines.get(direction) or []:
            key = (str(direction), str(line))
            if key in seen or not key[1]:
                continue
            seen.add(key)
            slots.append((key[0], key[1], True))
    extras: list[tuple[str, str, bool]] = []
    for order in orders:
        key = (str(order.get("direction") or ""), str(order.get("line") or ""))
        if not key[0] or not key[1] or key in seen:
            continue
        seen.add(key)
        extras.append((key[0], key[1], False))
    extras.sort(key=lambda row: (row[0], row[1]))
    held: dict[str, int] = {}
    for order in orders:
        pid = str(order.get("placeId") or "")
        if pid:
            held[pid] = held.get(pid, 0) + 1
    out: list[dict] = []
    for direction, line, declared in slots + extras:
        pid = place_id(cid, direction, line)
        out.append(
            {
                "kind": "place",
                "id": pid,
                "cabinetId": cid,
                "direction": direction,
                "line": line,
                "label": line,
                "declared": declared,
                "drive": str(drive_lines.get(line) or ""),
                "orders": held.get(pid, 0),
            }
        )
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
            "places": [],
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
    places = project_places(picked, orders)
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
        "places": places,
        "counts": _counts(orders),
    }
