"""Crew — who works a client board.

One row per client + direction: an optional Team Lead and the performers.
LP and DL edit this. Rates, PIN, FOP, and role changes stay on the Team card (DL).

Stored at meta.crews. meta.crewOn turns on with the first save that names a
lead or a member. Until then, Team Lead visibility stays on person.leadTeam /
leadScopes. After that, Work reads these rows per board.
"""

from __future__ import annotations

from system import client as sys_client
from system import employees as sys_employees
from system import work as sys_work

EDITOR_ROLES = frozenset({"finance", "manager"})
MEMBER_ROLES = sys_employees.LEAD_TEAM_ROLES


def crew_on(meta: dict | None) -> bool:
    return bool((meta or {}).get("crewOn"))


def rows_of(meta: dict | None) -> list[dict]:
    raw = (meta or {}).get("crews")
    if not isinstance(raw, list):
        return []
    out: list[dict] = []
    for item in raw:
        if not isinstance(item, dict):
            continue
        cid = sys_client.norm(item.get("clientId") or item.get("client") or "")
        direction = sys_work.norm_dir(item.get("direction") or item.get("dir") or "")
        if not cid or direction not in sys_work.DIRECTIONS:
            continue
        lead = str(item.get("leadId") or "").strip()
        members: list[str] = []
        seen: set[str] = set()
        for pid in item.get("members") or []:
            mid = str(pid or "").strip()
            if not mid or mid in seen:
                continue
            seen.add(mid)
            members.append(mid)
        out.append(
            {"clientId": cid, "direction": direction, "leadId": lead, "members": members}
        )
    return out


def boards_of(db: dict | None) -> list[tuple[str, str]]:
    out: list[tuple[str, str]] = []
    for spec in sys_client.registry(db, include_archived=False):
        cid = sys_client.norm(spec.get("id") or "")
        for direction in spec.get("directions") or []:
            raw = direction if isinstance(direction, str) else (direction or {}).get("id")
            key = sys_work.norm_dir(raw)
            if cid and key in sys_work.DIRECTIONS:
                out.append((cid, key))
    return out


def apply(db: dict, rows) -> list[dict]:
    """Replace crew rows. Raises ValueError on a bad board, lead, or member.

    Does not write meta until every row is valid. A blank save does not turn
    crewOn on, so existing Team Lead seats keep the old visibility.
    """
    if not isinstance(db, dict):
        raise ValueError("board is missing")
    if not isinstance(rows, list):
        raise ValueError("send rows[]")
    people = {
        str(p.get("id") or ""): str(p.get("role") or "")
        for p in (db.get("people") or [])
        if isinstance(p, dict)
    }
    allowed = set(boards_of(db))
    clean: list[dict] = []
    seen: set[tuple[str, str]] = set()
    for item in rows:
        if not isinstance(item, dict):
            raise ValueError("each crew row must be an object")
        cid = sys_client.norm(item.get("clientId") or "")
        direction = sys_work.norm_dir(item.get("direction") or "")
        key = (cid, direction)
        if key not in allowed:
            raise ValueError(f"no board {cid} · {direction}")
        if key in seen:
            raise ValueError(f"duplicate crew for {cid} · {direction}")
        seen.add(key)
        lead = str(item.get("leadId") or "").strip()
        if lead and people.get(lead) != "teamlead":
            raise ValueError("crew lead must be a Team Lead")
        members: list[str] = []
        member_seen: set[str] = set()
        for pid in item.get("members") or []:
            mid = str(pid or "").strip()
            if not mid or mid in member_seen:
                continue
            member_seen.add(mid)
            if people.get(mid) not in MEMBER_ROLES:
                raise ValueError("crew members are Motion design, Art Director, or Programmer")
            members.append(mid)
        clean.append(
            {"clientId": cid, "direction": direction, "leadId": lead, "members": members}
        )
    meta = db.setdefault("meta", {})
    meta["crews"] = clean
    if any(row["leadId"] or row["members"] for row in clean):
        meta["crewOn"] = True
    if crew_on(meta):
        sync_lead_fields(db)
    return clean


def sync_lead_fields(db: dict) -> None:
    """Mirror crew onto Team Lead people for older readers.

    Visibility is per board (work.lead_can_see_task), not this flat union.
    """
    rows = rows_of((db or {}).get("meta") or {})
    for person in (db or {}).get("people") or []:
        if not isinstance(person, dict) or str(person.get("role") or "") != "teamlead":
            continue
        pid = str(person.get("id") or "")
        scopes: list[dict] = []
        team: list[str] = []
        for row in rows:
            if row["leadId"] != pid:
                continue
            scopes.append({"clientId": row["clientId"], "direction": row["direction"]})
            for mid in row["members"]:
                if mid not in team:
                    team.append(mid)
        sys_employees.set_lead_fields(person, team=team, scopes=scopes)


def lead_sees(person: dict | None, task: dict | None, meta: dict | None) -> bool:
    """TL sees one board: unassigned cards, plus members once a team is set.

    A lead with no people ticked still sees that whole board. A lead with no
    row sees nothing. Members are not shared across boards.
    """
    pid = str((person or {}).get("id") or "")
    if not pid:
        return False
    cid = sys_work.of_task_client(task)
    direction = sys_work.of_task_direction(task)
    row = next(
        (
            r
            for r in rows_of(meta)
            if r["leadId"] == pid and r["clientId"] == cid and r["direction"] == direction
        ),
        None,
    )
    if not row:
        return False
    members = set(row["members"])
    if not members:
        return True
    seated = sys_work.task_crew_ids(task)
    if not seated:
        return True
    return bool(seated & members)


def members_for_task(db: dict | None, task: dict | None) -> set[str] | None:
    """People LP may newly seat on this card.

    None = no filter (Crew off, no row for the board, or empty members).
    """
    meta = (db or {}).get("meta") if isinstance(db, dict) else None
    if not isinstance(meta, dict) or not crew_on(meta):
        return None
    cid = sys_work.of_task_client(task)
    direction = sys_work.of_task_direction(task)
    row = next(
        (
            r
            for r in rows_of(meta)
            if r["clientId"] == cid and r["direction"] == direction
        ),
        None,
    )
    if not row:
        return None
    members = set(row["members"])
    return members or None


def allow_person(
    db: dict | None,
    task: dict | None,
    person_id,
    *,
    previous: str = "",
) -> str | None:
    """Error if person_id is a new seat outside this board's crew. None = ok."""
    pid = str(person_id or "").strip()
    if not pid:
        return None
    allowed = members_for_task(db, task)
    if allowed is None:
        return None
    if pid in allowed:
        return None
    if pid == str(previous or "").strip():
        return None
    return "pick someone from this board's crew"
