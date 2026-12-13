"""Studio PIN login. SuperPlay uses /superplay, Slotomania uses /slotomania."""
from __future__ import annotations

import ipaddress
import json
import os
import re
import secrets
import socket
import threading
import time
from datetime import datetime, timezone
from http.cookies import SimpleCookie
from pathlib import Path

import client_io
import playables_io

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data"
SECRETS = DATA / "secrets"
PINS_PATH = SECRETS / "pins.json"
SESSIONS_PATH = SECRETS / "sessions.json"
VISITS_PATH = SECRETS / "superplay_visits.json"
MAX_VISITS = 400
MAX_PLACE_ENRICH = 12
_VISITS_LOCK = threading.Lock()
# Login throttle: short PINs need a lockout so guessing is not free.
LOGIN_WINDOW_SEC = 300
LOGIN_MAX_FAILS = 8
LOGIN_LOCKOUT_SEC = 300
_LOGIN_FAILS: dict[str, list[float]] = {}
_LOGIN_LOCK = threading.Lock()
# Optional deploy overlay (Cursor / CI). Never ship working PINs in source.
PINS_ENV = "BOARD_PINS_JSON"
_IP_PLACE_CACHE: dict[str, dict] = {}
_HOST_SKIP = {
    "dynamic",
    "static",
    "dhcp",
    "pool",
    "cust",
    "customer",
    "rev",
    "ptr",
    "ip",
    "nat",
    "broadband",
    "mobile",
    "host",
    "user",
    "clients",
    "client",
    "dyn",
    "cable",
    "dsl",
    "ftth",
    "ppp",
    "bb",
    "net",
    "wan",
}
# Longest suffix first. Studio-relevant ISPs (PL / UA / IL) plus a few VPNs.
HOST_PLACES = (
    ("play.pl", "Poland", "Play"),
    ("plus.pl", "Poland", "Plus"),
    ("orange.pl", "Poland", "Orange"),
    ("t-mobile.pl", "Poland", "T-Mobile"),
    ("tmobile.pl", "Poland", "T-Mobile"),
    ("netia.pl", "Poland", "Netia"),
    ("vectra.pl", "Poland", "Vectra"),
    ("inea.pl", "Poland", "Inea"),
    ("upc.pl", "Poland", "UPC"),
    ("kyivstar.net", "Ukraine", "Kyivstar"),
    ("kyivstar.ua", "Ukraine", "Kyivstar"),
    ("triolan.net", "Ukraine", "Triolan"),
    ("volia.net", "Ukraine", "Volia"),
    ("ukrtel.net", "Ukraine", "Ukrtelecom"),
    ("ukrtelecom.ua", "Ukraine", "Ukrtelecom"),
    ("lanet.ua", "Ukraine", "Lanet"),
    ("vegatele.com", "Ukraine", "Vega"),
    ("lifecell.ua", "Ukraine", "lifecell"),
    ("vodafone.ua", "Ukraine", "Vodafone"),
    ("datagroup.ua", "Ukraine", "Datagroup"),
    ("bezeqint.net", "Israel", "Bezeq"),
    ("netvision.net.il", "Israel", "Netvision"),
    ("partner.net.il", "Israel", "Partner"),
    ("pelephone.net.il", "Israel", "Pelephone"),
    ("cellcom.co.il", "Israel", "Cellcom"),
    ("hot.net.il", "Israel", "HOT"),
    ("013.net.il", "Israel", "013"),
    ("012.net.il", "Israel", "012"),
    ("nordvpn.com", "", "VPN"),
    ("expressvpn.com", "", "VPN"),
    ("mullvad.net", "", "VPN"),
    ("protonvpn.com", "", "VPN"),
)
TLD_COUNTRY = {
    "pl": "Poland",
    "ua": "Ukraine",
    "il": "Israel",
    "de": "Germany",
    "cz": "Czechia",
    "sk": "Slovakia",
    "at": "Austria",
    "hu": "Hungary",
    "ro": "Romania",
    "md": "Moldova",
    "lt": "Lithuania",
    "lv": "Latvia",
    "ee": "Estonia",
    "nl": "Netherlands",
    "be": "Belgium",
    "fr": "France",
    "es": "Spain",
    "it": "Italy",
    "gb": "UK",
    "uk": "UK",
    "ie": "Ireland",
    "us": "US",
    "cy": "Cyprus",
    "tr": "Turkey",
    "ge": "Georgia",
    "ae": "UAE",
    "ch": "Switzerland",
    "se": "Sweden",
    "no": "Norway",
    "fi": "Finland",
    "dk": "Denmark",
    "pt": "Portugal",
    "gr": "Greece",
    "bg": "Bulgaria",
    "rs": "Serbia",
    "hr": "Croatia",
    "si": "Slovenia",
}

COOKIE = "lg"
MAX_SESSIONS = 200

STUDIO_ACCOUNTS = (
    "dmytro@lisenbart.games",
    "anastasiia@lisenbart.games",
    "lisenbart.games@gmail.com",
)
CLIENT_EMAIL = client_io.EMAILS[client_io.SUPERPLAY]
SLOTOMANIA_EMAIL = client_io.EMAILS[client_io.SLOTOMANIA]
PLAYTIKA_EMAIL = client_io.EMAILS[client_io.PLAYTIKA]
CLIENT_EMAILS = tuple(client_io.EMAILS.values())
ALIASES = {
    "dmytro": "dmytro@lisenbart.games",
    "anastasiia": "anastasiia@lisenbart.games",
    "anastasia": "anastasiia@lisenbart.games",
    "team": "lisenbart.games@gmail.com",
    "designers": "lisenbart.games@gmail.com",
    "superplay": CLIENT_EMAIL,
    "sp": CLIENT_EMAIL,
    "playtika": PLAYTIKA_EMAIL,
    "playtica": PLAYTIKA_EMAIL,
    "slotomania": SLOTOMANIA_EMAIL,
    "sloto": SLOTOMANIA_EMAIL,
    "slm": SLOTOMANIA_EMAIL,
}


def resolve_email(raw: str) -> str:
    text = str(raw or "").strip().lower()
    return ALIASES.get(text, text)


ROLE_PIN_KEYS = {
    "finance": "finance",
    "manager": "manager",
    "teamlead": "teamlead",
    "designer": "designer",
    "art_director": "art_director",
    "programmer": "programmer",
    "client": "client",
}
STUDIO_ROLES = (
    {"role": "finance", "label": "DL", "blurb": ""},
    {"role": "manager", "label": "LP", "blurb": "Line Producer"},
    {"role": "teamlead", "label": "TL", "blurb": "Team Lead"},
    {"role": "designer", "label": "MD", "blurb": "Motion design"},
    {"role": "art_director", "label": "AD", "blurb": "Art Director"},
    {"role": "programmer", "label": "DEV", "blurb": "Programmer"},
)
# Rank PINs (DL / LP / TL) open that desk and every seat below.
# Performers share a role PIN until someone gets a personal PIN.
# A personal PIN fully replaces the role PIN for that person — the old PIN
# no longer sits them, and it does not open other performer desks.
STUDIO_ROLE_IDS = (
    "finance",
    "manager",
    "teamlead",
    "designer",
    "art_director",
    "programmer",
)
PIN_OPENS = {
    "finance": STUDIO_ROLE_IDS,
    "manager": ("manager", "teamlead", "designer", "art_director", "programmer"),
    "teamlead": ("teamlead", "designer", "art_director", "programmer"),
    "designer": ("designer", "art_director", "programmer"),
    "art_director": ("designer", "art_director", "programmer"),
    "programmer": ("designer", "art_director", "programmer"),
}
ROLE_SEAT_ORDER = {
    "finance": 0,
    "manager": 1,
    "teamlead": 2,
    "designer": 3,
    "art_director": 4,
    "programmer": 5,
}
ROLE_SHORT = {row["role"]: row["label"] for row in STUDIO_ROLES}
PIN_RE = re.compile(r"^\d{4,8}$")
RANK_PIN_OWNERS = ("finance", "manager", "teamlead")

LOCK_ROLE = {
    "dmytro@lisenbart.games": "finance",
    "anastasiia@lisenbart.games": "manager",
    "lisenbart.games@gmail.com": None,
    CLIENT_EMAIL: "client",
    PLAYTIKA_EMAIL: "client",
    SLOTOMANIA_EMAIL: "client",
}


def is_client_email(email: str) -> bool:
    return client_io.is_client_email(email)


def is_client_session(sess: dict | None) -> bool:
    if not sess:
        return False
    return str(sess.get("role") or "") == "client" or is_client_email(sess.get("email") or "")


def client_id_of_session(sess: dict | None) -> str:
    if not sess:
        return ""
    raw = str(sess.get("clientId") or "").strip().lower()
    if raw in client_io.CLIENTS:
        return raw
    return client_io.of_email(sess.get("email") or "")


def resolve_client_login(raw_login: str, pin: str, *, pinless: bool = False) -> dict:
    """Login must be SuperPlay or Slotomania. Each client has its own PIN."""
    cid = client_io.parse_login(raw_login)
    if not cid:
        return {"error": "wrong login or PIN"}
    email = client_io.email_of(cid)
    if not pinless and not pin_ok(email, str(pin or "")):
        return {"error": "wrong login or PIN"}
    return {
        "clientId": cid,
        "email": email,
        "label": client_io.label(cid),
    }

CLIENT_META = (
    "client",
    "clientId",
    "board",
    "month",
    "shiftHours",
    "mode",
    "bufferDirty",
    "rev",
    "clientRateUsd",
    "playableClientRateUsd",
)


def utc_now() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def _load_json(path: Path, fallback):
    if not path.exists():
        return fallback
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return fallback


def _save_json(path: Path, payload) -> None:
    SECRETS.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")


def _normalize_pins_dict(raw) -> dict:
    if not isinstance(raw, dict):
        raw = {}
    people = raw.get("people") if isinstance(raw.get("people"), dict) else {}
    pins = {
        str(k).strip().lower(): str(v).strip()
        for k, v in raw.items()
        if k and k != "people" and not isinstance(v, (dict, list)) and str(v).strip()
    }
    people_out = {
        str(k).strip(): str(v).strip()
        for k, v in people.items()
        if str(k).strip() and str(v).strip()
    }
    pins["people"] = people_out
    return pins


def _pins_from_env() -> dict:
    raw = str(os.environ.get(PINS_ENV) or "").strip()
    if not raw:
        return {"people": {}}
    try:
        data = json.loads(raw)
    except json.JSONDecodeError:
        return {"people": {}}
    return _normalize_pins_dict(data)


def ensure_pins() -> dict:
    """Load PINs from data/secrets/pins.json and optional BOARD_PINS_JSON.

    BOARD_PINS_JSON wins when set (deploy / published-app overlay). Never invents
    or ships default credentials. A fresh tree with no secret file and no env
    overlay simply has no working PINs until an operator sets them.
    """
    pins = _normalize_pins_dict(_load_json(PINS_PATH, {}))
    env = _pins_from_env()
    people = dict(pins.get("people") or {})
    for key, pin in env.items():
        if key == "people":
            continue
        if pin:
            pins[key] = pin
    for pid, pin in (env.get("people") or {}).items():
        if pid and pin:
            people[pid] = pin
    pins["people"] = people
    return pins


def write_pins(pins: dict) -> None:
    """Persist a full pins payload (deploy bootstrap / tests)."""
    _save_pins(_normalize_pins_dict(pins))


def _login_wait(key: str, limit: int, now: float) -> str:
    hits = [t for t in _LOGIN_FAILS.get(key, []) if now - t < max(LOGIN_WINDOW_SEC, LOGIN_LOCKOUT_SEC)]
    _LOGIN_FAILS[key] = hits
    if len(hits) < limit:
        return ""
    oldest = hits[-limit]
    wait = int(LOGIN_LOCKOUT_SEC - (now - oldest)) + 1
    if wait <= 0:
        return ""
    return f"too many attempts — wait {wait}s"


def login_blocked(ip: str) -> str:
    """Return a lockout message when this IP or the process must wait."""
    key = str(ip or "").strip() or "unknown"
    now = time.monotonic()
    with _LOGIN_LOCK:
        ip_wait = _login_wait(key, LOGIN_MAX_FAILS, now)
        if ip_wait:
            return ip_wait
        # Shared counter so rotating source IPs cannot enumerate studio PINs.
        return _login_wait("global", LOGIN_MAX_FAILS * 4, now)


def note_login_fail(ip: str) -> None:
    key = str(ip or "").strip() or "unknown"
    now = time.monotonic()
    with _LOGIN_LOCK:
        for slot in (key, "global"):
            hits = [t for t in _LOGIN_FAILS.get(slot, []) if now - t < max(LOGIN_WINDOW_SEC, LOGIN_LOCKOUT_SEC)]
            hits.append(now)
            _LOGIN_FAILS[slot] = hits[-80:]


def clear_login_fails(ip: str) -> None:
    key = str(ip or "").strip() or "unknown"
    with _LOGIN_LOCK:
        _LOGIN_FAILS.pop(key, None)
        # Leave the global bucket: one success must not wipe a guessing run.


def _save_pins(pins: dict) -> None:
    payload = {k: v for k, v in pins.items() if k != "people"}
    people = pins.get("people") if isinstance(pins.get("people"), dict) else {}
    people_out = {
        str(k).strip(): str(v).strip()
        for k, v in people.items()
        if str(k).strip() and str(v).strip()
    }
    if people_out:
        payload["people"] = people_out
    _save_json(PINS_PATH, payload)


def parse_pin(raw) -> tuple[str | None, str]:
    pin = str(raw or "").strip()
    if not pin:
        return None, ""
    if not PIN_RE.fullmatch(pin):
        return None, "PIN must be 4–8 digits"
    return pin, ""


def effective_pin(person: dict | None) -> str:
    if not person:
        return ""
    pins = ensure_pins()
    pid = str(person.get("id") or "")
    personal = str((pins.get("people") or {}).get(pid) or "").strip()
    if personal:
        return personal
    key = ROLE_PIN_KEYS.get(str(person.get("role") or "").strip().lower(), "")
    return str(pins.get(key) or "").strip()


def set_person_pin(people: list[dict], person_id: str, pin: str) -> str:
    pin, err = parse_pin(pin)
    if err:
        return err
    if not pin:
        return ""
    person = person_by_id(people, person_id)
    if not person:
        return "not found"
    pins = ensure_pins()
    people_map = dict(pins.get("people") or {})
    people_map[str(person_id)] = pin
    pins["people"] = people_map
    role = str(person.get("role") or "")
    key = ROLE_PIN_KEYS.get(role, "")
    same = [p for p in people or [] if p.get("role") == role]
    if key and len(same) <= 1:
        pins[key] = pin
    if role == "client":
        email = str(person.get("email") or "").strip().lower()
        if email:
            pins[email] = pin
    _save_pins(pins)
    return ""


def drop_person_pin(person_id: str) -> None:
    pins = ensure_pins()
    people_map = dict(pins.get("people") or {})
    if str(person_id) not in people_map:
        return
    people_map.pop(str(person_id), None)
    pins["people"] = people_map
    _save_pins(pins)


def attach_pins(db: dict) -> dict:
    out = dict(db or {})
    out.pop("pushSubs", None)
    out["people"] = [dict(p, pin=effective_pin(p)) for p in (db or {}).get("people") or []]
    return out


def pin_unlocks(pin: str) -> bool:
    if pin_owner_roles(pin):
        return True
    got = str(pin or "").strip()
    for want in (ensure_pins().get("people") or {}).values():
        if _pin_eq(str(want or "").strip(), got):
            return True
    return False


def people_who_accept_pin(people: list[dict], pin: str) -> list[dict]:
    """Sit only people whose current PIN is this one. A personal PIN drops the role PIN."""
    got = str(pin or "").strip()
    if not got:
        return []
    personal = ensure_pins().get("people") or {}
    hits = []
    for person in people or []:
        pid = str(person.get("id") or "")
        want = str(personal.get(pid) or "").strip()
        if want:
            if _pin_eq(want, got):
                hits.append(person)
        elif pin_ok_for_role(str(person.get("role") or ""), got):
            hits.append(person)
    return hits


def pin_rank(pin: str) -> str:
    for owner in RANK_PIN_OWNERS:
        if pin_ok_for_role(owner, pin):
            return owner
    return ""


def _pin_eq(want: str, got: str) -> bool:
    if not want or not got or len(want) != len(got):
        return False
    acc = 0
    for a, b in zip(want.encode("utf-8"), got.encode("utf-8")):
        acc |= a ^ b
    return acc == 0


def pin_ok(email: str, pin: str) -> bool:
    want = ensure_pins().get(str(email or "").strip().lower(), "")
    return _pin_eq(want, str(pin or "").strip())


def pin_ok_for_role(role: str, pin: str) -> bool:
    key = ROLE_PIN_KEYS.get(str(role or "").strip().lower(), "")
    want = ensure_pins().get(key, "")
    return _pin_eq(want, str(pin or "").strip())


def pin_owner_roles(pin: str, people: list[dict] | None = None) -> tuple[str, ...]:
    """Roles this PIN may sit as. Rank PINs open the desks below. Personal PINs sit that person only."""
    rank = pin_rank(pin)
    if rank:
        return PIN_OPENS.get(rank, (rank,))
    if people is not None:
        unlocked: list[str] = []
        seen: set[str] = set()
        for person in people_who_accept_pin(people, pin):
            role = str(person.get("role") or "")
            if role and role not in seen:
                seen.add(role)
                unlocked.append(role)
        return tuple(unlocked)
    unlocked: list[str] = []
    seen: set[str] = set()

    def add_owner(owner: str) -> None:
        for role in PIN_OPENS.get(owner, (owner,)):
            if role not in seen:
                seen.add(role)
                unlocked.append(role)

    for owner in ("designer", "art_director", "programmer"):
        if pin_ok_for_role(owner, pin):
            add_owner(owner)
    return tuple(unlocked)


def resolve_studio_login(
    people: list[dict],
    pin: str,
    door_role: str = "",
    seat_id: str | None = None,
    *,
    pinless: bool = False,
) -> dict:
    """Sit the door you clicked, if this PIN ranks high enough to open it."""
    door = str(door_role or "").strip()
    # Pinless (canary test): ignore whatever was typed — seat click is enough.
    if pinless:
        if not door:
            return {"error": "pick a seat"}
        matches = people_for_roles(people, (door,))
        if not matches:
            return {"error": "no seat for this login"}
        if seat_id:
            person = person_by_id(people, seat_id)
            allowed = {str(p.get("id") or "") for p in matches}
            if not person or str(person.get("id") or "") not in allowed:
                return {"error": "wrong login or PIN"}
            if str(person.get("role") or "") != door:
                return {"error": "wrong login or PIN"}
            return {"person": person}
        if len(matches) == 1:
            return {"person": matches[0]}
        return {"needSeat": True, "seats": [seat_payload(p) for p in matches]}
    rank = pin_rank(pin)
    if rank:
        unlocked = PIN_OPENS.get(rank, (rank,))
        if door:
            if door not in unlocked:
                return {"error": "this PIN cannot open this seat"}
            roles = (door,)
        else:
            roles = unlocked
        matches = people_for_roles(people, roles)
    else:
        accepts = people_who_accept_pin(people, pin)
        unlocked = pin_owner_roles(pin, people)
        if not unlocked:
            return {"error": "wrong login or PIN"}
        if door:
            if door not in unlocked:
                return {"error": "this PIN cannot open this seat"}
            matches = [p for p in accepts if p.get("role") == door]
        else:
            matches = accepts
    if not matches:
        return {"error": "no seat for this login"}
    if seat_id:
        person = person_by_id(people, seat_id)
        allowed = {str(p.get("id") or "") for p in matches}
        if not person or str(person.get("id") or "") not in allowed:
            return {"error": "wrong login or PIN"}
        if door and str(person.get("role") or "") != door:
            return {"error": "wrong login or PIN"}
        return {"person": person}
    if len(matches) == 1:
        return {"person": matches[0]}
    return {"needSeat": True, "seats": [seat_payload(p) for p in matches]}


def seat_payload(person: dict) -> dict:
    role = str(person.get("role") or "")
    return {
        "id": person.get("id"),
        "name": person.get("name") or "",
        "role": role,
        "label": ROLE_SHORT.get(role, role),
    }


def _sessions() -> dict:
    raw = _load_json(SESSIONS_PATH, {})
    return raw if isinstance(raw, dict) else {}


def _save_sessions(rows: dict) -> None:
    if len(rows) > MAX_SESSIONS:
        ordered = sorted(rows.items(), key=lambda kv: str((kv[1] or {}).get("at") or ""))
        rows = dict(ordered[-MAX_SESSIONS:])
    _save_json(SESSIONS_PATH, rows)


ROLE_EMAIL = {
    "finance": "dmytro@lisenbart.games",
    "manager": "anastasiia@lisenbart.games",
    "teamlead": "lisenbart.games@gmail.com",
    "designer": "lisenbart.games@gmail.com",
    "art_director": "lisenbart.games@gmail.com",
    "programmer": "lisenbart.games@gmail.com",
    "client": CLIENT_EMAIL,
}

def email_for_person(person: dict | None) -> str:
    if not person:
        return ""
    if str(person.get("role") or "") == "client":
        email = str(person.get("email") or "").strip().lower()
        if is_client_email(email):
            return email
    return ROLE_EMAIL.get(str(person.get("role") or ""), "")


def studio_roster(people: list[dict]) -> dict:
    designers = []
    for person in people or []:
        if person.get("role") != "designer":
            continue
        try:
            order = int(person.get("payOrder") or 99)
        except (TypeError, ValueError):
            order = 99
        designers.append(
            {
                "id": person.get("id"),
                "name": person.get("name") or "",
                "role": "designer",
                "payOrder": order,
            }
        )
    designers.sort(key=lambda row: (int(row.get("payOrder") or 99), str(row.get("name") or "").lower()))
    for row in designers:
        row.pop("payOrder", None)
    return {"studio": [dict(item) for item in STUDIO_ROLES], "designers": designers}


def people_for_role(people: list[dict], role: str) -> list[dict]:
    want = str(role or "").strip()
    return [p for p in people or [] if p.get("role") == want]


def people_for_roles(people: list[dict], roles) -> list[dict]:
    want = {str(r).strip() for r in (roles or []) if r}
    picked = [p for p in people or [] if p.get("role") in want]

    def key(person: dict):
        role = str(person.get("role") or "")
        try:
            order = int(person.get("payOrder") or 99)
        except (TypeError, ValueError):
            order = 99
        return (ROLE_SEAT_ORDER.get(role, 9), order, str(person.get("name") or "").lower())

    return sorted(picked, key=key)


def person_by_id(people: list[dict], seat_id: str) -> dict | None:
    want = str(seat_id or "")
    if not want:
        return None
    for person in people or []:
        if str(person.get("id") or "") == want:
            return person
    return None


def seats_for(email: str, people: list[dict]) -> list[dict]:
    role = LOCK_ROLE.get(str(email or "").strip().lower())
    if role:
        picked = [p for p in people if p.get("role") == role]
    else:
        picked = [
            p
            for p in people
            if p.get("role") in {"teamlead", "designer", "art_director", "programmer"}
        ]
    out = []
    for person in picked:
        out.append(
            {
                "id": person.get("id"),
                "name": person.get("name") or "",
                "role": person.get("role") or "",
            }
        )
    return out


def pick_seat(email: str, people: list[dict], seat_id: str | None) -> dict | None:
    seats = seats_for(email, people)
    if not seats:
        return None
    if seat_id:
        for row in seats:
            if str(row.get("id") or "") == str(seat_id):
                return row
    return seats[0]


def create_session(email: str, seat: dict, *, owner_auth: bool = False) -> str:
    token = secrets.token_urlsafe(32)
    rows = _sessions()
    email = str(email).strip().lower()
    role = str(seat.get("role") or "")
    row = {
        "email": email,
        "seatId": seat.get("id"),
        "role": role,
        "personId": seat.get("id"),
        "at": utc_now(),
    }
    if role == "finance":
        row["homeRole"] = "finance"
        row["homeSeatId"] = str(seat.get("id") or "")
    if owner_auth:
        row["ownerAuth"] = True
        row["homeRole"] = "finance"
        if not row.get("homeSeatId"):
            row["homeSeatId"] = str(seat.get("id") or "")
    cid = client_io.of_email(email)
    if cid:
        row["clientId"] = cid
    rows[token] = row
    _save_sessions(rows)
    return token


def drop_session(token: str) -> None:
    if not token:
        return
    rows = _sessions()
    if token in rows:
        rows.pop(token, None)
        _save_sessions(rows)


def session_of(token: str) -> dict | None:
    if not token:
        return None
    row = _sessions().get(token)
    if not isinstance(row, dict) or not row.get("email"):
        return None
    return row


def finance_can_hop(sess: dict | None) -> bool:
    """DL may sit any studio seat without PIN (desk hop)."""
    if not sess:
        return False
    if str(sess.get("homeRole") or "") == "finance":
        return True
    if str(sess.get("role") or "") == "finance":
        return True
    email = str(sess.get("email") or "").strip().lower()
    return LOCK_ROLE.get(email) == "finance"


def studio_can_hop(sess: dict | None) -> bool:
    """Who may desk-hop. Local pinless / published canary: any studio seat. Live: DL only."""
    if not sess:
        return False
    try:
        import board_env

        open_hop = bool(board_env.pinless_on() or board_env.published_on())
    except Exception:
        open_hop = False
    if open_hop:
        role = str(sess.get("role") or "")
        home = str(sess.get("homeRole") or "")
        return role in STUDIO_ROLE_IDS or home in STUDIO_ROLE_IDS
    return finance_can_hop(sess)


def hop_seat(token: str, people: list[dict], seat_id: str) -> tuple[dict | None, str]:
    """Desk-hop into another studio person. Clients are refused."""
    row = session_of(token)
    if not row:
        return None, "sign in"
    if not studio_can_hop(row):
        return None, "finance only"
    person = person_by_id(people, seat_id)
    if not person:
        return None, "no seat"
    role = str(person.get("role") or "")
    if role == "client" or role not in STUDIO_ROLE_IDS:
        return None, "studio seats only"
    # Published host: only a DL / owner session may hop into finance.
    try:
        import board_env

        published = bool(board_env.published_on())
    except Exception:
        published = False
    if published and role == "finance" and not finance_can_hop(row):
        return None, "DL seat is for the board owner"
    rows = _sessions()
    cur = dict(rows.get(token) or row)
    if not cur.get("homeRole"):
        # Remember the seat we signed in as (DL on live; any studio role on pinless).
        cur["homeRole"] = str(cur.get("role") or "")
        cur["homeSeatId"] = str(cur.get("seatId") or cur.get("personId") or "")
        if cur["homeRole"] == "finance" and not cur.get("homeSeatId"):
            home = next((p for p in people or [] if p.get("role") == "finance"), None)
            if home:
                cur["homeSeatId"] = str(home.get("id") or "")
    cur.update(
        {
            "seatId": person.get("id"),
            "role": role,
            "personId": person.get("id"),
            "at": utc_now(),
        }
    )
    # Keep the mailbox so hop permission survives across seats.
    if not cur.get("email"):
        cur["email"] = row.get("email")
    rows[token] = cur
    _save_sessions(rows)
    return cur, ""


def cookie_header(token: str, *, clear: bool = False, secure: bool = False) -> str:
    if clear:
        parts = [f"{COOKIE}=", "Path=/", "Max-Age=0", "HttpOnly", "SameSite=Lax"]
        if secure:
            parts.append("Secure")
        return "; ".join(parts)
    parts = [f"{COOKIE}={token}", "Path=/", "Max-Age=2592000", "HttpOnly", "SameSite=Lax"]
    if secure:
        parts.append("Secure")
    return "; ".join(parts)


def token_from_header(cookie_header_value: str) -> str:
    jar = SimpleCookie()
    try:
        jar.load(cookie_header_value or "")
    except (KeyError, ValueError):
        return ""
    morsel = jar.get(COOKIE)
    return (morsel.value if morsel else "") or ""


def _reverse_host(ip: str, timeout: float = 0.8) -> str:
    found = [""]

    def run() -> None:
        try:
            found[0] = str(socket.gethostbyaddr(ip)[0] or "").strip().rstrip(".").lower()
        except (OSError, socket.error, ValueError):
            found[0] = ""

    thread = threading.Thread(target=run, daemon=True)
    thread.start()
    thread.join(timeout)
    return found[0]


def place_from_host(host: str) -> dict:
    host = str(host or "").strip().lower().rstrip(".")
    if not host:
        return {"country": "", "isp": ""}
    try:
        ipaddress.ip_address(host)
        return {"country": "", "isp": ""}
    except ValueError:
        pass
    for suffix, country, isp in HOST_PLACES:
        if host == suffix or host.endswith("." + suffix):
            return {"country": country, "isp": isp}
    labels = [part for part in host.split(".") if part]
    if len(labels) >= 2 and labels[-2:] == ["co", "il"]:
        brand = labels[-3] if len(labels) >= 3 and labels[-3] not in _HOST_SKIP else ""
        return {
            "country": "Israel",
            "isp": brand.replace("-", " ").title() if brand else "",
        }
    tld = labels[-1] if labels else ""
    country = TLD_COUNTRY.get(tld, "")
    brand = ""
    for part in reversed(labels[:-1]):
        if part in _HOST_SKIP or part.replace("-", "").isdigit():
            continue
        brand = part
        break
    return {
        "country": country,
        "isp": brand.replace("-", " ").title() if brand else "",
    }


def lookup_ip_place(ip: str) -> dict:
    ip = str(ip or "").strip()
    cached = _IP_PLACE_CACHE.get(ip)
    if cached is not None:
        return dict(cached)
    place = {"host": "", "country": "", "isp": ""}
    if not ip:
        _IP_PLACE_CACHE[ip] = place
        return dict(place)
    try:
        addr = ipaddress.ip_address(ip.split("%", 1)[0])
    except ValueError:
        _IP_PLACE_CACHE[ip] = place
        return dict(place)
    if addr.is_private or addr.is_loopback or addr.is_link_local or addr.is_reserved or addr.is_multicast:
        place = {"host": "", "country": "", "isp": "local"}
        _IP_PLACE_CACHE[ip] = place
        return dict(place)
    host = _reverse_host(ip)
    parsed = place_from_host(host)
    place = {
        "host": host[:120],
        "country": str(parsed.get("country") or "")[:40],
        "isp": str(parsed.get("isp") or "")[:60],
    }
    _IP_PLACE_CACHE[ip] = place
    return dict(place)


def _public_visit(row: dict) -> dict:
    cid = str(row.get("clientId") or "").strip().lower()
    if cid not in client_io.CLIENTS:
        cid = client_io.parse_login(row.get("login") or "") or client_io.SUPERPLAY
    return {
        "at": str(row.get("at") or ""),
        "login": str(row.get("login") or client_io.label(cid)),
        "clientId": cid,
        "ip": str(row.get("ip") or ""),
        "ua": str(row.get("ua") or ""),
        "host": str(row.get("host") or "")[:120],
        "country": str(row.get("country") or "")[:40],
        "isp": str(row.get("isp") or "")[:60],
    }


def record_client_visit(*, login: str = "", ip: str = "", ua: str = "", client_id: str = "") -> None:
    ip = str(ip or "").strip()[:80]
    place = lookup_ip_place(ip)
    cid = client_io.norm(client_id) if client_id else client_io.parse_login(login) or client_io.SUPERPLAY
    row = {
        "at": utc_now(),
        "login": client_io.label(cid),
        "clientId": cid,
        "ip": ip,
        "ua": str(ua or "").strip()[:180],
        "host": str(place.get("host") or "")[:120],
        "country": str(place.get("country") or "")[:40],
        "isp": str(place.get("isp") or "")[:60],
    }
    try:
        with _VISITS_LOCK:
            rows = _load_json(VISITS_PATH, [])
            if not isinstance(rows, list):
                rows = []
            rows.insert(0, row)
            _save_json(VISITS_PATH, rows[:MAX_VISITS])
    except OSError:
        return


def client_visits(client_id: str = "") -> list:
    with _VISITS_LOCK:
        rows = _load_json(VISITS_PATH, [])
    if not isinstance(rows, list):
        return []
    out = []
    dirty = False
    enriched = 0
    for row in rows:
        if not isinstance(row, dict):
            continue
        item = _public_visit(row)
        needs_place = bool(item["ip"]) and not item["country"] and not item["isp"]
        if needs_place and enriched < MAX_PLACE_ENRICH:
            place = lookup_ip_place(item["ip"])
            item["host"] = str(place.get("host") or item["host"] or "")[:120]
            item["country"] = str(place.get("country") or "")[:40]
            item["isp"] = str(place.get("isp") or "")[:60]
            row["host"] = item["host"]
            row["country"] = item["country"]
            row["isp"] = item["isp"]
            dirty = True
            enriched += 1
        if client_id and item.get("clientId") != client_io.norm(client_id):
            continue
        out.append(item)
    if dirty:
        try:
            with _VISITS_LOCK:
                _save_json(VISITS_PATH, rows[:MAX_VISITS])
        except OSError:
            pass
    return out


def client_state(db: dict, sess: dict | None = None) -> dict:
    import excel_io
    import playtika_bank

    meta = db.get("meta") or {}
    cid = client_id_of_session(sess) or client_io.SUPERPLAY
    people = [
        {
            "id": p.get("id"),
            "name": p.get("name") or client_io.label(cid),
            "role": "client",
            "email": p.get("email") or client_io.email_of(cid),
            "clientId": cid,
        }
        for p in db.get("people") or []
        if p.get("role") == "client" and (client_io.of_email(p.get("email") or "") or client_io.SUPERPLAY) == cid
    ]
    # Playtika prepaid bank: client sees project hours. SuperPlay / Slotomania stay name+status only.
    show_hours = cid == client_io.PLAYTIKA
    tasks = []
    for t in client_io.tasks_for(db, cid):
        row = {
            "id": t.get("id"),
            "name": t.get("name"),
            "line": t.get("line"),
            "department": t.get("department") or ("MGX" if show_hours else "Playables"),
            "game": t.get("game"),
            "month": t.get("month"),
            "studioStatus": t.get("studioStatus") or "new",
            "clientId": cid,
        }
        if show_hours:
            row["hours"] = excel_io.client_hours(t)
            row["shifts"] = 0
            lengths = excel_io.length_hours_entries(t)
            if lengths:
                row["lengthHours"] = lengths
        tasks.append(row)
    out = {
        "meta": {key: meta.get(key) for key in CLIENT_META},
        "people": people,
        "tasks": tasks,
        "events": [],
        "clientId": cid,
    }
    if show_hours:
        out["playtikaBank"] = playtika_bank.hours_public(
            playtika_bank.snapshot(db, str(meta.get("month") or ""))
        )
    return out


PAY_PEOPLE_KEYS = ("rates", "rateUsd", "iban", "bankCard", "taxId", "legalName", "bank", "pin", "fop")


def view_state(db: dict, sess: dict | None) -> dict:
    if not sess:
        return {"error": "sign in"}
    if is_client_session(sess):
        return client_state(db, sess)
    if sess.get("role") == "finance":
        out = attach_pins(db)
        out["superplayVisits"] = client_visits(client_io.SUPERPLAY)
        out["playtikaVisits"] = client_visits(client_io.PLAYTIKA)
        out["slotomaniaVisits"] = client_visits(client_io.SLOTOMANIA)
        return out
    people = []
    for person in db.get("people") or []:
        row = {key: val for key, val in person.items() if key not in PAY_PEOPLE_KEYS}
        people.append(row)
    tasks = []
    for task in db.get("tasks") or []:
        row = dict(task)
        dept = str(row.get("department") or row.get("direction") or "").lower()
        if dept.startswith("play"):
            row.pop("producerHours", None)
            row.pop("studioBuffer", None)
            row["hours"] = playables_io.crew_hours(task)
        # Board Paid chip needs crewPaid for LP/AD/DEV/MD; only the per-person map stays DL-only.
        row.pop("crewPaidPeople", None)
        if "crewPaid" in row:
            row["crewPaid"] = bool(row.get("crewPaid"))
        tasks.append(row)
    if str(sess.get("role") or "") == "teamlead":
        from system.work import lead_can_see_task

        pid = str(sess.get("personId") or sess.get("seatId") or "")
        lead = next((p for p in db.get("people") or [] if str(p.get("id") or "") == pid), None)
        tasks = [t for t in tasks if lead_can_see_task(lead, t, db)]
    out = dict(db)
    out.pop("pushSubs", None)
    out["people"] = people
    out["tasks"] = tasks
    meta = dict(out.get("meta") or {})
    meta.pop("fopActs", None)
    out["meta"] = meta
    return out
