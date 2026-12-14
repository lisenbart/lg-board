"""In-portal notices: catalog + emit + receipts.

Add a kind in KINDS (and public/assets/notices.js). Call emit() from the
mutation. The inbox, row marks, and later channels (Telegram) read the catalog
— they do not grow a new if/else per event.
"""
from __future__ import annotations

from datetime import datetime, timezone

# channels: portal now. telegram is listed so a ping adapter can subscribe later
# without changing emit sites.
KINDS = {
    "task.landed": {
        "label": "New project",
        "title": "{name}",
        "detail": "Ready to Start · needs a person",
        "mark": "new",
        # TL only on SuperPlay MGX (resolve_audience drops TL on Playables / Playtika).
        "audience": {"roles": ["teamlead", "manager", "finance"]},
        "skip_actor": True,
        "channels": ["portal"],
    },
    "task.assigned": {
        "label": "On you",
        "title": "{name}",
        "detail": "Assigned to you",
        "mark": "mine",
        "audience": {"assignee": True},
        "skip_actor": True,
        "channels": ["portal"],
    },
    "task.revision": {
        "label": "Need fixing",
        "title": "{name}",
        "detail": "Need Fixing",
        "mark": "fix",
        "audience": {"assignee": True},
        "skip_actor": True,
        "channels": ["portal"],
    },
    "task.comment": {
        "label": "Note",
        "title": "{name}",
        "detail": "{preview}",
        "mark": "note",
        "audience": {"assignee": True},
        "skip_actor": True,
        "channels": ["portal"],
    },
    "task.mention": {
        "label": "@ Ping",
        "title": "{name}",
        "detail": "{preview}",
        "mark": "note",
        "audience": {"roles": []},
        "skip_actor": True,
        "channels": ["portal"],
    },
    "task.tlcheck": {
        "label": "TL Check",
        "title": "{name}",
        "detail": "Result in · waiting for TL Check",
        "mark": "check",
        "audience": {"roles": ["teamlead"]},
        "skip_actor": True,
        "channels": ["portal"],
    },
    "task.check": {
        "label": "Check",
        "title": "{name}",
        "detail": "LP inbox · review the card",
        "mark": "check",
        "audience": {"roles": ["manager", "finance"]},
        "skip_actor": True,
        "channels": ["portal"],
    },
    "task.sequence": {
        "label": "Sequence in",
        "title": "{name}",
        "detail": "Sequence ready · insert into HTML",
        "mark": "done",
        # Emit always passes seated DEV via audience_ids — no default role fan-out.
        "audience": {"roles": []},
        "skip_actor": True,
        "channels": ["portal"],
    },
    "task.finalart": {
        "label": "to DEV",
        "title": "{name}",
        "detail": "to DEV",
        "mark": "done",
        "audience": {"assignee": True},
        "skip_actor": True,
        "channels": ["portal"],
    },
    "task.artready": {
        "label": "to DEV",
        "title": "{name}",
        "detail": "to DEV · paste HTML on the card",
        "mark": "done",
        "audience": {"assignee": True},
        "skip_actor": True,
        "channels": ["portal"],
    },
    "task.preview": {
        "label": "Preview · Client",
        "title": "{name}",
        "detail": "Preview · Client · waiting on reply",
        "mark": "preview",
        # MD or LP can set it — ping the other side (assignee + LP/DL, skip actor).
        "audience": {"assignee": True, "roles": ["manager", "finance"]},
        "skip_actor": True,
        "channels": ["portal"],
    },
    "task.finalize": {
        "label": "Finalize · MD",
        "title": "{name}",
        "detail": "Finalize · MD · set WIP · MD and finish",
        "mark": "finalize",
        "audience": {"assignee": True},
        "skip_actor": True,
        "channels": ["portal"],
    },
    "task.handed": {
        "label": "Send to LP",
        "title": "{name}",
        "detail": "{preview}",
        "mark": "check",
        "audience": {"roles": ["manager", "finance"]},
        "skip_actor": True,
        "channels": ["portal"],
    },
    "task.ready": {
        "label": "Ready to send",
        "title": "{name}",
        "detail": "Ready to send · result link in",
        "mark": "send",
        "audience": {"roles": ["manager", "finance"]},
        "skip_actor": True,
        "channels": ["portal"],
    },
    "task.sent": {
        "label": "Sent to client",
        "title": "{name}",
        "detail": "Client",
        "mark": "",
        # TL only on SuperPlay MGX (dropped on Playables / Playtika in resolve_audience).
        "audience": {"assignee": True, "roles": ["teamlead"]},
        "skip_actor": True,
        "channels": ["portal"],
    },
    "task.sfx": {
        "label": "Add SFX",
        "title": "{name}",
        "detail": "Add SFX · sound on the playable",
        "mark": "sfx",
        "audience": {"assignee": True},
        "skip_actor": True,
        "channels": ["portal"],
    },
    "task.sfxin": {
        "label": "SFX in",
        "title": "{name}",
        "detail": "SFX in · sound ready in Sounds — put into HTML",
        "mark": "sfxin",
        # DEV is the audience; emit passes audience_ids=[programmerId].
        "audience": {},
        "skip_actor": True,
        "channels": ["portal"],
    },
    "task.closed": {
        "label": "Closed",
        "title": "{name}",
        "detail": "Client accepted · Closed",
        "mark": "",
        "audience": {"assignee": True, "roles": ["teamlead"]},
        "skip_actor": True,
        "channels": ["portal"],
    },
    "task.wip": {
        "label": "Back to WIP",
        "title": "{name}",
        "detail": "Back to WIP",
        "mark": "fix",
        "audience": {"assignee": True, "roles": ["teamlead", "manager", "finance"]},
        "skip_actor": True,
        "channels": ["portal"],
    },
}

KEEP = 400
STATUS_LOG_KEEP = 12
STATUS_LABELS = {
    "new": "Ready to Start",
    "wip": "WIP · MD",
    "revision": "Need Fixing",
    "tlcheck": "TL Check",
    "done": "Ready to send",
    "approve": "Client",
    "preview": "Preview · Client",
    "finalize": "Finalize · MD",
    "sfx": "Add SFX",
    "sfxin": "SFX in",
    "closed": "Closed",
    "paused": "On Pause",
    "cancelled": "Cancelled",
    "check": "Check",
    "clientart": "Art · Client",
    "finalart": "to DEV",
    "artready": "to DEV",
}
PLAY_STATUS_LABELS = {
    **STATUS_LABELS,
    "done": "Send · HTML",
    "approve": "HTML · Client",
    "clientart": "Art · Client",
    "sfx": "Add SFX",
    "sfxin": "SFX in",
    "new": "Ready to Start",
}
WIP_REVERT_FROM = {"tlcheck", "done", "approve", "check", "artready", "clientart", "sfx", "sfxin"}


def utc_now() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def fill(template: str, payload: dict) -> str:
    text = template or ""
    for key, val in (payload or {}).items():
        text = text.replace("{" + str(key) + "}", str(val or ""))
    return text


def person_name(db: dict, person_id: str) -> str:
    for person in db.get("people") or []:
        if person.get("id") == person_id:
            return person.get("name") or ""
    return ""


def person_role_label(db: dict, person_id: str) -> str:
    """Short seat mark for push titles: LP / DL / TL / MD / AD / DEV."""
    import auth_io

    for person in db.get("people") or []:
        if person.get("id") == person_id:
            role = str(person.get("role") or "").strip()
            return str(auth_io.ROLE_SHORT.get(role) or "").strip()
    return ""


def actor_who(db: dict, actor_id: str) -> str:
    """e.g. 'LP Anastasia' — used in lock-screen push titles."""
    name = person_name(db, actor_id).strip()
    mark = person_role_label(db, actor_id).strip()
    if mark and name:
        return f"{mark} {name}"
    return name or mark


def resolve_audience(db: dict, spec: dict, task: dict | None, actor_id: str) -> list[str]:
    import client_io
    import direction_io

    audience_spec = (spec or {}).get("audience") or {}
    seen: set[str] = set()
    ids: list[str] = []

    def add(pid: str | None) -> None:
        pid = str(pid or "").strip()
        if not pid or pid in seen:
            return
        seen.add(pid)
        ids.append(pid)

    roles = set(audience_spec.get("roles") or [])
    # TL seat is SuperPlay MGX only — no TL workflow on Playables or Playtika.
    if "teamlead" in roles and task and (
        direction_io.is_playables(task) or client_io.is_playtika(task)
    ):
        roles.discard("teamlead")
    if roles:
        for person in db.get("people") or []:
            if person.get("role") in roles:
                add(person.get("id"))
    if audience_spec.get("assignee") and task:
        add(task.get("assigneeId"))
        add(task.get("programmerId"))
        add(task.get("motionId"))
    for pid in audience_spec.get("person_ids") or []:
        add(pid)
    if spec.get("skip_actor"):
        ids = [pid for pid in ids if pid != actor_id]
    return ids


def ensure(db: dict) -> bool:
    """Create notice stores. Bootstrap from the board once on old databases."""
    mutated = False
    if "notices" not in db:
        db["notices"] = []
        db.setdefault("noticeReads", {})
        bootstrap(db)
        mutated = True
    db.setdefault("notices", [])
    db.setdefault("noticeReads", {})
    db.setdefault("meta", {})
    return mutated


def fill(template: str, payload: dict | None = None) -> str:
    text = str(template or "")
    for key, val in (payload or {}).items():
        text = text.replace("{" + str(key) + "}", str(val or ""))
    return text


ON_EMIT = None


def emit(db: dict, kind: str, *, actor_id: str = "", task: dict | None = None, payload: dict | None = None, at: str | None = None, push: bool = True, audience_ids: list[str] | None = None):
    spec = KINDS.get(kind)
    if not spec:
        return None
    ensure(db)
    task = task or {}
    body = dict(payload or {})
    body.setdefault("name", task.get("name") or "")
    body.setdefault("line", task.get("line") or "")
    body.setdefault("actorName", person_name(db, actor_id))
    body.setdefault("actorRole", person_role_label(db, actor_id))
    body.setdefault("actorWho", actor_who(db, actor_id))
    body.setdefault("preview", "New note under the brief")
    if audience_ids is not None:
        seen: set[str] = set()
        audience = []
        for pid in audience_ids:
            pid = str(pid or "").strip()
            if not pid or pid in seen:
                continue
            seen.add(pid)
            audience.append(pid)
        if spec.get("skip_actor"):
            audience = [pid for pid in audience if pid != actor_id]
    else:
        audience = resolve_audience(db, spec, task, actor_id)
    if not audience:
        return None
    seq = int(db.get("meta", {}).get("noticeSeq") or 0) + 1
    db.setdefault("meta", {})["noticeSeq"] = seq
    notice = {
        "id": f"n-{seq}",
        "at": at or utc_now(),
        "kind": kind,
        "actorId": actor_id or "",
        "taskId": task.get("id") or "",
        "audience": audience,
        "payload": body,
        "channels": list(spec.get("channels") or ["portal"]),
    }
    db["notices"].insert(0, notice)
    db["notices"] = db["notices"][:KEEP]
    if push and callable(ON_EMIT):
        try:
            ON_EMIT(notice)
        except Exception:
            pass
    return notice


def for_person(db: dict, person_id: str, unread_only: bool = False) -> list[dict]:
    if not person_id:
        return []
    reads = (db.get("noticeReads") or {}).get(person_id) or {}
    out = []
    for notice in db.get("notices") or []:
        if person_id not in (notice.get("audience") or []):
            continue
        if unread_only and notice.get("id") in reads:
            continue
        out.append(notice)
    return out


def row_mark(db: dict, person_id: str, task_id: str) -> str:
    for notice in for_person(db, person_id, unread_only=True):
        if notice.get("taskId") != task_id:
            continue
        mark = (KINDS.get(notice.get("kind") or "") or {}).get("mark") or ""
        if mark:
            return mark
    return ""


def ack(
    db: dict,
    person_id: str,
    *,
    ids: list[str] | None = None,
    task_id: str | None = None,
    kinds: list[str] | None = None,
    all_mine: bool = False,
) -> int:
    if not person_id:
        return 0
    ensure(db)
    if not all_mine and ids is None and not task_id:
        return 0
    wanted = set(ids) if ids is not None else None
    kind_set = set(kinds) if kinds else None
    reads = db["noticeReads"].setdefault(person_id, {})
    stamp = utc_now()
    n = 0
    for notice in db.get("notices") or []:
        nid = notice.get("id")
        if not nid or person_id not in (notice.get("audience") or []):
            continue
        if nid in reads:
            continue
        if wanted is not None and nid not in wanted:
            continue
        if task_id and notice.get("taskId") != task_id:
            continue
        if kind_set and notice.get("kind") not in kind_set:
            continue
        reads[nid] = stamp
        n += 1
    return n


def on_landed(db: dict, task: dict, actor_id: str = "", at: str | None = None, push: bool = True):
    return emit(db, "task.landed", actor_id=actor_id, task=task, at=at, push=push)


def stamp_status(db: dict, task: dict, prev: str, nxt: str, actor_id: str = "", at: str | None = None) -> dict:
    """Who set which status, and when. Last write is the receipt on the card."""
    import direction_io

    # Stamp runs before statusLog has this row — legacy Add SFX → Check still HTML · LP.
    if (
        direction_io.is_playables(task)
        and direction_io.playable_norm_status(prev) == "sfx"
        and direction_io.playable_norm_status(nxt) == "check"
    ):
        label = "HTML · LP"
    elif (
        direction_io.is_playables(task)
        and direction_io.playable_norm_status(nxt) == "sfxin"
    ):
        label = "SFX in"
    else:
        label = direction_io.studio_status_label(task, nxt)
    row = {
        "at": at or utc_now(),
        "actorId": actor_id or "",
        "actorName": person_name(db, actor_id) or "Board",
        "from": str(prev or ""),
        "to": str(nxt or ""),
        "label": label,
    }
    task["statusAt"] = row["at"]
    task["statusBy"] = row["actorId"]
    task["statusByName"] = row["actorName"]
    log = [item for item in (task.get("statusLog") or []) if isinstance(item, dict)]
    log.append(row)
    task["statusLog"] = log[-STATUS_LOG_KEEP:]
    return row


def on_task_change(db: dict, task: dict, before: dict | None, actor_id: str = "", handed: bool = False):
    before = before or {}
    old_assignee = before.get("assigneeId") or ""
    new_assignee = task.get("assigneeId") or ""
    old_status = before.get("studioStatus")
    new_status = task.get("studioStatus")
    if new_assignee and new_assignee != old_assignee:
        emit(
            db,
            "task.assigned",
            actor_id=actor_id,
            task=task,
            payload={"from": old_assignee, "to": new_assignee},
        )
        ack(db, actor_id, task_id=task.get("id"), kinds=["task.landed"])
    old_prog = before.get("programmerId") or ""
    new_prog = task.get("programmerId") or ""
    if new_prog and new_prog != old_prog:
        emit(
            db,
            "task.assigned",
            actor_id=actor_id,
            task=task,
            payload={"from": old_prog, "to": new_prog},
        )
    old_motion = before.get("motionId") or ""
    new_motion = task.get("motionId") or ""
    if new_motion and new_motion != old_motion:
        emit(
            db,
            "task.assigned",
            actor_id=actor_id,
            task=task,
            payload={"from": old_motion, "to": new_motion},
        )
    bounced_art = (
        new_status == "revision"
        and task.get("playableHtml") is False
        and before.get("playableHtml") is True
    )

    def playable_ping_ids(kind: str) -> list[str] | None:
        import direction_io
        if not direction_io.is_playables(task):
            return None
        if kind in {"task.revision", "task.wip", "task.artready"}:
            return direction_io.playable_work_ids(task) or None
        if kind in {"task.sent", "task.closed"}:
            return direction_io.playable_crew_ids(task) or None
        return None

    import direction_io

    loop_flip = (
        direction_io.is_playables(task)
        and str(new_status or "") == str(old_status or "")
        and str(new_status or "") in {"revision", "wip", "check"}
        and bool(task.get("playableHtml")) != bool(before.get("playableHtml"))
    )
    if new_status and new_status != old_status:
        stamp_status(db, task, old_status, new_status, actor_id)
        if new_status == "revision":
            # Sequence stays: Need Fixing · HTML is DEV's loop. Only WIP · MD
            # clears sequenceReady / sequenceUrl when a fresh sequence is required.
            emit(db, "task.revision", actor_id=actor_id, task=task, audience_ids=playable_ping_ids("task.revision"))
        elif new_status == "tlcheck":
            emit(db, "task.tlcheck", actor_id=actor_id, task=task)
        elif new_status == "check":
            md_hand = (
                direction_io.is_playables(task)
                and direction_io.playable_in_html(task)
                and direction_io.playable_motion_id(task) == str(actor_id or "")
                and not before.get("sequenceReady")
            )
            if md_hand:
                direction_io.mark_playable_sequence_ready(task)
                dev = str(task.get("programmerId") or "").strip()
                emit(
                    db,
                    "task.sequence",
                    actor_id=actor_id,
                    task=task,
                    audience_ids=[dev] if dev else None,
                )
            else:
                emit(db, "task.check", actor_id=actor_id, task=task)
        elif new_status == "artready":
            emit(db, "task.artready", actor_id=actor_id, task=task, audience_ids=playable_ping_ids("task.artready"))
        elif new_status == "done":
            emit(db, "task.ready", actor_id=actor_id, task=task)
            ack(db, actor_id, task_id=task.get("id"), kinds=["task.revision", "task.assigned", "task.tlcheck", "task.check"])
        elif new_status == "approve":
            emit(db, "task.sent", actor_id=actor_id, task=task, audience_ids=playable_ping_ids("task.sent"))
            ack(db, actor_id, task_id=task.get("id"), kinds=["task.ready", "task.check", "task.preview", "task.sfx"])
        elif new_status == "sfx":
            # Lead AD + AD help (Anna often does sound while another AD stays art lead).
            sfx_ids = []
            seen = set()
            for pid in [task.get("assigneeId"), *[
                (row or {}).get("id") for row in (task.get("help") or []) if isinstance(row, dict)
            ]]:
                pid = str(pid or "").strip()
                if not pid or pid in seen:
                    continue
                seen.add(pid)
                sfx_ids.append(pid)
            emit(db, "task.sfx", actor_id=actor_id, task=task, audience_ids=sfx_ids or None)
            ack(db, actor_id, task_id=task.get("id"), kinds=["task.sent", "task.ready", "task.check", "task.sfxin"])
        elif new_status == "sfxin":
            # AD finished Sounds folder — ping seated DEV (LP if no DEV yet).
            dev = str(task.get("programmerId") or "").strip()
            if dev:
                emit(db, "task.sfxin", actor_id=actor_id, task=task, audience_ids=[dev])
            else:
                emit(
                    db,
                    "task.sfxin",
                    actor_id=actor_id,
                    task=task,
                    audience_ids=[
                        str(p.get("id") or "")
                        for p in (db.get("people") or [])
                        if p.get("role") in {"manager", "finance"}
                    ],
                )
            ack(db, actor_id, task_id=task.get("id"), kinds=["task.sfx"])
        elif new_status == "preview":
            emit(db, "task.preview", actor_id=actor_id, task=task)
            ack(db, actor_id, task_id=task.get("id"), kinds=["task.ready"])
        elif new_status == "finalize":
            emit(db, "task.finalize", actor_id=actor_id, task=task)
            ack(db, actor_id, task_id=task.get("id"), kinds=["task.preview"])
        elif new_status == "closed":
            emit(db, "task.closed", actor_id=actor_id, task=task, audience_ids=playable_ping_ids("task.closed"))
            ack(db, actor_id, task_id=task.get("id"), kinds=["task.sent", "task.ready", "task.handed", "task.sfx", "task.sfxin"])
        elif new_status == "wip" and old_status in WIP_REVERT_FROM:
            emit(db, "task.wip", actor_id=actor_id, task=task, audience_ids=playable_ping_ids("task.wip"))
        if not handed:
            task["handedToLp"] = False
            task["handedBy"] = ""
    elif loop_flip:
        # Same chip key (revision/wip/check) but Art ↔ HTML — stamp so heal
        # and Status history see the new loop, and ping the seat that must fix.
        stamp_status(db, task, old_status, new_status, actor_id)
        if new_status == "revision":
            emit(db, "task.revision", actor_id=actor_id, task=task, audience_ids=playable_ping_ids("task.revision"))
        elif new_status == "wip":
            emit(db, "task.wip", actor_id=actor_id, task=task, audience_ids=playable_ping_ids("task.wip"))
    elif bounced_art:
        emit(db, "task.revision", actor_id=actor_id, task=task, audience_ids=playable_ping_ids("task.revision"))
    if handed:
        task["handedToLp"] = True
        task["handedBy"] = str(actor_id or "")
        st = direction_io.playable_norm_status(task.get("studioStatus")) if direction_io.is_playables(task) else ""
        if st and st != "check":
            if direction_io.playable_in_html(task):
                preview = "HTML is on the card · set Done"
            else:
                preview = "Work is on the card"
            emit(db, "task.handed", actor_id=actor_id, task=task, payload={"preview": preview})


def bootstrap(db: dict) -> int:
    """One-time: turn the current board into unread notices (demo / old db)."""
    n = 0
    for task in db.get("tasks") or []:
        status = task.get("studioStatus")
        assignee = task.get("assigneeId") or ""
        at = ((task.get("activity") or [{}])[-1]).get("at")
        if status == "new" and not assignee:
            if on_landed(db, task, at=at, push=False):
                n += 1
        elif status == "done" and str(task.get("resultUrl") or "").strip():
            if emit(db, "task.ready", task=task, at=at, push=False):
                n += 1
        elif status == "revision" and assignee:
            if emit(db, "task.revision", task=task, at=at, push=False):
                n += 1
    return n
