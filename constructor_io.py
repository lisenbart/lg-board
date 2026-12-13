"""Constructor model under the live desk.

Layers: cabinet → order → place → conveyor → field → update.
The live board UI stays the same; this module names the construction under it.
An order is the same card: order id == task id. Places, conveyors, fields, and
updates are read off that card. apply_order_to_task writes those fields back
onto the task dict without touching unrelated keys.

Adaptivity (model, not deploy):
- Small change: add/remove a person on a card, hours, status, activity →
  projection and sync_task follow the live task / people map.
- Whole layer: add/remove a cabinet, line, or status column → places and
  conveyors rebuild (declared shelves stay; undeclared extras appear from
  orders; empty declared columns stay). Orphan seats and unknown cabinets
  show up in integrity().
- Missing people on a card are marked missing=True; sync clears seats that
  are no longer in `who`.

Thin-transfer safety (sync_task / apply_order_to_task):
- Only constructor fields are rewritten: name, line, status, hours, deadline
  (ISO), urgent, who seats (incl. lengthHours / devHelp), activity.
- Live-only keys stay put: brief, folder/doc/result URLs, comments, statusLog,
  videos, excelStatus, PO/quote, handed*, playableHtml, etc.
- Non-ISO deadlines are kept when projection cannot represent them.
- Empty lengthHours means clear breakdown, not sum([]) → 0 (excel_io contract).

Live cabinet writes go through save_cabinet / archive_cabinet, then
sync_cabinet_orders so places stay coherent with order.line after line edits.
The /constructor/ page is a lab, not the team desk. Draft boards stay in the
browser and never write data/db.json.
Live studio keeps constructor_writes off until an explicit flag is set.
"""
from __future__ import annotations

import json
import re
from datetime import datetime, timezone

import board_env
from system import client as client_io
from system import work as direction_io

# Ukrainian names on the track: Кабінет, Замовлення, Місця, Конвеєр, Поля, Оновлення.
LAYERS = ("cabinet", "order", "place", "conveyor", "field", "update")
BUILT = ("cabinet", "order", "place", "conveyor", "field", "update")
RESERVED = tuple(layer for layer in LAYERS if layer not in BUILT)
LAYER_STATE = {
    "cabinet": "live",
    "order": "projected",
    "place": "projected",
    "conveyor": "projected",
    "field": "projected",
    "update": "projected",
}
# The three columns every cabinet shows. Values stay on the order.
FIELD_DEFS = (
    ("hours", "Години", "number"),
    ("deadline", "Термін", "date"),
    ("who", "Хто сидить", "people"),
)
_ROLE_LABEL = {
    "designer": "Дизайнер",
    "teamlead": "Тімлід",
    "art_director": "AD",
    "programmer": "DEV",
    "manager": "Менеджер",
    "finance": "Фінанси",
    "client": "Клієнт",
}
_SEAT_LABEL = {
    "assignee": "Веде",
    "dev": "DEV",
    "md": "MD",
    "help": "Ще",
    "devHelp": "DEV ще",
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
# Draft pipelines. Labels match the live desk; ids stay stable for conveyors.
PIPELINES = {
    "mgx": {
        "id": "mgx",
        "label": "MGX",
        "direction": "mgx",
        "defaultLines": ("DX", "DD"),
        "statuses": [(key, direction_io.MGX_STATUS[key]) for key in MGX_FLOW],
    },
    "playables": {
        "id": "playables",
        "label": "Playables",
        "direction": "playables",
        "defaultLines": ("DX", "DD", "DS", "DM"),
        "statuses": [
            (key, direction_io.PLAY_STATUS[key]) for key in direction_io.PLAY_OPS_STATUSES
        ],
    },
    "playtika": {
        "id": "playtika",
        "label": "Playtika MGX",
        "direction": "mgx",
        "defaultLines": ("SGH", "JPT"),
        "statuses": [
            (key, direction_io.PLAYTIKA_STATUS[key]) for key in direction_io.PLAYTIKA_OPS_STATUSES
        ],
    },
}
_MONEY = ("month_end", "prepaid_hours", "quote_po")
_SLUG = re.compile(r"[^a-z0-9]+")
# Keys the clickable sample is allowed to show. Rates, pins, payroll, and Drive URLs stay off it.
_SAMPLE_DROP = {
    "drive",
    "rates",
    "pin",
    "login",
    "aliases",
    "bank",
    "bankCard",
    "iban",
    "taxId",
    "rateUsd",
    "legalName",
    "phone",
    "email",
    "payOrder",
}


def _hours(task: dict) -> float:
    return _num(task.get("hours"))


def _num(value) -> float:
    try:
        return round(float(value or 0), 2)
    except (TypeError, ValueError):
        return 0.0


def _deadline(task: dict) -> str:
    raw = str(task.get("deadline") or "").strip()
    if len(raw) >= 10 and raw[4] == "-" and raw[7] == "-":
        return raw[:10]
    return ""


def _people(db: dict) -> dict:
    """id → name and role. Payroll and contact fields stay out of the model."""
    out: dict[str, dict] = {}
    for row in db.get("people") or []:
        if not isinstance(row, dict):
            continue
        pid = str(row.get("id") or "").strip()
        if not pid:
            continue
        out[pid] = {
            "name": str(row.get("name") or "").strip(),
            "role": str(row.get("role") or ""),
        }
    return out


def project_fields(cabinet_id: str) -> list[dict]:
    """Declared columns for one cabinet. Empty cards still have the columns."""
    cid = str(cabinet_id or "")
    return [
        {
            "kind": "field",
            "id": f"{cid}:{key}",
            "key": key,
            "cabinetId": cid,
            "label": label,
            "type": kind,
            "declared": True,
        }
        for key, label, kind in FIELD_DEFS
    ]


def _seat(
    slot: str,
    person_id: str,
    hours: float,
    people: dict,
    length_hours: list | None = None,
) -> dict:
    person = people.get(person_id) or {}
    missing = person_id not in people
    role = str(person.get("role") or "")
    out = {
        "personId": person_id,
        "name": str(person.get("name") or ""),
        "role": role,
        "seat": slot,
        "seatLabel": _ROLE_LABEL.get(role) or _SEAT_LABEL.get(slot) or slot,
        "hours": hours,
        "missing": missing,
    }
    # Only attach real length rows — empty [] is omit so sync does not clear typed totals.
    if length_hours:
        out["lengthHours"] = list(length_hours)
    return out


def project_who(task: dict, people: dict | None = None) -> list[dict]:
    """People already sitting on the card: lead, DEV, MD, help, then DEV help.

    Length breakdown rides on the seat when present. programmerHelp stays its own
    seat (devHelp) so sync does not fold DEV helpers into MD help or double-count.
    """
    import excel_io

    people = people or {}
    seats: list[dict] = []
    seen: set[str] = set()
    help_rows: list[tuple[str, float, list]] = []
    help_hours = 0.0
    for row in task.get("help") or []:
        if not isinstance(row, dict):
            continue
        pid = str(row.get("id") or "").strip()
        if not pid:
            continue
        lengths = excel_io.normalize_length_rows(row.get("lengthHours"))
        hours = excel_io.person_hours_from_lengths(row.get("hours"), lengths)
        help_hours += hours
        help_rows.append((pid, hours, lengths))
    dev_help_rows: list[tuple[str, float]] = []
    for row in task.get("programmerHelp") or []:
        if not isinstance(row, dict):
            continue
        pid = str(row.get("id") or "").strip()
        if not pid:
            continue
        dev_help_rows.append((pid, _num(row.get("hours"))))

    def add(slot: str, person_id: str, hours: float, length_hours: list | None = None) -> None:
        person_id = str(person_id or "").strip()
        if not person_id or person_id in seen:
            return
        seen.add(person_id)
        seats.append(_seat(slot, person_id, hours, people, length_hours))

    assignee = str(task.get("assigneeId") or "").strip()
    lead_lengths = excel_io.normalize_length_rows(task.get("lengthHours"))
    raw_assignee_hours = task.get("assigneeHours")
    if raw_assignee_hours not in (None, ""):
        assignee_hours = excel_io.person_hours_from_lengths(raw_assignee_hours, lead_lengths)
    else:
        assignee_hours = round(max(0.0, _hours(task) - help_hours), 2)
        if lead_lengths:
            assignee_hours = excel_io.length_rows_total(lead_lengths)
    if assignee:
        add("assignee", assignee, assignee_hours, lead_lengths or None)
    programmer = str(task.get("programmerId") or "").strip()
    if programmer:
        add("dev", programmer, _num(task.get("programmerHours")))
    motion = str(task.get("motionId") or "").strip()
    if motion:
        add("md", motion, _num(task.get("motionHours")))
    for pid, hours, lengths in help_rows:
        add("help", pid, hours, lengths or None)
    for pid, hours in dev_help_rows:
        add("devHelp", pid, hours)
    return seats


def project_updates(task: dict) -> list[dict]:
    """Activity lines already on the card, newest first. Ids keep the source index."""
    tid = str(task.get("id") or "")
    rows: list[dict] = []
    for index, row in enumerate(task.get("activity") or []):
        if not isinstance(row, dict):
            continue
        text = str(row.get("text") or "").strip()
        at = str(row.get("at") or "").strip()
        if not text and not at:
            continue
        rows.append(
            {
                "kind": "update",
                "id": f"{tid}:{index}",
                "orderId": tid,
                "at": at,
                "text": text,
            }
        )
    rows.sort(key=lambda item: item["at"], reverse=True)
    return rows


def project_values(task: dict, people: dict | None = None) -> dict:
    # Playtika billed hours = people (lead + help); empty lengthHours never overrides typed total.
    import excel_io

    hours = _hours(task)
    if client_io.is_playtika(task) and not direction_io.is_playables(task):
        hours = excel_io.client_hours(task)
    return {
        "hours": hours,
        "deadline": _deadline(task),
        "who": project_who(task, people),
    }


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


def conveyor_flow(cabinet_id: str, direction: str, pipeline: str = "") -> list[tuple[str, str]]:
    """Status columns for one direction, in pipeline order."""
    pipe = str(pipeline or "").strip().lower()
    if pipe in PIPELINES:
        return list(PIPELINES[pipe]["statuses"])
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


def slug_id(label: str) -> str:
    raw = _SLUG.sub("-", str(label or "").strip().lower()).strip("-")
    return raw[:40] or "cabinet"


def _line_list(raw) -> list[str]:
    if isinstance(raw, str):
        parts = re.split(r"[\s,;/|]+", raw)
    elif isinstance(raw, (list, tuple)):
        parts = list(raw)
    else:
        parts = []
    out: list[str] = []
    seen: set[str] = set()
    for part in parts:
        line = str(part or "").strip().upper()
        if not line or line in seen:
            continue
        seen.add(line)
        out.append(line[:12])
    return out


def normalize_blueprint(raw: dict | None = None) -> dict:
    """Turn a draft form into a stable cabinet blueprint. Does not write the db."""
    raw = raw or {}
    pipeline = str(raw.get("pipeline") or "mgx").strip().lower()
    if pipeline not in PIPELINES:
        pipeline = "mgx"
    pipe = PIPELINES[pipeline]
    direction = str(pipe["direction"])
    label = str(raw.get("label") or "").strip() or "Новий кабінет"
    cid = slug_id(str(raw.get("id") or label))
    if cid in client_io.CLIENTS:
        cid = f"draft-{cid}"
    lines = _line_list(raw.get("lines")) or list(pipe["defaultLines"])
    money = str(raw.get("money") or "month_end").strip()
    if money not in _MONEY:
        money = "month_end"
    return {
        "id": cid,
        "label": label,
        "pipeline": pipeline,
        "directions": [direction],
        "lines": {direction: lines},
        "lineDefault": {direction: lines[0]},
        "money": money,
        "draft": True,
        "builtin": False,
    }


def project_blueprint_cabinet(blueprint: dict) -> dict:
    """Draft cabinet row. Same shape as a live cabinet, without rates or Drive."""
    bp = normalize_blueprint(blueprint)
    direction = bp["directions"][0]
    return {
        "kind": "cabinet",
        "id": bp["id"],
        "label": bp["label"],
        "archived": False,
        "builtin": False,
        "draft": True,
        "pipeline": bp["pipeline"],
        "money": bp["money"],
        "directions": list(bp["directions"]),
        "lines": {str(k): list(v) for k, v in bp["lines"].items()},
        "lineDefault": {str(k): str(v) for k, v in bp["lineDefault"].items()},
        "excelKind": "hours",
        "drive": {"root": "", "docs": "", "calc": "", "lines": {}, "mode": "draft"},
        "layers": {layer: "draft" for layer in LAYERS},
        "boardLabel": {direction: f"{bp['label'].upper()} {PIPELINES[bp['pipeline']]['label']}"},
    }


def project_conveyor(cabinet: dict, orders: list[dict]) -> list[dict]:
    """One column per pipeline status. Empty columns stay, so the board is visible."""
    cid = str(cabinet.get("id") or "")
    pipeline = str(cabinet.get("pipeline") or "")
    directions = [str(d) for d in (cabinet.get("directions") or []) if str(d)]
    for order in orders:
        direction = str(order.get("direction") or "")
        if direction and direction not in directions:
            directions.append(direction)
    columns: list[dict] = []
    seen: set[str] = set()
    for direction in directions:
        for status, label in conveyor_flow(cid, direction, pipeline):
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


def draft_order(cabinet: dict, raw: dict | None = None) -> dict:
    """One order for a draft board. Lives only in the draft, never in db.json."""
    raw = raw or {}
    cid = str(cabinet.get("id") or "")
    direction = str((cabinet.get("directions") or ["mgx"])[0])
    defaults = (cabinet.get("lineDefault") or {}).get(direction) or ""
    lines = (cabinet.get("lines") or {}).get(direction) or []
    line = str(raw.get("line") or defaults or (lines[0] if lines else "DD")).strip().upper() or "DD"
    status = str(raw.get("status") or "new").strip() or "new"
    labels = {key: label for key, label in conveyor_flow(cid, direction, str(cabinet.get("pipeline") or ""))}
    if status not in labels:
        status = next(iter(labels), "new")
    name = str(raw.get("name") or "").strip() or "New project"
    hours = _num(raw.get("hours"))
    deadline = _deadline({"deadline": raw.get("deadline")})
    month = str(raw.get("month") or datetime.now(timezone.utc).strftime("%Y-%m")).strip()
    oid = str(raw.get("id") or f"draft-{cid}-{int(datetime.now(timezone.utc).timestamp())}")
    who_name = str(raw.get("who") or "").strip()
    who = []
    if who_name:
        who.append(
            {
                "personId": "draft-who",
                "name": who_name,
                "role": "",
                "seat": "assignee",
                "seatLabel": "Веде",
                "hours": hours,
            }
        )
    now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    return {
        "kind": "order",
        "id": oid,
        "taskId": oid,
        "cabinetId": cid,
        "placeId": place_id(cid, direction, line),
        "conveyorId": conveyor_id(cid, direction, status),
        "name": name,
        "month": month,
        "direction": direction,
        "line": line,
        "status": status,
        "statusLabel": labels.get(status) or status,
        "hours": hours,
        "urgent": bool(raw.get("urgent")),
        "values": {"hours": hours, "deadline": deadline, "who": who},
        "updates": [
            {
                "kind": "update",
                "id": f"{oid}:0",
                "orderId": oid,
                "at": str(raw.get("at") or now),
                "text": str(raw.get("note") or "Created in the constructor draft"),
            }
        ],
    }


def sync_task(db: dict, task: dict) -> dict:
    """Project a live card through the constructor and write those fields back.

    Other task keys stay. Does not save the db. Safe to call on the mirror
    before a future thin transfer into the live desk UI path.
    """
    if not isinstance(task, dict):
        raise ValueError("task required")
    client_io.load_cabinets(db)
    cid = client_io.of_task(task)
    order = project_order(task, cid, _people(db))
    return apply_order_to_task(task, order)


def sync_db_tasks(db: dict) -> int:
    """Run sync_task on every task. Returns how many cards were walked."""
    n = 0
    for task in db.get("tasks") or []:
        if isinstance(task, dict):
            sync_task(db, task)
            n += 1
    return n


def sync_cabinet_orders(db: dict, cabinet_id: str) -> int:
    """Walk every order in one cabinet through sync_task. Returns how many."""
    client_io.load_cabinets(db)
    cid = str(cabinet_id or "").strip().lower()
    if not cid:
        return 0
    n = 0
    for task in db.get("tasks") or []:
        if not isinstance(task, dict):
            continue
        raw = str(task.get("clientId") or "").strip().lower()
        if raw != cid and client_io.of_task(task) != cid:
            continue
        sync_task(db, task)
        n += 1
    return n


def save_cabinet(db: dict, payload: dict | None = None) -> dict:
    """Persist a cabinet via client_io, then return the constructor projection.

    Places and conveyors rebuild on the next view() from the saved lines /
    directions. Does not save the db file — caller does.
    """
    row = client_io.save_cabinet(db, payload)
    return project_cabinet(row)


def archive_cabinet(db: dict, cabinet_id: str, archived: bool = True) -> dict:
    """Archive or restore a cabinet, then return the constructor projection."""
    row = client_io.set_cabinet_archived(db, cabinet_id, archived)
    return project_cabinet(row)


def apply_order_to_task(task: dict, order: dict) -> dict:
    """Write constructor fields back onto a live task. Other keys stay put.

    Used so the new construction can feed the same card the desk already shows:
    name, line, status, hours, deadline, assignee, activity. Does not save the db.

    Adaptive seats: `who` is the source of truth. Missing assignee/dev/md rows
    clear those task fields so a removed person does not stick on the card.

    Length rows and programmerHelp ride on seats. Absent lengthHours on a seat
    leaves the live breakdown alone (empty [] means clear). DEV helpers stay on
    programmerHelp via seat=devHelp — never folded into help.
    """
    import excel_io

    if not isinstance(task, dict) or not isinstance(order, dict):
        raise ValueError("task and order required")
    if str(task.get("id") or "") and str(order.get("id") or "") and str(task.get("id")) != str(order.get("id")):
        raise ValueError("order id must match task id")
    values = order.get("values") or {}
    task["name"] = str(order.get("name") or task.get("name") or "")
    task["line"] = str(order.get("line") or task.get("line") or "")
    task["studioStatus"] = str(order.get("status") or task.get("studioStatus") or "new")
    if order.get("statusLabel"):
        task["mondayStatus"] = str(order.get("statusLabel"))
    task["hours"] = _num(values.get("hours", order.get("hours")))
    # Projection only keeps ISO deadlines. Never wipe a live non-ISO value (e.g. "soon").
    projected_deadline = str(values.get("deadline") or "")
    if projected_deadline:
        task["deadline"] = projected_deadline
    else:
        old_deadline = str(task.get("deadline") or "").strip()
        if not old_deadline or _deadline({"deadline": old_deadline}):
            task["deadline"] = projected_deadline
    if "month" in order and order.get("month") is not None:
        task["month"] = str(order.get("month") or "")
    if "urgent" in order:
        task["urgent"] = bool(order.get("urgent"))
    who = [row for row in (values.get("who") or []) if isinstance(row, dict)]
    # Drop seats that point at people already gone from the crew map.
    who = [row for row in who if not row.get("missing")]
    lead = next((row for row in who if row.get("seat") == "assignee"), None)
    if lead is None and who:
        # Lab drafts may omit seat tags; never promote DEV/MD/help into lead.
        seats = {str(row.get("seat") or "").strip() for row in who}
        if not any(seats):
            lead = who[0]
    if lead is not None:
        task["assigneeId"] = str(lead.get("personId") or "")
        task["assigneeHours"] = _num(lead.get("hours"))
        if "lengthHours" in lead:
            lengths = excel_io.normalize_length_rows(lead.get("lengthHours"))
            task["lengthHours"] = lengths
            if lengths:
                task["assigneeHours"] = excel_io.length_rows_total(lengths)
    else:
        task["assigneeId"] = ""
        task["assigneeHours"] = 0
    help_rows = []
    prog_help = []
    has_dev = False
    has_md = False
    has_dev_help_seat = False
    for row in who:
        if lead is not None and row is lead:
            continue
        seat = str(row.get("seat") or "")
        pid = str(row.get("personId") or "").strip()
        if not pid:
            continue
        if seat == "dev":
            has_dev = True
            task["programmerId"] = pid
            task["programmerHours"] = _num(row.get("hours"))
            continue
        if seat == "md":
            has_md = True
            task["motionId"] = pid
            task["motionHours"] = _num(row.get("hours"))
            continue
        if seat == "devHelp":
            has_dev_help_seat = True
            prog_help.append({"id": pid, "hours": _num(row.get("hours"))})
            continue
        item = {"id": pid, "hours": _num(row.get("hours"))}
        if "lengthHours" in row:
            lengths = excel_io.normalize_length_rows(row.get("lengthHours"))
            if lengths:
                item["lengthHours"] = lengths
                item["hours"] = excel_io.length_rows_total(lengths)
        elif isinstance(task.get("help"), list):
            # Seat omitted lengths — keep live help breakdown for this person.
            prev = next(
                (
                    h
                    for h in task.get("help") or []
                    if isinstance(h, dict) and str(h.get("id") or "") == pid
                ),
                None,
            )
            prev_lengths = excel_io.normalize_length_rows((prev or {}).get("lengthHours"))
            if prev_lengths:
                item["lengthHours"] = prev_lengths
                item["hours"] = excel_io.length_rows_total(prev_lengths)
        help_rows.append(item)
    task["help"] = help_rows
    # Only touch programmerHelp when the card already had it, who carries DEV help,
    # or this is a Playables card — do not invent the key on plain MGX/Playtika.
    if has_dev_help_seat or "programmerHelp" in task or direction_io.is_playables(task):
        task["programmerHelp"] = prog_help
    if not has_dev:
        task["programmerId"] = ""
        task["programmerHours"] = 0
    if not has_md:
        task["motionId"] = ""
        task["motionHours"] = 0
    activity = []
    for row in order.get("updates") or []:
        if not isinstance(row, dict):
            continue
        text = str(row.get("text") or "").strip()
        at = str(row.get("at") or "").strip()
        if not text and not at:
            continue
        activity.append({"at": at, "text": text})
    # Keep chronological order as stored on the card (oldest first).
    activity.sort(key=lambda item: item.get("at") or "")
    task["activity"] = activity
    return task


def patch_draft_order(cabinet: dict, order: dict, raw: dict | None = None) -> dict:
    """Change a draft card. Appends one update line. Does not write db.json."""
    raw = raw or {}
    cid = str(cabinet.get("id") or "")
    direction = str(order.get("direction") or (cabinet.get("directions") or ["mgx"])[0])
    labels = {key: label for key, label in conveyor_flow(cid, direction, str(cabinet.get("pipeline") or ""))}
    before = {
        "name": order.get("name"),
        "line": order.get("line"),
        "status": order.get("status"),
        "hours": order.get("hours"),
        "deadline": (order.get("values") or {}).get("deadline"),
        "who": ((order.get("values") or {}).get("who") or [{}])[0].get("name") if (order.get("values") or {}).get("who") else "",
    }
    if "name" in raw:
        order["name"] = str(raw.get("name") or "").strip() or order["name"]
    if "line" in raw:
        line = str(raw.get("line") or "").strip().upper() or order.get("line") or "DD"
        order["line"] = line
        order["placeId"] = place_id(cid, direction, line)
    if "status" in raw:
        status = str(raw.get("status") or "").strip() or order.get("status") or "new"
        if status not in labels:
            status = order.get("status") or next(iter(labels), "new")
        order["status"] = status
        order["statusLabel"] = labels.get(status) or status
        order["conveyorId"] = conveyor_id(cid, direction, status)
    if "hours" in raw:
        hours = _num(raw.get("hours"))
        order["hours"] = hours
        values = dict(order.get("values") or {})
        values["hours"] = hours
        who = list(values.get("who") or [])
        if who:
            who[0] = dict(who[0])
            who[0]["hours"] = hours
            values["who"] = who
        order["values"] = values
    if "deadline" in raw:
        values = dict(order.get("values") or {})
        values["deadline"] = _deadline({"deadline": raw.get("deadline")})
        order["values"] = values
    if "who" in raw:
        values = dict(order.get("values") or {})
        name = str(raw.get("who") or "").strip()
        hours = float(values.get("hours") or order.get("hours") or 0)
        values["who"] = (
            [
                {
                    "personId": "draft-who",
                    "name": name,
                    "role": "",
                    "seat": "assignee",
                    "seatLabel": "Веде",
                    "hours": hours,
                }
            ]
            if name
            else []
        )
        order["values"] = values
    after = {
        "name": order.get("name"),
        "line": order.get("line"),
        "status": order.get("status"),
        "hours": order.get("hours"),
        "deadline": (order.get("values") or {}).get("deadline"),
        "who": ((order.get("values") or {}).get("who") or [{}])[0].get("name") if (order.get("values") or {}).get("who") else "",
    }
    changed = [key for key in before if before[key] != after[key]]
    if changed:
        bits = []
        for key in changed:
            bits.append(f"{key}: {before[key] or '—'} → {after[key] or '—'}")
        order.setdefault("updates", []).insert(
            0,
            {
                "kind": "update",
                "id": f"{order.get('id')}:{len(order.get('updates') or [])}",
                "orderId": str(order.get("id") or ""),
                "at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
                "text": "Updated " + "; ".join(bits),
            },
        )
    return order


def view_blueprint(blueprint: dict, orders: list[dict] | None = None) -> dict:
    """Empty or draft-filled board for a blueprint. Does not write the db."""
    cabinet = project_blueprint_cabinet(blueprint)
    rows = list(orders or [])
    places = project_places(cabinet, rows)
    conveyors = project_conveyor(cabinet, rows)
    fields = project_fields(cabinet["id"])
    updates = [row for order in rows for row in order.get("updates") or []]
    return {
        "ok": True,
        "track": "constructor",
        "draft": True,
        "layers": list(LAYERS),
        "built": list(BUILT),
        "reserved": list(RESERVED),
        "cabinetIds": [cabinet["id"]],
        "cabinets": [cabinet],
        "cabinet": cabinet,
        "orders": rows,
        "places": places,
        "conveyors": conveyors,
        "fields": fields,
        "updates": updates,
        "counts": _counts(rows),
    }


DRAFT_PACK_KIND = "lg-constructor-draft"
DRAFT_PACK_VERSION = 1


def export_draft(board: dict) -> dict:
    """Pack one draft board for a file. Sample/live boards are refused."""
    cabinet = (board or {}).get("cabinet") or {}
    if not board or not cabinet.get("draft"):
        raise ValueError("only draft cabinets export")
    packed = scrub_sample(board)
    return {
        "kind": DRAFT_PACK_KIND,
        "version": DRAFT_PACK_VERSION,
        "exportedAt": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "board": packed,
    }


def import_draft(raw: dict, *, used_ids: set[str] | None = None) -> dict:
    """Restore a draft pack into a board. Clashes get a new draft id."""
    if not isinstance(raw, dict) or raw.get("kind") != DRAFT_PACK_KIND:
        raise ValueError("not a constructor draft file")
    board = raw.get("board")
    if not isinstance(board, dict) or not isinstance(board.get("cabinet"), dict):
        raise ValueError("draft file has no board")
    board = scrub_sample(board)
    cabinet = board["cabinet"]
    cabinet["draft"] = True
    cabinet["builtin"] = False
    old_id = str(cabinet.get("id") or "cabinet")
    used = set(used_ids or ())
    used.update(client_io.CLIENTS)
    new_id = old_id
    if new_id in used or new_id in client_io.CLIENTS:
        new_id = f"draft-{slug_id(cabinet.get('label') or old_id)}-{int(datetime.now(timezone.utc).timestamp())}"
    if new_id != old_id:
        text = json.dumps(board).replace(old_id, new_id)
        board = json.loads(text)
        board["cabinet"]["id"] = new_id
        board["cabinet"]["draft"] = True
        board["cabinet"]["builtin"] = False
    board["draft"] = True
    board["cabinetIds"] = [board["cabinet"]["id"]]
    board["cabinets"] = [board["cabinet"]]
    board["ok"] = True
    board["track"] = "constructor"
    return board


def templates() -> list[dict]:
    """Pipeline recipes the click page can clone into a draft."""
    out = []
    for pipe in PIPELINES.values():
        board = view_blueprint(
            {
                "id": f"template-{pipe['id']}",
                "label": pipe["label"],
                "pipeline": pipe["id"],
                "lines": list(pipe["defaultLines"]),
            }
        )
        out.append(
            {
                "id": pipe["id"],
                "label": pipe["label"],
                "direction": pipe["direction"],
                "defaultLines": list(pipe["defaultLines"]),
                "statuses": [{"status": key, "label": label} for key, label in pipe["statuses"]],
                "board": scrub_sample(board),
            }
        )
    return out


def project_order(task: dict, cabinet_id: str, people: dict | None = None) -> dict:
    """One card, read as an order."""
    status = str(task.get("studioStatus") or "new")
    direction = direction_io.of_task(task)
    line = client_io.line_of(task)
    values = project_values(task, people)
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
        # Same hour rule as project_values / Finance (Playtika people hours).
        "hours": float(values.get("hours") or 0),
        "urgent": bool(task.get("urgent")),
        "values": values,
        "updates": project_updates(task),
    }


def project_orders(db: dict, cabinet_id: str, month: str = "") -> list[dict]:
    """Tasks whose client is this cabinet. Unknown ids return nothing (not SuperPlay)."""
    client_io.load_cabinets(db)
    want = str(cabinet_id or "").strip().lower()
    if want not in client_io.known_ids():
        return []
    want_month = str(month or "").strip()
    people = _people(db)
    out: list[dict] = []
    for task in db.get("tasks") or []:
        if not isinstance(task, dict):
            continue
        if client_io.of_task(task) != want:
            continue
        if want_month and str(task.get("month") or "") != want_month:
            continue
        out.append(project_order(task, want, people))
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


def integrity(
    db: dict,
    *,
    cabinet: dict | None = None,
    orders: list[dict] | None = None,
    places: list[dict] | None = None,
    conveyors: list[dict] | None = None,
) -> dict:
    """Relationship health for the constructor graph.

    Adaptive to add/remove at every layer: reports orphan orders (unknown
    cabinet), missing people on seats, and undeclared places/conveyors that
    still appear because live cards point at them.
    """
    client_io.load_cabinets(db)
    known = set(client_io.known_ids())
    people = _people(db)
    orphan_orders: list[dict] = []
    missing_people: list[dict] = []
    seen_missing: set[tuple[str, str]] = set()
    all_tasks = [t for t in (db.get("tasks") or []) if isinstance(t, dict)]

    scope_tasks = []
    if orders is not None:
        by_id = {str(t.get("id") or ""): t for t in all_tasks}
        for order in orders:
            tid = str(order.get("id") or "")
            task = by_id.get(tid)
            if task is not None:
                scope_tasks.append(task)
    else:
        scope_tasks = list(all_tasks)

    # Whole-layer: deleted cabinets stay visible as orphans even when the
    # current cabinet view only scopes to its own orders.
    for task in all_tasks:
        tid = str(task.get("id") or "")
        raw_cid = str(task.get("clientId") or "").strip().lower()
        # Raw cabinet id wins: of_task remaps unknowns to a live default.
        if raw_cid and raw_cid not in known:
            orphan_orders.append(
                {"orderId": tid, "cabinetId": raw_cid, "reason": "unknown cabinet"}
            )

    for task in scope_tasks:
        tid = str(task.get("id") or "")
        for seat in project_who(task, people):
            if not seat.get("missing"):
                continue
            key = (tid, str(seat.get("personId") or ""))
            if key in seen_missing:
                continue
            seen_missing.add(key)
            missing_people.append(
                {
                    "orderId": tid,
                    "personId": seat.get("personId") or "",
                    "seat": seat.get("seat") or "",
                }
            )

    place_rows = places if places is not None else []
    conv_rows = conveyors if conveyors is not None else []
    if cabinet is not None and places is None:
        place_rows = project_places(cabinet, orders or [])
    if cabinet is not None and conveyors is None:
        conv_rows = project_conveyor(cabinet, orders or [])

    undeclared_places = [row["id"] for row in place_rows if isinstance(row, dict) and not row.get("declared")]
    undeclared_conveyors = [row["id"] for row in conv_rows if isinstance(row, dict) and not row.get("declared")]

    return {
        "adaptive": True,
        "ok": not orphan_orders and not missing_people,
        "orphanOrders": orphan_orders,
        "missingPeople": missing_people,
        "undeclaredPlaces": undeclared_places,
        "undeclaredConveyors": undeclared_conveyors,
        "counts": {
            "orphanOrders": len(orphan_orders),
            "missingPeople": len(missing_people),
            "undeclaredPlaces": len(undeclared_places),
            "undeclaredConveyors": len(undeclared_conveyors),
            "people": len(people),
            "cabinets": len(known),
        },
    }


def view(db: dict, cabinet_id: str = "", month: str = "") -> dict:
    """Read model for GET /api/constructor. Does not write the db."""
    rows = cabinets(db)
    ids = [row["id"] for row in rows]
    want = str(cabinet_id or "").strip().lower()
    if not want:
        health = integrity(db)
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
            "fields": [],
            "updates": [],
            "counts": _counts([]),
            "integrity": health,
        }
    picked = next((row for row in rows if row["id"] == want), None)
    if picked is None:
        return {
            "ok": False,
            "error": "unknown cabinet",
            "track": "constructor",
            "cabinetIds": ids,
            "integrity": integrity(db),
        }
    orders = project_orders(db, want, month)
    places = project_places(picked, orders)
    conveyors = project_conveyor(picked, orders)
    fields = project_fields(want)
    updates = [row for order in orders for row in order.get("updates") or []]
    health = integrity(db, cabinet=picked, orders=orders, places=places, conveyors=conveyors)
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
        "fields": fields,
        "updates": updates,
        "counts": _counts(orders),
        "integrity": health,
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
        "templates": templates(),
    }
