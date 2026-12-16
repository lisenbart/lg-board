"""SYSTEM · Employees — people roster, roles, PIN, bank, FOP profile.

Source of truth for a person. Finance / FOP acts only *read* profile fields
(bank, FOP, rates); they must not become a second home for person data.

PIN secrets live in data/secrets/pins.json via auth_io — not in git.

SoT read: roster(db) — studio people (not client portal seats).

Desk UX + onboarding contract (person card Pay/FOP, SEED_PROFILES,
FOP_CARD_APPLY, live GitHub studio): ``system/EMPLOYEES.md``.
"""

from __future__ import annotations

import auth_io
import client_io
import direction_io
import finance_io
import fop_io

# Studio crew / ops roles that belong on Employees (not Client portal seats).
EMPLOYEE_ROLES = frozenset(
    {
        "finance",
        "manager",
        "teamlead",
        "designer",
        "art_director",
        "programmer",
    }
)

# --- heal / lookup -------------------------------------------------------

ensure_people = client_io.ensure_people
ensure_crew = direction_io.ensure_crew
person_by_id = auth_io.person_by_id
people_for_role = auth_io.people_for_role
people_for_roles = auth_io.people_for_roles
studio_roster = auth_io.studio_roster
seat_payload = auth_io.seat_payload
email_for_person = auth_io.email_for_person
view_state = auth_io.view_state
STUDIO_ROLE_IDS = auth_io.STUDIO_ROLE_IDS

person_directions = direction_io.person_directions
person_on = direction_io.person_on
person_rate_for = direction_io.person_rate_for
default_direction_for = direction_io.default_direction_for
default_pay_rate = finance_io.default_pay_rate
person_rate = finance_io.person_rate

normalize_bank_card = finance_io.normalize_bank_card
normalize_iban = finance_io.normalize_iban
apply_bank_card_fixes = finance_io.apply_bank_card_fixes

fop_profile = fop_io.profile
is_fop = fop_io.is_fop
ensure_fop_profiles = fop_io.ensure_profiles
SEED_PROFILES = fop_io.SEED_PROFILES
FOP_CARD_APPLY = fop_io.FOP_CARD_APPLY
person_is_fop = finance_io.person_is_fop

effective_pin = auth_io.effective_pin
set_person_pin = auth_io.set_person_pin
drop_person_pin = auth_io.drop_person_pin
resolve_studio_login = auth_io.resolve_studio_login
people_who_accept_pin = auth_io.people_who_accept_pin

hours_people = finance_io.hours_people
empl_people = finance_io.empl_people
pay_people = finance_io.pay_people


def _pay_order(person: dict) -> int:
    try:
        return int(person.get("payOrder") or 99)
    except (TypeError, ValueError):
        return 99


def roster(db: dict | None, *, heal: bool = True) -> list[dict]:
    """SYSTEM · Employees SoT read: studio people with profile fields.

    Excludes client portal seats (role=client). When heal=True, runs
    ensure_people / ensure_crew / FOP profile ensure first.
    """
    db = db if isinstance(db, dict) else {"people": []}
    if heal:
        ensure_people(db)
        ensure_crew(db)
        ensure_fop_profiles(db)
        apply_bank_card_fixes(db)
    rows: list[dict] = []
    for person in db.get("people") or []:
        if not isinstance(person, dict):
            continue
        role = str(person.get("role") or "").strip()
        if role not in EMPLOYEE_ROLES:
            continue
        pid = str(person.get("id") or "").strip()
        if not pid:
            continue
        fop = fop_profile(person)
        rows.append(
            {
                "id": pid,
                "name": str(person.get("name") or "").strip(),
                "role": role,
                "email": str(person.get("email") or email_for_person(person) or "").strip(),
                "jobTitle": str(person.get("jobTitle") or person.get("job") or "").strip(),
                "payOrder": _pay_order(person),
                "rateUsd": person.get("rateUsd"),
                "rates": dict(person.get("rates") or {}) if isinstance(person.get("rates"), dict) else {},
                "directions": list(person_directions(person)),
                "bankCard": normalize_bank_card(person.get("bankCard")),
                "iban": normalize_iban(person.get("iban")),
                "bank": str(person.get("bank") or "").strip(),
                "legalName": str(person.get("legalName") or "").strip(),
                "phone": str(person.get("phone") or "").strip(),
                "taxId": str(person.get("taxId") or "").strip(),
                "fop": {
                    "enabled": is_fop(person),
                    "rateUsd": fop.get("rateUsd"),
                    "seat": fop.get("seat") or "",
                    "actSeq": fop.get("actSeq") or 0,
                },
            }
        )
        rows[-1]["leadTeam"] = list(lead_team(person))
        rows[-1]["leadScopes"] = list(lead_scopes(person))
    rows.sort(key=lambda r: (auth_io.ROLE_SEAT_ORDER.get(r["role"], 9), r["payOrder"], r["name"].lower()))
    return rows


LEAD_TEAM_ROLES = frozenset({"designer", "art_director", "programmer"})


def lead_team(person: dict | None) -> list[str]:
    """People this Team Lead supervises (performer ids)."""
    raw = (person or {}).get("leadTeam")
    if not isinstance(raw, list):
        return []
    out: list[str] = []
    seen = set()
    for item in raw:
        pid = str(item or "").strip()
        if not pid or pid in seen:
            continue
        seen.add(pid)
        out.append(pid)
    return out


def lead_scopes(person: dict | None) -> list[dict]:
    """Boards this Team Lead owns: {clientId, direction}."""
    raw = (person or {}).get("leadScopes")
    if not isinstance(raw, list):
        return []
    out: list[dict] = []
    seen = set()
    for item in raw:
        if not isinstance(item, dict):
            continue
        cid = client_io.norm(item.get("clientId") or item.get("client") or "")
        direction = direction_io.norm_dir(item.get("direction") or item.get("dir") or "")
        if not cid or direction not in direction_io.DIRECTIONS:
            continue
        key = (cid, direction)
        if key in seen:
            continue
        seen.add(key)
        out.append({"clientId": cid, "direction": direction})
    return out


def set_lead_fields(person: dict, *, team=None, scopes=None) -> None:
    if team is not None:
        person["leadTeam"] = lead_team({"leadTeam": team})
    if scopes is not None:
        person["leadScopes"] = lead_scopes({"leadScopes": scopes})


__all__ = [
    "EMPLOYEE_ROLES",
    "ensure_people",
    "ensure_crew",
    "person_by_id",
    "people_for_role",
    "people_for_roles",
    "studio_roster",
    "seat_payload",
    "email_for_person",
    "view_state",
    "STUDIO_ROLE_IDS",
    "roster",
    "LEAD_TEAM_ROLES",
    "lead_team",
    "lead_scopes",
    "set_lead_fields",
    "person_directions",
    "person_on",
    "person_rate_for",
    "default_direction_for",
    "default_pay_rate",
    "person_rate",
    "normalize_bank_card",
    "normalize_iban",
    "apply_bank_card_fixes",
    "fop_profile",
    "is_fop",
    "ensure_fop_profiles",
    "SEED_PROFILES",
    "FOP_CARD_APPLY",
    "person_is_fop",
    "effective_pin",
    "set_person_pin",
    "drop_person_pin",
    "resolve_studio_login",
    "people_who_accept_pin",
    "hours_people",
    "empl_people",
    "pay_people",
]
