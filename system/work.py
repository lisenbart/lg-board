"""SYSTEM · Work — tasks, statuses, who, hours on the card.

This is what the Pipeline UI edits. Client owns *which* boards exist;
Employees owns *who* can sit; Work owns the cards themselves.

Does not own: client terms (Client), person bank/FOP (Employees),
invoices/payouts totals (Finance).
"""

from __future__ import annotations

import client_io
import direction_io
import finance_io
import playables_io

# --- direction / board constants -----------------------------------------

MGX = direction_io.MGX
PLAYABLES = direction_io.PLAYABLES
DEPT = direction_io.DEPT
DIRECTIONS = direction_io.DIRECTIONS
PLAYTIKA_OPS_STATUSES = direction_io.PLAYTIKA_OPS_STATUSES
PLAY_OPS_STATUSES = direction_io.PLAY_OPS_STATUSES
MGX_OPS_STATUSES = direction_io.MGX_OPS_STATUSES
MGX_STATUS = direction_io.MGX_STATUS
MGX_STATUS_BY_ROLE = direction_io.MGX_STATUS_BY_ROLE
STATUS_BY_ROLE = direction_io.STATUS_BY_ROLE
PLAY_STATUS = direction_io.PLAY_STATUS
PLAYTIKA_STATUS = direction_io.PLAYTIKA_STATUS
PLAY_STATUS_BY_ROLE = direction_io.PLAY_STATUS_BY_ROLE
PLAY_CREW = direction_io.PLAY_CREW
HANDOFF_NOTIFY = direction_io.HANDOFF_NOTIFY

# --- task identity / routing ---------------------------------------------

of_task_client = client_io.of_task
of_task_direction = direction_io.of_task
# direction_io-compatible alias (constructor / adapters call of_task for direction)
of_task = of_task_direction
of_name = direction_io.of_name
line_of = client_io.line_of
line_from_name = direction_io.line_from_name
norm_dir = direction_io.norm_dir
board_label = direction_io.board_label
pack_direction = direction_io.pack_direction
is_playables = direction_io.is_playables
is_mgx = direction_io.is_mgx
tasks_for_client = client_io.tasks_for

# --- hours on the card ---------------------------------------------------

hours_of = finance_io.hours_of

# --- status / pipeline ---------------------------------------------------

studio_status_label = direction_io.studio_status_label
studio_monday_label = direction_io.studio_monday_label
playable_norm_status = direction_io.playable_norm_status
playable_status_receipt_label = direction_io.playable_status_receipt_label
playable_can_set = direction_io.playable_can_set
playable_next_statuses = direction_io.playable_next_statuses
playable_handoff_status = direction_io.playable_handoff_status
playable_turn_role = direction_io.playable_turn_role
touch_playable_html = direction_io.touch_playable_html
touch_link_stamps = direction_io.touch_link_stamps
comment_loop_key = direction_io.comment_loop_key
apply_client_note_bounce = direction_io.apply_client_note_bounce
undo_client_note_bounce = direction_io.undo_client_note_bounce
clear_playable_both_fix = direction_io.clear_playable_both_fix
clear_playable_sequence_ready = direction_io.clear_playable_sequence_ready
mark_playable_sequence_ready = direction_io.mark_playable_sequence_ready

# --- seats / open parts --------------------------------------------------

on_playable_seat = direction_io.on_playable_seat
playable_has_ad = direction_io.playable_has_ad
playable_part_open = direction_io.playable_part_open
task_part_open = direction_io.task_part_open
playable_crew_ids = direction_io.playable_crew_ids
playable_work_ids = direction_io.playable_work_ids
playable_may_assign_dev = direction_io.playable_may_assign_dev
playable_in_html = direction_io.playable_in_html
playable_md_pending = direction_io.playable_md_pending
playable_dev_delivered = direction_io.playable_dev_delivered
playable_motion_id = direction_io.playable_motion_id
playable_sfx_work = direction_io.playable_sfx_work
playable_sfx_actor = direction_io.playable_sfx_actor
_status_before = direction_io._status_before

# SuperPlay Playables sound pass — SoT for desk + front prompt (.cursor/prompts/front-work-pipeline.md).
PLAYABLE_SFX = {
    "client": "superplay",
    "keys": {"park": "sfx", "wipFrom": "sfx", "ready": "sfxin"},
    "labels": {"sfx": "Add SFX", "wip": "WIP · SFX", "sfxin": "SFX in"},
    "setBy": {"sfx": ["manager", "finance"], "sfxin": ["art_director", "manager", "finance"]},
    "actors": {
        "sfx": "lead AD (assigneeId) or AD help[] — Anna often help for sound",
        "sfxin": "same AD actors; pings seated DEV",
    },
    "soundsFolder": True,
    "adPastesHtml": False,
    "slotomania": False,
}

# --- playable links / sequence -------------------------------------------

playable_storyboard_url = direction_io.playable_storyboard_url
playable_html_url = direction_io.playable_html_url
playable_art_url = direction_io.playable_art_url
playable_sequence_url = direction_io.playable_sequence_url
playable_sequence_ready = direction_io.playable_sequence_ready

# --- repairs / ensure ----------------------------------------------------

repair_task_lines = direction_io.repair_task_lines
repair_task_departments = direction_io.repair_task_departments

# --- playables workbook mirror (Work disk helper, not SoT) ---------------

playables = playables_io
XLSX_PATH = playables_io.XLSX_PATH
parse_workbook = playables_io.parse_workbook
apply_to_db = playables_io.apply_to_db
normalize_playable_seats = playables_io.normalize_playable_seats
attach_studio_buffers = playables_io.attach_studio_buffers
attach_studio_buffer = playables_io.attach_studio_buffer
write_playables_month = playables_io.write_month
rewrite_existing_name = playables_io.rewrite_existing_name
ad_id = playables_io.ad_id


def month_tasks(
    db: dict | None,
    month: str = "",
    *,
    client_id: str = "",
    direction: str = "",
) -> list[dict]:
    """SYSTEM · Work SoT read: tasks for a month, optionally filtered by client/dir.

    Direction filter reuses direction_io.month_tasks (one list path, no parallel copy).
    """
    db = db if isinstance(db, dict) else {"tasks": []}
    ym = str(month or (db.get("meta") or {}).get("month") or "").strip()
    want_client = str(client_id or "").strip().lower()
    rows = direction_io.month_tasks(db, ym, direction if direction else None)
    if not want_client:
        return list(rows)
    return [t for t in rows if isinstance(t, dict) and of_task_client(t) == want_client]


def task_crew_ids(task: dict | None) -> set[str]:
    """Who sits on a Work card (assignee / help / playable seats)."""
    t = task if isinstance(task, dict) else {}
    ids: set[str] = set()
    for key in ("assigneeId", "artistId", "motionId", "programmerId"):
        pid = str(t.get(key) or "").strip()
        if pid:
            ids.add(pid)
    for row in t.get("help") or []:
        if isinstance(row, dict):
            pid = str(row.get("id") or "").strip()
            if pid:
                ids.add(pid)
        elif row:
            ids.add(str(row).strip())
    return {x for x in ids if x}


def lead_can_see_task(person: dict | None, task: dict | None, db: dict | None = None) -> bool:
    """Team Lead visibility.

    Once meta.crewOn is set, each client board is its own crew (lead + members).
    Before that, person.leadTeam / leadScopes apply, and both empty means see
    everything so current seats do not go blank.
    """
    if isinstance(db, dict):
        from system import crew as sys_crew

        meta = db.get("meta") if isinstance(db.get("meta"), dict) else {}
        if sys_crew.crew_on(meta):
            return sys_crew.lead_sees(person, task, meta)
    from system import employees as sys_employees

    team = set(sys_employees.lead_team(person))
    scopes = sys_employees.lead_scopes(person)
    if not team and not scopes:
        return True
    t = task if isinstance(task, dict) else {}
    cid = of_task_client(t)
    direction = of_task_direction(t)
    on_board = True
    if scopes:
        on_board = any(s.get("clientId") == cid and s.get("direction") == direction for s in scopes)
        if not on_board:
            return False
    crew = task_crew_ids(t)
    if not team:
        return True
    if not crew:
        return True
    return bool(crew & team)


def tasks_for_lead(db: dict | None, person: dict | None, month: str = "") -> list[dict]:
    return [t for t in month_tasks(db, month) if lead_can_see_task(person, t, db)]


def finance_tasks(db: dict | None, month: str = "") -> list[dict]:
    """SuperPlay Work cards that feed Finance.snapshot (SL/PT have own lanes)."""
    import excel_io

    ym = str(month or (db or {}).get("meta", {}).get("month") or "").strip()
    return list(excel_io.tasks_for_finance(db if isinstance(db, dict) else {}, ym))


def task_card(task: dict | None) -> dict:
    """Compact Work card projection (status / who / hours) for APIs."""
    t = task if isinstance(task, dict) else {}
    playable = is_playables(t)
    st = playable_norm_status(t.get("studioStatus")) if playable else str(t.get("studioStatus") or "")
    return {
        "id": str(t.get("id") or ""),
        "name": str(t.get("name") or ""),
        "clientId": of_task_client(t),
        "direction": of_task_direction(t),
        "line": line_of(t),
        "month": str(t.get("month") or ""),
        "studioStatus": st,
        "statusLabel": studio_status_label(t, st) if st else "",
        "hours": hours_of(t),
        "assigneeId": str(t.get("assigneeId") or ""),
        "artistId": str(t.get("artistId") or t.get("assigneeId") or ""),
        "programmerId": str(t.get("programmerId") or ""),
        "urgent": bool(t.get("urgent")),
    }


def work_contract() -> dict:
    """Desk + front SoT for Work status rules (no task rows)."""
    return {
        "module": "work",
        "ui": "pipeline",
        "playStatus": dict(PLAY_STATUS),
        "playOps": list(PLAY_OPS_STATUSES),
        "sfx": dict(PLAYABLE_SFX),
        "statusPill": {
            "opens": "statusPop",
            "neverOpens": "taskCard",
            "alwaysButton": True,
            "dataAttr": "data-status-pop",
        },
        "docs": ["system/WORK.md", ".cursor/prompts/front-work-pipeline.md"],
    }


__all__ = [
    "MGX",
    "PLAYABLES",
    "DEPT",
    "DIRECTIONS",
    "PLAYTIKA_OPS_STATUSES",
    "PLAY_OPS_STATUSES",
    "MGX_OPS_STATUSES",
    "MGX_STATUS",
    "MGX_STATUS_BY_ROLE",
    "STATUS_BY_ROLE",
    "PLAY_STATUS",
    "PLAYTIKA_STATUS",
    "PLAY_STATUS_BY_ROLE",
    "PLAY_CREW",
    "HANDOFF_NOTIFY",
    "of_task_client",
    "of_task_direction",
    "of_task",
    "of_name",
    "line_of",
    "line_from_name",
    "norm_dir",
    "board_label",
    "pack_direction",
    "is_playables",
    "is_mgx",
    "tasks_for_client",
    "hours_of",
    "studio_status_label",
    "studio_monday_label",
    "playable_norm_status",
    "playable_status_receipt_label",
    "playable_can_set",
    "playable_next_statuses",
    "playable_handoff_status",
    "playable_turn_role",
    "touch_playable_html",
    "touch_link_stamps",
    "comment_loop_key",
    "apply_client_note_bounce",
    "undo_client_note_bounce",
    "clear_playable_both_fix",
    "clear_playable_sequence_ready",
    "mark_playable_sequence_ready",
    "on_playable_seat",
    "playable_has_ad",
    "playable_part_open",
    "task_part_open",
    "playable_crew_ids",
    "playable_work_ids",
    "playable_may_assign_dev",
    "playable_in_html",
    "playable_md_pending",
    "playable_dev_delivered",
    "playable_motion_id",
    "playable_sfx_work",
    "playable_sfx_actor",
    "PLAYABLE_SFX",
    "_status_before",
    "playable_storyboard_url",
    "playable_html_url",
    "playable_art_url",
    "playable_sequence_url",
    "playable_sequence_ready",
    "repair_task_lines",
    "repair_task_departments",
    "playables",
    "XLSX_PATH",
    "parse_workbook",
    "apply_to_db",
    "normalize_playable_seats",
    "attach_studio_buffers",
    "attach_studio_buffer",
    "write_playables_month",
    "rewrite_existing_name",
    "ad_id",
    "month_tasks",
    "task_crew_ids",
    "lead_can_see_task",
    "tasks_for_lead",
    "finance_tasks",
    "task_card",
    "work_contract",
]
