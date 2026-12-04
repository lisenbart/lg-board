"""Constructor read model. Cabinet, Order, Place, and Conveyor project the live desk.

Layers, in order: cabinet → order → place → conveyor → field → update.
This slice builds cabinet, order, place, and conveyor. Field and update stay
reserved so task cards and client cabinets are not rewritten.

An order is the same card: order id == task id. A place is a line the card
already sits on (DD, SGH, SL). A conveyor column is one status in that
direction's pipeline. Nothing here writes db.json.
"""
from __future__ import annotations

import json

import board_env
import client_io
import direction_io

# Ukrainian names on the track: Кабінет, Замовлення, Місця, Конвеєр, Поля, Оновлення.
LAYERS = ("cabinet", "order", "place", "conveyor", "field", "update")
BUILT = ("cabinet", "order", "place", "conveyor")
RESERVED = tuple(layer for layer in LAYERS if layer not in BUILT)
LAYER_STATE = {
    "cabinet": "live",
    "order": "projected",
    "place": "projected",
    "conveyor": "projected",
    "field": "reserved",
    "update": "reserved",
}
MGX_FLOW = (
    "new",
    "wip",
    "revision",
    "tlcheck",
    "done",
    "approve",
    "closed",
    "paused",
    "cancelled",
)
# Keys the clickable sample is allowed to show. Rates, pins, and Drive URLs stay off it.
_SAMPLE_DROP = {"drive", "rates", "pin", "login", "aliases"}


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


def conveyor_id(cabinet_id: str, direction: str, status: str) -> str:
    return f"{cabinet_id}:{direction}:{status}"


def conveyor_flow(cabinet_id: str, direction: str) -> list[tuple[str, str]]:
    """Status columns for one direction, in pipeline order."""
    if cabinet_id == client_io.PLAYTIKA:
        keys = direction_io.PLAYTIKA_OPS_STATUSES
        labels = direction_io.PLAYTIKA_STATUS
    elif direction == direction_io.PLAYABLES:
        keys = direction_io.PLAY_OPS_STATUSES
        labels = direction_io.PLAY_STATUS
    else:
        keys = MGX_FLOW
        labels = direction_io.MGX_STATUS
    return [(str(key), str(labels.get(key) or key)) for key in keys]


def project_order(task: dict, cabinet_id: str) -> dict:
    """One card, read as an order."""
    status = str(task.get("studioStatus") or "new")
    direction = direction_io.of_task(task)
    line = client_io.line_of(task)
    return {
        "kind": "order",
        "id": str(task.get("id") or ""),
        "taskId": str(task.get("id") or ""),
        "cabinetId": cabinet_id,
        "placeId": place_id(cabinet_id, direction, line),
        "conveyorId": conveyor_id(cabinet_id, direction, status),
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


def project_conveyor(cabinet: dict, orders: list[dict]) -> list[dict]:
    """One column per pipeline status. Empty columns stay, so the board is visible."""
    cid = str(cabinet.get("id") or "")
    directions = [str(d) for d in (cabinet.get("directions") or []) if str(d)]
    for order in orders:
        direction = str(order.get("direction") or "")
        if direction and direction not in directions:
            directions.append(direction)
    columns: list[dict] = []
    seen: set[str] = set()
    for direction in directions:
        for status, label in conveyor_flow(cid, direction):
            col_id = conveyor_id(cid, direction, status)
            if col_id in seen:
                continue
            seen.add(col_id)
            columns.append(
                {
                    "kind": "conveyor",
                    "id": col_id,
                    "cabinetId": cid,
                    "direction": direction,
                    "status": status,
                    "label": label,
                    "declared": True,
                    "orders": 0,
                }
            )
    extras: list[dict] = []
    for order in orders:
        col_id = str(order.get("conveyorId") or "")
        if not col_id or col_id in seen:
            continue
        seen.add(col_id)
        extras.append(
            {
                "kind": "conveyor",
                "id": col_id,
                "cabinetId": cid,
                "direction": str(order.get("direction") or ""),
                "status": str(order.get("status") or ""),
                "label": str(order.get("statusLabel") or order.get("status") or ""),
                "declared": False,
                "orders": 0,
            }
        )
    extras.sort(key=lambda row: (row["direction"], row["status"]))
    columns.extend(extras)
    held = {row["id"]: row for row in columns}
    for order in orders:
        col = held.get(str(order.get("conveyorId") or ""))
        if col is not None:
            col["orders"] += 1
    return columns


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
            "conveyors": [],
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
    conveyors = project_conveyor(picked, orders)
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
        "conveyors": conveyors,
        "counts": _counts(orders),
    }


def scrub_sample(obj):
    """Drop rates, pins, logins, and Drive URLs from the clickable sample."""
    if isinstance(obj, dict):
        return {key: scrub_sample(value) for key, value in obj.items() if key not in _SAMPLE_DROP}
    if isinstance(obj, list):
        return [scrub_sample(value) for value in obj]
    return obj


def sample_pack(db: dict | None = None) -> dict:
    """Every cabinet from seed.json, safe to open without a studio PIN.

    Reads the committed seed only. Does not open data/db.json.
    """
    if db is None:
        path = board_env.ROOT / "data" / "seed.json"
        db = json.loads(path.read_text(encoding="utf-8"))
    listed = scrub_sample(view(db))
    boards = {}
    for cid in listed.get("cabinetIds") or []:
        boards[cid] = scrub_sample(view(db, cid))
    return {
        "ok": True,
        "sample": True,
        "source": "seed",
        "layers": listed.get("layers") or list(LAYERS),
        "built": listed.get("built") or list(BUILT),
        "reserved": listed.get("reserved") or list(RESERVED),
        "cabinetIds": listed.get("cabinetIds") or [],
        "cabinets": listed.get("cabinets") or [],
        "boards": boards,
    }
