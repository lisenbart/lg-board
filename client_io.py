"""Studio clients: SuperPlay, Playtika, Slotomania. Login is the client name, not a person's name."""
from __future__ import annotations

import copy
import re
import unicodedata
from datetime import datetime, timezone

SUPERPLAY = "superplay"
PLAYTIKA = "playtika"
SLOTOMANIA = "slotomania"
# Builtin client ids — seed SPECS. Live overlays / custom clients live in
# db.meta.clientCabinets. Read path is always spec() / registry(), never SPECS alone.
CLIENTS = (SUPERPLAY, PLAYTIKA, SLOTOMANIA)
BUILTIN_IDS = CLIENTS
LABELS = {SUPERPLAY: "SuperPlay", PLAYTIKA: "Playtika", SLOTOMANIA: "Slotomania"}
EMAILS = {
    SUPERPLAY: "superplay@lg-board",
    PLAYTIKA: "playtika@lg-board",
    SLOTOMANIA: "slotomania@lg-board",
}
PATHS = {SUPERPLAY: "/superplay", PLAYTIKA: "/playtika", SLOTOMANIA: "/slotomania"}

# One record per builtin client. Custom cabinets merge on top via load_cabinets + spec().
# Front CLIENTS in app.js is a temporary mirror until the desk reads /api/system/registry.
# Playtika MGX is prepaid hours at $35. Slotomania stays Playables quote/PO.
SPECS = {
    SUPERPLAY: {
        "id": SUPERPLAY,
        "label": "SuperPlay",
        "boardLabel": {"mgx": "SUPERPLAY MGX", "playables": "SUPERPLAY Playables"},
        "directions": ("mgx", "playables"),
        "lines": {"mgx": ("DX", "DD"), "playables": ("DX", "DD", "DS", "DM")},
        "rates": {"mgx": 35.0, "playables": 40.0},
        "money": "month_end",
        "lineDefault": {"mgx": "DD", "playables": "DS"},
        "excelKind": "tracker",
    },
    PLAYTIKA: {
        "id": PLAYTIKA,
        "label": "Playtika",
        "boardLabel": {"mgx": "PLAYTIKA MGX"},
        "directions": ("mgx",),
        # Real Drive lines (not SuperPlay DD/DX). Packs land straight in the line folder.
        "lines": {"mgx": ("SGH", "JPT")},
        "rates": {"mgx": 35.0},
        # Prepaid hour bank: client orders N hours, tasks debit the pool, Left warns when low.
        "money": "prepaid_hours",
        "lineDefault": {"mgx": "SGH"},
        "excelKind": "hours",
        "driveRoot": "https://drive.google.com/drive/folders/0AIKDkrAUwPYfUk9PVA",
        "driveDocs": "https://drive.google.com/drive/folders/1gfeebUL5mFmbDnWCJz3KYLZhF0szm5Fc",
        "driveCalc": "https://drive.google.com/drive/folders/1Tpup_dN5I181iQ3-HHD0tn1Vkpt7UxAd",
        # Line folder ids on the Playtika shared drive — no 10_October / DD layer.
        "driveLines": {
            "SGH": "https://drive.google.com/drive/folders/17BSvDUQeMP-4uQ2yCBk4NQSfFAr0KhAt",
            "JPT": "https://drive.google.com/drive/folders/1wT_dU-5hA6m2SQu9JFbFwXhBDGDSO4Xe",
        },
    },
    SLOTOMANIA: {
        "id": SLOTOMANIA,
        "label": "Slotomania",
        "boardLabel": {"playables": "SLOTOMANIA Playables"},
        "directions": ("playables",),
        "lines": {"playables": ("SL",)},
        "rates": {"playables": 40.0},
        "money": "quote_po",
        "lineDefault": {"playables": "SL"},
        "excelKind": "hours",
    },
}


def _primary_rate(row: dict) -> float:
    """One fallback $/h per client (prefer playables, else first rate in SPECS)."""
    rates = (row or {}).get("rates") or {}
    for key in ("playables", "mgx"):
        if key in rates:
            try:
                return float(rates[key])
            except (TypeError, ValueError):
                continue
    for raw in rates.values():
        try:
            return float(raw)
        except (TypeError, ValueError):
            continue
    return 40.0


# Derived from SPECS so RATE_USD cannot drift from the Client registry.
RATE_USD = {cid: _primary_rate(SPECS[cid]) for cid in CLIENTS}

# Live overlays from db.meta.clientCabinets (DL Finance Client cabinet).
_CABINETS: dict[str, dict] = {}
MONEY_KINDS = ("month_end", "prepaid_hours", "quote_po")
CABINET_FIELDS = (
    "label",
    "money",
    "excelKind",
    "driveRoot",
    "driveDocs",
    "driveCalc",
    "login",
    "pin",
    "archived",
    "directions",
    "rates",
    "lines",
    "lineDefault",
    "boardLabel",
    "aliases",
    "driveLines",
)

# Fold spaces / hyphens. Keep letters so "SuperPlay" and "слотоманія" both match.
_LOGIN_KEEP = re.compile(r"[^\w]+", re.UNICODE)
_ALIASES = {
    "superplay": SUPERPLAY,
    "sp": SUPERPLAY,
    "суперплей": SUPERPLAY,
    "playtika": PLAYTIKA,
    "playtica": PLAYTIKA,  # typo from first ship
    "плейтіка": PLAYTIKA,
    "плейтика": PLAYTIKA,
    "slotomania": SLOTOMANIA,
    "sloto": SLOTOMANIA,
    "slm": SLOTOMANIA,
    "слотоманія": SLOTOMANIA,
    "слотомания": SLOTOMANIA,
}

SLOTOMANIA_PERSON = {
    "id": "client-slotomania",
    "name": "Slotomania",
    "role": "client",
    "email": EMAILS[SLOTOMANIA],
    "color": "#323338",
    "jobTitle": "Client",
    "directions": ["playables"],
    "rates": {},
    "clientId": SLOTOMANIA,
}

PLAYTIKA_PERSON = {
    "id": "client-playtika",
    "name": "Playtika",
    "role": "client",
    "email": EMAILS[PLAYTIKA],
    "color": "#1d4ed8",
    "jobTitle": "Client",
    "directions": ["mgx"],
    "rates": {},
    "clientId": PLAYTIKA,
}

# October 2026 board hours vs quoted hours. Quote is the Playtika money number.
OCTOBER_TASKS = (
    {
        "id": "t-sl-1",
        "name": "Snakes and Ladders",
        "line": "SL",
        "department": "Playables",
        "clientId": SLOTOMANIA,
        "game": "Snakes and Ladders",
        "shifts": 0,
        "hours": 32.0,
        "assigneeHours": 12.0,
        "producerHours": 32.0,
        "programmerId": "programmer1",
        "programmerHours": 20.0,
        "motionId": "",
        "motionHours": 0,
        "deadline": "",
        "urgent": False,
        "month": "2026-10",
        "excelStatus": "wip",
        "studioStatus": "wip",
        "mondayStatus": "WIP",
        "assigneeId": "artdir2",
        "help": [],
        "programmerHelp": [],
        "studioBuffer": 0,
        "brief": "",
        "folderUrl": "https://drive.google.com/drive/folders/17zmquJV3TXXvnKC7YHdxewTAH3UfTOr6",
        "docUrl": "",
        "resultUrl": "",
        "source": "portal",
        "quoteHours": 37.0,
        "quoteAmount": 1480.0,
        "quoteNumber": "46296",
        "quoteDate": "2026-10-01",
        "quoteStatus": "sent",
        "hoursApproved": True,
        "poNumber": "PO12020628",
        "invoiceStatus": "invoiced",
        "invoiceNumber": "11/02_01",
        "invoiceDate": "2026-11-02",
        "invoiceAmount": 1480.0,
        "invoiceHours": 37.0,
        "quoteUrl": "https://drive.google.com/file/d/1DOmxWHBP8o8HS-hlFROGqOg4I0G23MPE/view",
        "invoiceUrl": "https://drive.google.com/file/d/1tRAE-Qo24lebDxAnlVw23YOCiNuF40P8/view",
        "invoiceDocUrl": "https://docs.google.com/document/d/1s36dFrX2wtDMsBeMSqzTXA0QIgyP_d7O/edit",
        "activity": [
            {"at": "2026-10-01T09:00:00Z", "text": "Quote 46296 sent · 37 h × $40 = $1480. Board hours 32."},
            {"at": "2026-11-02T12:00:00Z", "text": "Invoice 11/02_01 · PO12020628 · $1480 / 37 h"},
        ],
    },
    {
        "id": "t-sl-2",
        "name": "Battle Ship",
        "line": "SL",
        "department": "Playables",
        "clientId": SLOTOMANIA,
        "game": "Battle Ship",
        "shifts": 0,
        "hours": 44.0,
        "assigneeHours": 10.0,
        "producerHours": 44.0,
        "programmerId": "programmer1",
        "programmerHours": 24.0,
        "motionId": "designer3",
        "motionHours": 10.0,
        "deadline": "",
        "urgent": False,
        "month": "2026-10",
        "excelStatus": "wip",
        "studioStatus": "wip",
        "mondayStatus": "WIP",
        "assigneeId": "artdir1",
        "help": [],
        "programmerHelp": [],
        "studioBuffer": 0,
        "brief": "",
        "folderUrl": "https://drive.google.com/drive/folders/1GlNzpKdsT7rB-g_NW3m8VRaP5heoPARp",
        "docUrl": "",
        "resultUrl": "",
        "source": "portal",
        "quoteHours": 49.0,
        "quoteAmount": 1960.0,
        "quoteNumber": "46324",
        "quoteDate": "2026-09-29",
        "quoteStatus": "sent",
        "hoursApproved": True,
        "poNumber": "PO12020627",
        "invoiceStatus": "invoiced",
        "invoiceNumber": "11/02_02",
        "invoiceDate": "2026-11-02",
        "invoiceAmount": 1960.0,
        "invoiceHours": 49.0,
        "quoteUrl": "https://drive.google.com/file/d/1VxlBXPAcQU1sCRHGgubMfZScNYedyK64/view",
        "invoiceUrl": "https://drive.google.com/file/d/1_ATo6w5qo_BWx5UFnTVYeSVUOZb8BfiZ/view",
        "invoiceDocUrl": "https://docs.google.com/document/d/1Yq_tOss6TGlJ4PKPSCAYmbA-JYokQREz/edit",
        "activity": [
            {"at": "2026-09-29T09:00:00Z", "text": "Quote 46324 sent · 49 h × $40 = $1960. Board hours 44."},
            {"at": "2026-11-02T12:00:00Z", "text": "Invoice 11/02_02 · PO12020627 · $1960 / 49 h"},
        ],
    },
    {
        "id": "t-sl-3",
        "name": "Coin Cruiser",
        "line": "SL",
        "department": "Playables",
        "clientId": SLOTOMANIA,
        "game": "Coin Cruiser",
        "shifts": 0,
        "hours": 43.0,
        "assigneeHours": 10.0,
        "producerHours": 43.0,
        "programmerId": "programmer1",
        "programmerHours": 18.0,
        "motionId": "designer3",
        "motionHours": 15.0,
        "deadline": "",
        "urgent": False,
        "month": "2026-10",
        "excelStatus": "wip",
        "studioStatus": "wip",
        "mondayStatus": "WIP",
        "assigneeId": "artdir2",
        "help": [],
        "programmerHelp": [],
        "studioBuffer": 0,
        "brief": "",
        "folderUrl": "https://drive.google.com/drive/folders/1z8zpDjMnysSaft_pKjjtunAMxPxx6c_x",
        "docUrl": "",
        "resultUrl": "",
        "source": "portal",
        "quoteHours": 43.0,
        "quoteAmount": 1720.0,
        "quoteNumber": "46324",
        "quoteDate": "2026-10-29",
        "quoteStatus": "sent",
        "hoursApproved": True,
        "poNumber": "PO12020940",
        "invoiceStatus": "invoiced",
        "invoiceNumber": "11/25",
        "invoiceDate": "2026-11-25",
        "invoiceAmount": 1720.0,
        "invoiceHours": 43.0,
        "quoteUrl": "https://drive.google.com/file/d/1v-a0QbbLwDbE_BRoBfV1eqT3QKQ_vLR-/view",
        "invoiceUrl": "https://drive.google.com/file/d/1RVa_bWc_hz-Jcp6txOd96hZXdkX7D3xd/view",
        "invoiceDocUrl": "https://docs.google.com/document/d/1mHx5PqLdsT5gV7_M-uFeD6nLQ0mJmALd/edit",
        "activity": [
            {"at": "2026-10-29T09:00:00Z", "text": "Quote 46324 sent · 43 h × $40 = $1720."},
            {"at": "2026-11-25T12:00:00Z", "text": "Invoice 11/25 · PO12020940 · $1720 / 43 h"},
        ],
    },
    {
        "id": "t-sl-4",
        "name": "Characters Playable",
        "line": "SL",
        "department": "Playables",
        "clientId": SLOTOMANIA,
        "game": "Characters",
        "shifts": 0,
        "hours": 44.0,
        "assigneeHours": 19.0,
        "producerHours": 44.0,
        "programmerId": "programmer1",
        "programmerHours": 20.0,
        "motionId": "designer3",
        "motionHours": 5.0,
        "deadline": "",
        "urgent": False,
        "month": "2026-10",
        "excelStatus": "wip",
        "studioStatus": "new",
        "mondayStatus": "Ready",
        "assigneeId": "artdir1",
        "help": [],
        "programmerHelp": [],
        "studioBuffer": 0,
        "brief": "",
        "folderUrl": "",
        "docUrl": "",
        "resultUrl": "",
        "source": "portal",
        "quoteHours": 44.0,
        "quoteAmount": 1760.0,
        "quoteNumber": "46324",
        "quoteDate": "2026-10-29",
        "quoteStatus": "sent",
        "hoursApproved": False,
        "poNumber": "",
        "invoiceStatus": "",
        "activity": [{"at": "2026-10-29T09:05:00Z", "text": "Quote 46324 sent · 44 h × $40 = $1760. Hours not yet approved."}],
    },
)


def _fold_login(raw: str) -> str:
    text = unicodedata.normalize("NFKC", str(raw or "")).strip().lower()
    text = _LOGIN_KEEP.sub("", text)
    return text.replace("_", "")


def parse_login(raw: str) -> str:
    """Return superplay / playtika / slotomania, or empty if the Login field is not a client name."""
    folded = _fold_login(raw)
    hit = _ALIASES.get(folded, "")
    if hit:
        return hit
    for cid, row in _CABINETS.items():
        login = _fold_login(row.get("login") or row.get("label") or "")
        if login and login == folded:
            return str(cid)
        for alias in row.get("aliases") or []:
            if _fold_login(alias) == folded:
                return str(cid)
    return ""


def load_cabinets(db: dict | None) -> dict:
    """Refresh in-memory client cabinet overlays from db.meta.clientCabinets."""
    global _CABINETS
    raw = ((db or {}).get("meta") or {}).get("clientCabinets")
    _CABINETS = {str(k).strip().lower(): dict(v) for k, v in (raw or {}).items() if str(k).strip() and isinstance(v, dict)}
    return _CABINETS


def known_ids() -> set[str]:
    return set(CLIENTS) | set(_CABINETS)


def visible_ids() -> list[str]:
    """Client cabinets that still show in the studio sidebar / boards."""
    out: list[str] = []
    for cid in CLIENTS:
        if not (_CABINETS.get(cid) or {}).get("archived"):
            out.append(cid)
    for cid in sorted(_CABINETS):
        if cid in out:
            continue
        if (_CABINETS.get(cid) or {}).get("archived"):
            continue
        out.append(cid)
    return out


def _blank_spec(cid: str, label: str = "") -> dict:
    name = str(label or cid).strip() or str(cid).title()
    return {
        "id": cid,
        "label": name,
        "boardLabel": {"mgx": f"{name.upper()} MGX"},
        "directions": ("mgx",),
        "lines": {"mgx": ("DD",)},
        "rates": {"mgx": 35.0},
        "money": "month_end",
        "lineDefault": {"mgx": "DD"},
        "excelKind": "hours",
    }


def _slug_client_id(label: str) -> str:
    text = _fold_login(label)
    text = re.sub(r"[^a-z0-9]+", "", text)
    return text[:32] or "client"


def spec(client_id: str) -> dict:
    cid = str(client_id or "").strip().lower()
    if cid not in known_ids():
        cid = norm(client_id)
    if cid in SPECS:
        out = copy.deepcopy(SPECS[cid])
    else:
        cab = _CABINETS.get(cid) or {}
        out = _blank_spec(cid, str(cab.get("label") or cid))
    overlay = _CABINETS.get(cid) or {}
    if not overlay:
        return out
    for key in ("label", "money", "excelKind", "driveRoot", "driveDocs", "driveCalc", "login", "pin"):
        if overlay.get(key) not in (None, ""):
            out[key] = overlay[key]
    if "archived" in overlay:
        out["archived"] = bool(overlay.get("archived"))
    if overlay.get("directions"):
        dirs = tuple(str(d).strip().lower() for d in overlay["directions"] if str(d).strip())
        if dirs:
            out["directions"] = dirs
    if isinstance(overlay.get("rates"), dict) and overlay["rates"]:
        rates = dict(out.get("rates") or {})
        for d, n in overlay["rates"].items():
            try:
                rates[str(d)] = float(n)
            except (TypeError, ValueError):
                continue
        out["rates"] = rates
    if isinstance(overlay.get("lines"), dict) and overlay["lines"]:
        lines = {k: tuple(v) for k, v in (out.get("lines") or {}).items()}
        for d, rows in overlay["lines"].items():
            lines[str(d)] = tuple(str(x).strip().upper() for x in (rows or []) if str(x).strip())
        out["lines"] = lines
    if isinstance(overlay.get("lineDefault"), dict) and overlay["lineDefault"]:
        out["lineDefault"] = {**dict(out.get("lineDefault") or {}), **overlay["lineDefault"]}
    if isinstance(overlay.get("boardLabel"), dict) and overlay["boardLabel"]:
        out["boardLabel"] = {**dict(out.get("boardLabel") or {}), **overlay["boardLabel"]}
    if isinstance(overlay.get("driveLines"), dict) and overlay["driveLines"]:
        out["driveLines"] = {**dict(out.get("driveLines") or {}), **overlay["driveLines"]}
    if overlay.get("aliases"):
        out["aliases"] = list(overlay["aliases"])
    out["id"] = cid
    return out


def boards() -> list[dict]:
    """Studio sidebar: one row per client × direction."""
    out = []
    for cid in visible_ids():
        item = spec(cid)
        for direction in item.get("directions") or ():
            out.append(
                {
                    "clientId": cid,
                    "direction": direction,
                    "label": (item.get("boardLabel") or {}).get(direction) or item.get("label"),
                    "money": item.get("money"),
                    "lines": list((item.get("lines") or {}).get(direction) or ()),
                }
            )
    return out


def registry(db: dict | None = None, *, include_archived: bool = True) -> list[dict]:
    """SYSTEM · Client SoT read: builtin SPECS + db.meta.clientCabinets overlays.

    Always call load_cabinets(db) first when db is provided. Each row is the
    merged spec the rest of the backend should trust (rates, money, directions).
    """
    if db is not None:
        load_cabinets(db)
    ids = list(CLIENTS) + [cid for cid in sorted(_CABINETS) if cid not in CLIENTS]
    rows: list[dict] = []
    for cid in ids:
        item = spec(cid)
        overlay = _CABINETS.get(cid) or {}
        archived = bool(item.get("archived") or overlay.get("archived"))
        if archived and not include_archived:
            continue
        rows.append(
            {
                "id": cid,
                "label": item.get("label") or cid,
                "archived": archived,
                "builtin": cid in CLIENTS,
                "money": item.get("money") or "month_end",
                "directions": list(item.get("directions") or ()),
                "rates": dict(item.get("rates") or {}),
                "lines": {k: list(v) for k, v in (item.get("lines") or {}).items()},
                "lineDefault": dict(item.get("lineDefault") or {}),
                "boardLabel": dict(item.get("boardLabel") or {}),
                "driveRoot": item.get("driveRoot") or "",
                "driveDocs": item.get("driveDocs") or "",
                "driveCalc": item.get("driveCalc") or "",
                "driveLines": dict(item.get("driveLines") or {}),
                "login": item.get("login") or item.get("label") or cid,
                "pin": item.get("pin") or pin_default(cid) or "",
                "excelKind": item.get("excelKind") or "hours",
                "aliases": list(item.get("aliases") or []),
                "path": path_of(cid),
                "email": email_of(cid),
            }
        )
    return rows


def cabinet_list() -> list[dict]:
    """DL Finance Client cabinet: every client including archived."""
    # Thin wrapper — SoT builder is registry().
    rows = []
    for row in registry(include_archived=True):
        rows.append(
            {
                "id": row["id"],
                "label": row["label"],
                "archived": row["archived"],
                "builtin": row["builtin"],
                "money": row["money"],
                "directions": row["directions"],
                "rates": row["rates"],
                "lines": row["lines"],
                "lineDefault": row["lineDefault"],
                "driveRoot": row["driveRoot"],
                "driveDocs": row["driveDocs"],
                "driveCalc": row["driveCalc"],
                "login": row["login"],
                "pin": row["pin"],
                "excelKind": row["excelKind"],
                "aliases": row["aliases"],
            }
        )
    return rows


def ensure_client_seat(db: dict, cid: str, label: str = "", directions: list | None = None) -> dict | None:
    """Keep a portal login row for every client cabinet (PIN / hours door).

    Not a Team person — Studio · Team is crew only; client logins are edited
    under Studio · Clients.
    """
    want = str(cid or "").strip().lower()
    if not want:
        return None
    people = db.setdefault("people", [])
    name = str(label or "").strip() or want
    dirs = [str(d).strip().lower() for d in (directions or []) if str(d).strip().lower() in {"mgx", "playables"}]
    if not dirs:
        dirs = ["mgx"]
    for person in people:
        if not isinstance(person, dict) or person.get("role") != "client":
            continue
        if str(person.get("clientId") or "").strip().lower() != want:
            continue
        if name and person.get("name") != name:
            person["name"] = name
        if dirs:
            person["directions"] = dirs
        return person
    pid = "client" if want == SUPERPLAY else f"client-{want}"
    existing = {str(p.get("id") or "") for p in people if isinstance(p, dict)}
    if pid in existing:
        n = 2
        while f"{pid}-{n}" in existing:
            n += 1
        pid = f"{pid}-{n}"
    person = {
        "id": pid,
        "name": name,
        "role": "client",
        "email": f"{want}@lg-board",
        "color": "#7c3aed",
        "jobTitle": "Client",
        "directions": dirs,
        "rates": {},
        "clientId": want,
    }
    people.append(person)
    return person


def _cabinet_label_owner(display_name: str, *, skip_id: str = "") -> str:
    """Return an existing cabinet id that already uses this display name."""
    want = str(display_name or "").strip().lower()
    if not want:
        return ""
    skip = str(skip_id or "").strip().lower()
    for cid in known_ids():
        if cid == skip:
            continue
        if (_CABINETS.get(cid) or {}).get("archived"):
            continue
        name = str(label(cid) or LABELS.get(cid) or cid).strip().lower()
        if name == want:
            return cid
    return ""


def save_cabinet(db: dict, payload: dict | None) -> dict:
    """Create/update one client cabinet. Finance-only caller."""
    data = dict(payload or {})
    load_cabinets(db)
    raw_id = str(data.get("id") or "").strip().lower()
    label = str(data.get("label") or "").strip()
    if raw_id and raw_id in known_ids():
        cid = raw_id
    elif raw_id and re.fullmatch(r"[a-z][a-z0-9_-]{1,31}", raw_id):
        cid = raw_id
    else:
        cid = _slug_client_id(label or raw_id)
        if not cid or cid in known_ids():
            # Creating "Slotomania" again must not mint slotomania2 with the same name.
            owner = _cabinet_label_owner(label)
            if owner:
                raise ValueError(
                    f'"{label or owner}" already exists — open that cabinet instead of adding another'
                )
            n = 2
            base = cid or "client"
            while f"{base}{n}" in known_ids():
                n += 1
            cid = f"{base}{n}"
    meta = db.setdefault("meta", {})
    cabinets = dict(meta.get("clientCabinets") or {})
    creating = cid not in cabinets
    if creating and label:
        owner = _cabinet_label_owner(label, skip_id=cid)
        if owner:
            raise ValueError(
                f'"{label}" already exists — open that cabinet instead of adding another'
            )
    row = dict(cabinets.get(cid) or {})
    if label:
        # Renaming onto another cabinet's name is the same circus as duplicates.
        owner = _cabinet_label_owner(label, skip_id=cid)
        if owner:
            raise ValueError(f'"{label}" is already used by another client')
        row["label"] = label
    money = str(data.get("money") or row.get("money") or "month_end").strip()
    if money in MONEY_KINDS:
        row["money"] = money
    dirs = data.get("directions")
    if isinstance(dirs, (list, tuple)) and dirs:
        clean = [str(d).strip().lower() for d in dirs if str(d).strip().lower() in {"mgx", "playables"}]
        if clean:
            row["directions"] = clean
    rates = data.get("rates")
    if isinstance(rates, dict):
        cleaned = {}
        for d, n in rates.items():
            key = str(d).strip().lower()
            if key not in {"mgx", "playables"}:
                continue
            try:
                cleaned[key] = float(n)
            except (TypeError, ValueError):
                continue
        if cleaned:
            row["rates"] = {**(row.get("rates") or {}), **cleaned}
    lines = data.get("lines")
    if isinstance(lines, dict):
        cleaned_lines = {}
        for d, rows in lines.items():
            key = str(d).strip().lower()
            vals = [str(x).strip().upper() for x in (rows or []) if str(x).strip()]
            if key in {"mgx", "playables"} and vals:
                cleaned_lines[key] = vals
        if cleaned_lines:
            row["lines"] = {**(row.get("lines") or {}), **cleaned_lines}
    for key in ("driveRoot", "driveDocs", "driveCalc", "login", "pin", "excelKind"):
        if key in data and data.get(key) is not None:
            row[key] = str(data.get(key) or "").strip()
    if "archived" in data:
        row["archived"] = bool(data.get("archived"))
    aliases = data.get("aliases")
    if isinstance(aliases, list):
        row["aliases"] = [str(a).strip() for a in aliases if str(a).strip()]
    row["id"] = cid
    row["updatedAt"] = _utc_stamp()
    cabinets[cid] = row
    meta["clientCabinets"] = cabinets
    load_cabinets(db)
    # Keep board rates in sync when SuperPlay MGX / Playable rates change.
    if cid == SUPERPLAY:
        rates_now = spec(SUPERPLAY).get("rates") or {}
        if "mgx" in rates_now:
            meta["clientRateUsd"] = float(rates_now["mgx"])
        if "playables" in rates_now:
            meta["playableClientRateUsd"] = float(rates_now["playables"])
    if creating or not bool(row.get("archived")):
        ensure_client_seat(
            db,
            cid,
            label=str(row.get("label") or label or cid),
            directions=list(row.get("directions") or []),
        )
    return next(r for r in cabinet_list() if r["id"] == cid)


def set_cabinet_archived(db: dict, client_id: str, archived: bool) -> dict:
    return save_cabinet(db, {"id": client_id, "archived": bool(archived)})


def playtika_line(raw: str, default: str = "SGH") -> str:
    """Normalize Playtika line markers: SGH_RD / sgh → SGH, jpt → JPT."""
    text = str(raw or "").strip().upper().replace("-", "_")
    if text in {"SGH", "SGH_RD", "SGHRD"} or text.startswith("SGH"):
        return "SGH"
    if text in {"JPT"} or text.startswith("JPT"):
        return "JPT"
    known = set(lines_of(PLAYTIKA, "mgx"))
    if text in known:
        return text
    return str(default or "SGH").upper()


def playtika_line_from_name(name: str, default: str = "SGH") -> str:
    """Read SGH / JPT from a project title; Monday ids fall back to default."""
    text = str(name or "").strip().upper()
    if not text:
        return playtika_line(default)
    if text.startswith("SGH"):
        return "SGH"
    if text.startswith("JPT"):
        return "JPT"
    return playtika_line(default)


def playtika_line_folder_url(line: str, meta: dict | None = None) -> str:
    """Drive URL for a Playtika line folder (SGH_RD / JPT)."""
    key = playtika_line(line)
    meta = meta or {}
    override = str(meta.get(f"drivePlaytika{key}") or meta.get(f"drivePlaytikaLine{key}") or "").strip()
    if override:
        return override
    urls = (SPECS[PLAYTIKA].get("driveLines") or {})
    return str(urls.get(key) or "")


def line_of(task: dict | None) -> str:
    import direction_io

    cid = of_task(task)
    raw = str((task or {}).get("line") or "").strip().upper()
    derived = direction_io.line_from_name(str((task or {}).get("name") or ""), default="")
    if cid == SLOTOMANIA:
        return "SL" if raw in {"", "PL", "SL"} else raw
    if cid == PLAYTIKA:
        if raw and raw not in {"DD", "DX", "DS", "DM"}:
            return playtika_line(raw)
        named = playtika_line_from_name(str((task or {}).get("name") or ""), default="")
        if named:
            return named
        return playtika_line(spec(PLAYTIKA).get("lineDefault", {}).get("mgx") or "SGH")
    if derived:
        return derived
    if raw:
        return raw
    return "DD"


def lines_of(client_id: str, direction: str = "") -> tuple[str, ...]:
    item = spec(client_id)
    if direction:
        return tuple(item["lines"].get(direction) or item["lineDefault"].values())
    out: list[str] = []
    for rows in item["lines"].values():
        for line in rows:
            if line not in out:
                out.append(line)
    return tuple(out)


def rate_of(client_id: str, direction: str = "playables") -> float:
    rates = spec(client_id).get("rates") or {}
    if direction in rates:
        return float(rates[direction])
    if rates:
        return float(next(iter(rates.values())))
    return float(RATE_USD.get(norm(client_id), 40.0))


def money_of(client_id: str) -> str:
    return str(spec(client_id).get("money") or "month_end")


def label(client_id: str) -> str:
    cid = norm(client_id)
    return str(spec(cid).get("label") or LABELS.get(cid) or cid)


def email_of(client_id: str) -> str:
    cid = norm(client_id)
    if cid in EMAILS:
        return EMAILS[cid]
    return f"{cid}@lg-board"


def path_of(client_id: str) -> str:
    cid = norm(client_id)
    return PATHS.get(cid) or f"/{cid}"


def pin_default(client_id: str) -> str:
    """Cabinet overlay PIN only. Role/client desk PINs live in secrets, not source."""
    cid = norm(client_id)
    cab = _CABINETS.get(cid) or {}
    if cab.get("pin"):
        return str(cab.get("pin"))
    return ""


def norm(client_id: str) -> str:
    raw = str(client_id or "").strip().lower()
    if raw in known_ids():
        return raw
    if raw in {"playtica"}:
        return PLAYTIKA
    parsed = parse_login(raw)
    return parsed or SUPERPLAY


def resolve_client_id(
    raw: str = "",
    *,
    line: str = "",
    name: str = "",
    task: dict | None = None,
    default: str = SUPERPLAY,
) -> str:
    """Pick superplay / playtika / slotomania from explicit id, then durable line/name hints.

    Never silently treat a Slotomania (SL) or Playtika (SGH/JPT) card as SuperPlay just because
    clientId was blank — that is how packs used to land under the wrong Drive root.
    """
    text = str(raw or (task or {}).get("clientId") or "").strip().lower()
    if text in {"playtica", PLAYTIKA}:
        return PLAYTIKA
    if text in known_ids():
        return text
    ln = str(line or (task or {}).get("line") or "").strip().upper().replace("-", "_")
    if ln == "SL":
        return SLOTOMANIA
    if ln in {"SGH", "SGH_RD", "SGHRD"} or ln.startswith("SGH"):
        return PLAYTIKA
    if ln == "JPT" or ln.startswith("JPT"):
        return PLAYTIKA
    title = str(name or (task or {}).get("name") or "").strip().upper()
    if title.startswith(("SL-", "SL_", "SL ")):
        return SLOTOMANIA
    if title.startswith("SGH") or title.startswith("JPT"):
        return PLAYTIKA
    return default


def of_email(email: str) -> str:
    want = str(email or "").strip().lower()
    if want in {"playtica@lg-board", EMAILS[PLAYTIKA]}:
        return PLAYTIKA
    for cid, addr in EMAILS.items():
        if addr == want:
            return cid
    # Custom cabinets: name@lg-board
    if want.endswith("@lg-board"):
        cid = want.split("@", 1)[0]
        if cid in known_ids():
            return cid
    return ""


def is_client_email(email: str) -> bool:
    return bool(of_email(email))


def of_task(task: dict | None) -> str:
    if not task:
        return SUPERPLAY
    return resolve_client_id(
        task.get("clientId"),
        line=task.get("line"),
        name=task.get("name"),
        task=task,
        default=SUPERPLAY,
    )


def is_slotomania(task: dict | None) -> bool:
    return of_task(task) == SLOTOMANIA


def is_playtika(task: dict | None) -> bool:
    return of_task(task) == PLAYTIKA


def is_superplay(task: dict | None) -> bool:
    return of_task(task) == SUPERPLAY


def tasks_for(db: dict, client_id: str, ym: str = "") -> list[dict]:
    want = norm(client_id)
    month = str(ym or "").strip()
    out = []
    for task in db.get("tasks") or []:
        if of_task(task) != want:
            continue
        if month and str(task.get("month") or month) != month:
            continue
        out.append(task)
    return out


def quote_hours(task: dict | None) -> float:
    try:
        n = float((task or {}).get("quoteHours") or 0)
    except (TypeError, ValueError):
        n = 0.0
    return round(n, 1) if n else 0.0


def quote_amount(task: dict | None) -> float:
    try:
        n = float((task or {}).get("quoteAmount") or 0)
    except (TypeError, ValueError):
        n = 0.0
    if n:
        return round(n, 2)
    hours = quote_hours(task)
    # Client SoT: rate from registry (Slotomania playables), not a parallel constant.
    return round(hours * rate_of(SLOTOMANIA, "playables"), 2) if hours else 0.0


def po_number(task: dict | None) -> str:
    return str((task or {}).get("poNumber") or "").strip()


def hours_approved(task: dict | None) -> bool:
    """Explicit approve only. Missing/None is waiting — never silent Due."""
    raw = (task or {}).get("hoursApproved")
    return raw in (True, 1, "1", "true", "yes")


def quote_on_drive(task: dict | None) -> bool:
    """True when the LLC quote folder (or card) already has a sent quote for this pack."""
    task = task or {}
    if str(task.get("quoteUrl") or "").strip():
        return True
    status = str(task.get("quoteStatus") or "").strip().lower()
    return status in {"sent", "quoted", "quote"}


def money_status(task: dict | None) -> str:
    """Studio money chip for Slotomania. Quote → PO → Invoiced.

    Drive quote folder is the source of truth for the Quoted marker: a file there
    (synced onto quoteUrl / quoteStatus) lights Quoted before Invoiced.
    """
    if not is_slotomania(task):
        return ""
    if str((task or {}).get("invoiceStatus") or "").strip().lower() in {"paid", "invoiced"}:
        status = str((task or {}).get("invoiceStatus") or "").strip().lower()
        return "paid" if status == "paid" else "invoiced"
    if po_number(task):
        return "has_po"
    if quote_hours(task) or quote_on_drive(task) or str((task or {}).get("quoteStatus") or "").strip():
        if not hours_approved(task):
            return "quoted"
        return "waiting_po"
    return "no_quote"


MONEY_LABEL = {
    "no_quote": "No quote",
    "quoted": "Quoted",
    # Legacy key kept for old chips / snapshots.
    "quote_pending": "Quoted",
    "waiting_po": "Waiting PO",
    "has_po": "PO in",
    "invoiced": "Invoiced",
    "paid": "Paid",
}


def money_label(task: dict | None) -> str:
    key = money_status(task)
    if key == "has_po":
        return po_number(task) or MONEY_LABEL[key]
    return MONEY_LABEL.get(key, "")


def crew_paid(task: dict | None) -> bool:
    return bool((task or {}).get("crewPaid"))


def crew_paid_people(task: dict | None) -> dict:
    """Person id → paid-at stamp on one Slotomania playable."""
    raw = (task or {}).get("crewPaidPeople")
    if isinstance(raw, dict):
        out = {}
        for key, val in raw.items():
            pid = str(key or "").strip()
            if not pid:
                continue
            out[pid] = str(val or "").strip() or "1"
        return out
    if isinstance(raw, (list, tuple, set)):
        return {str(x).strip(): "1" for x in raw if str(x or "").strip()}
    return {}


def person_crew_paid(task: dict | None, person_id: str) -> bool:
    return str(person_id or "").strip() in crew_paid_people(task)


def crew_pay_status(task: dict | None) -> str:
    """Crew payout for one Slotomania playable. Not Playtika quote/PO."""
    if not is_slotomania(task):
        return ""
    if crew_paid(task):
        return "paid"
    if not hours_approved(task):
        return "waiting"
    return "due"


CREW_PAY_LABEL = {
    "waiting": "Waiting",
    "due": "Due",
    "paid": "Paid",
}


def crew_pay_label(task: dict | None) -> str:
    return CREW_PAY_LABEL.get(crew_pay_status(task), "")


def _utc_stamp() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def _crew_person_ids(task: dict, db: dict | None = None) -> list[str]:
    """People with hours on this Slotomania card (same seats Employeers pays)."""
    import excel_io

    shift = 9.0
    if db is not None:
        try:
            shift = float((db.get("meta") or {}).get("shiftHours") or 9)
        except (TypeError, ValueError):
            shift = 9.0
    ids = []
    seen = set()
    for person in (db or {}).get("people") or []:
        pid = str(person.get("id") or "").strip()
        if not pid or pid in seen:
            continue
        if excel_io.hours_for_person(task, pid, shift) <= 0:
            continue
        seen.add(pid)
        ids.append(pid)
    return ids


def _sync_crew_paid_flag(task: dict, person_ids: list[str], stamp: str) -> bool:
    """All people Paid → task crewPaid green. Any missing → unpaid (pale)."""
    paid_map = crew_paid_people(task)
    all_paid = bool(person_ids) and all(pid in paid_map for pid in person_ids)
    dirty = False
    if all_paid:
        if not task.get("crewPaid"):
            task["crewPaid"] = True
            dirty = True
        if str(task.get("crewPaidAt") or "") != stamp:
            task["crewPaidAt"] = stamp
            dirty = True
        task["crewPaidPeople"] = {pid: paid_map.get(pid) or stamp for pid in person_ids}
    else:
        if task.get("crewPaid") or task.get("crewPaidAt"):
            task["crewPaid"] = False
            task.pop("crewPaidAt", None)
            dirty = True
        if paid_map:
            task["crewPaidPeople"] = paid_map
        elif "crewPaidPeople" in task:
            task.pop("crewPaidPeople", None)
            dirty = True
    return dirty


def set_person_crew_paid(db: dict, task_id: str, person_id: str, paid: bool, at: str = "") -> int:
    """Toggle one person Paid on a Slotomania playable. All people Paid → task Paid."""
    tid = str(task_id or "").strip()
    pid = str(person_id or "").strip()
    if not tid or not pid:
        return 0
    stamp = str(at or "").strip() or _utc_stamp()
    for task in db.get("tasks") or []:
        if str(task.get("id") or "") != tid or not is_slotomania(task):
            continue
        people = _crew_person_ids(task, db)
        if pid not in people:
            return 0
        paid_map = crew_paid_people(task)
        if paid:
            if pid in paid_map and task.get("crewPaid") and all(x in paid_map for x in people):
                return 0
            paid_map[pid] = stamp
            task["crewPaidPeople"] = paid_map
            became = _sync_crew_paid_flag(task, people, stamp)
            task.setdefault("activity", []).append(
                {
                    "at": stamp,
                    "text": "Crew paid" if became and task.get("crewPaid") else f"Paid · {pid}",
                }
            )
            return 1
        if pid not in paid_map and not task.get("crewPaid"):
            return 0
        paid_map.pop(pid, None)
        if paid_map:
            task["crewPaidPeople"] = paid_map
        else:
            task.pop("crewPaidPeople", None)
        _sync_crew_paid_flag(task, people, stamp)
        task.setdefault("activity", []).append({"at": stamp, "text": f"Paid undone · {pid}"})
        return 1
    return 0


def set_crew_paid(db: dict, ids, paid: bool, at: str = "") -> int:
    """Stamp or undo crew pay on Slotomania cards. Pack Paid also stamps every person."""
    want = {str(i).strip() for i in (ids or []) if str(i or "").strip()}
    if not want:
        return 0
    stamp = str(at or "").strip() or _utc_stamp()
    n = 0
    for task in db.get("tasks") or []:
        if str(task.get("id") or "") not in want:
            continue
        if not is_slotomania(task):
            continue
        people = _crew_person_ids(task, db)
        if paid:
            already = bool(task.get("crewPaid") and task.get("crewPaidAt"))
            all_people = bool(people) and all(pid in crew_paid_people(task) for pid in people)
            if already and all_people:
                continue
            task["crewPaidPeople"] = {pid: stamp for pid in people}
            task["crewPaid"] = True
            task["crewPaidAt"] = stamp
            task.setdefault("activity", []).append({"at": stamp, "text": "Crew paid"})
            n += 1
            continue
        if not task.get("crewPaid") and not task.get("crewPaidAt") and not crew_paid_people(task):
            continue
        task["crewPaid"] = False
        task.pop("crewPaidAt", None)
        task.pop("crewPaidPeople", None)
        task.setdefault("activity", []).append({"at": stamp, "text": "Crew paid undone"})
        n += 1
    return n


def employee_paid_map(db: dict | None, client_id: str, month: str) -> dict:
    """meta.employeePaid[client][month] → { personId or dir:personId → stamp }."""
    cid = norm(client_id) or SUPERPLAY
    ym = str(month or "").strip()
    root = ((db or {}).get("meta") or {}).get("employeePaid")
    if not isinstance(root, dict):
        return {}
    by_client = root.get(cid)
    if not isinstance(by_client, dict):
        return {}
    by_month = by_client.get(ym)
    return dict(by_month) if isinstance(by_month, dict) else {}


def employee_paid_key(person_id: str, direction: str = "") -> str:
    pid = str(person_id or "").strip()
    direction = str(direction or "").strip().lower()
    if direction in {"mgx", "playables", "slotomania"}:
        return f"{direction}:{pid}"
    return pid


def is_employee_paid(db: dict | None, client_id: str, month: str, person_id: str, direction: str = "") -> bool:
    paid = employee_paid_map(db, client_id, month)
    key = employee_paid_key(person_id, direction)
    if key in paid:
        return True
    # Direction-less stamp still counts for a direction row.
    return str(person_id or "").strip() in paid


def set_employee_paid(
    db: dict,
    client_id: str,
    month: str,
    person_id: str,
    paid: bool,
    direction: str = "",
    at: str = "",
) -> int:
    """Toggle Paid for one person on Finance Employeers (SuperPlay / Playtika / month)."""
    cid = norm(client_id) or SUPERPLAY
    ym = str(month or "").strip()
    pid = str(person_id or "").strip()
    if not ym or not pid:
        return 0
    stamp = str(at or "").strip() or _utc_stamp()
    meta = db.setdefault("meta", {})
    root = meta.setdefault("employeePaid", {})
    if not isinstance(root, dict):
        root = {}
        meta["employeePaid"] = root
    by_client = root.setdefault(cid, {})
    if not isinstance(by_client, dict):
        by_client = {}
        root[cid] = by_client
    by_month = by_client.setdefault(ym, {})
    if not isinstance(by_month, dict):
        by_month = {}
        by_client[ym] = by_month
    key = employee_paid_key(pid, direction)
    if paid:
        if key in by_month:
            return 0
        by_month[key] = stamp
        return 1
    if key not in by_month and pid not in by_month:
        return 0
    by_month.pop(key, None)
    if key != pid:
        by_month.pop(pid, None)
    if not by_month:
        by_client.pop(ym, None)
    if not by_client:
        root.pop(cid, None)
    return 1


def ensure_meta(db: dict) -> bool:
    """Drive links for Playtika desk (shared drive + docs + CALC) + load cabinets."""
    load_cabinets(db)
    meta = db.setdefault("meta", {})
    dirty = False
    if not isinstance(meta.get("clientCabinets"), dict):
        meta["clientCabinets"] = {}
        dirty = True
    pt = spec(PLAYTIKA)
    for key, field in (
        ("drivePlaytika", "driveRoot"),
        ("drivePlaytikaDocs", "driveDocs"),
        ("drivePlaytikaCalculator", "driveCalc"),
    ):
        want = str(pt.get(field) or "").strip()
        if want and str(meta.get(key) or "").strip() != want:
            meta[key] = want
            dirty = True
    return dirty


def ensure_people(db: dict) -> bool:
    people = db.setdefault("people", [])
    dirty = False
    if not any(str(p.get("email") or "") == EMAILS[SLOTOMANIA] for p in people):
        people.append(dict(SLOTOMANIA_PERSON))
        dirty = True
    for person in people:
        email = str(person.get("email") or "").strip().lower()
        if person.get("id") in {"client-playtica", "client-playtika"} or email == "playtica@lg-board":
            if person.get("id") != "client-playtika":
                person["id"] = "client-playtika"
                dirty = True
            if email != EMAILS[PLAYTIKA]:
                person["email"] = EMAILS[PLAYTIKA]
                dirty = True
            if person.get("name") != LABELS[PLAYTIKA]:
                person["name"] = LABELS[PLAYTIKA]
                dirty = True
            if person.get("clientId") != PLAYTIKA:
                person["clientId"] = PLAYTIKA
                dirty = True
    if not any(str(p.get("email") or "") == EMAILS[PLAYTIKA] for p in people):
        people.append(dict(PLAYTIKA_PERSON))
        dirty = True
    for person in people:
        if person.get("role") != "client":
            continue
        email = str(person.get("email") or "").strip().lower()
        if not email:
            person["email"] = EMAILS[SUPERPLAY]
            dirty = True
            email = EMAILS[SUPERPLAY]
        cid = of_email(email) or SUPERPLAY
        if person.get("clientId") != cid:
            person["clientId"] = cid
            dirty = True
        if cid == SLOTOMANIA and person.get("name") != LABELS[SLOTOMANIA]:
            person["name"] = LABELS[SLOTOMANIA]
            dirty = True
        if cid == SLOTOMANIA and person.get("directions") != ["playables"]:
            person["directions"] = ["playables"]
            dirty = True
        if cid == PLAYTIKA and person.get("name") != LABELS[PLAYTIKA]:
            person["name"] = LABELS[PLAYTIKA]
            dirty = True
        if cid == PLAYTIKA and person.get("directions") != ["mgx"]:
            person["directions"] = ["mgx"]
            dirty = True
    return dirty


# Drive audit (2026-12-01): invoice PDF filename / hours / amount beat wrong subject lines.
# Characters Playable is cancelled — never re-seed; keep off the live board via droppedNames.
CANCELLED_SLOTOMANIA = ("Characters Playable",)
SLOTOMANIA_MONEY_AUDIT = {
    "snakes and ladders": {
        "poNumber": "PO12020628",
        "invoiceStatus": "invoiced",
        "invoiceNumber": "11/02_01",
        "invoiceDate": "2026-11-02",
        "invoiceAmount": 1480.0,
        "invoiceHours": 37.0,
        "quoteUrl": "https://drive.google.com/file/d/1DOmxWHBP8o8HS-hlFROGqOg4I0G23MPE/view",
        "invoiceUrl": "https://drive.google.com/file/d/1tRAE-Qo24lebDxAnlVw23YOCiNuF40P8/view",
        "invoiceDocUrl": "https://docs.google.com/document/d/1s36dFrX2wtDMsBeMSqzTXA0QIgyP_d7O/edit",
    },
    "battle ship": {
        "poNumber": "PO12020627",
        "invoiceStatus": "invoiced",
        "invoiceNumber": "11/02_02",
        "invoiceDate": "2026-11-02",
        "invoiceAmount": 1960.0,
        "invoiceHours": 49.0,
        "quoteUrl": "https://drive.google.com/file/d/1VxlBXPAcQU1sCRHGgubMfZScNYedyK64/view",
        "invoiceUrl": "https://drive.google.com/file/d/1_ATo6w5qo_BWx5UFnTVYeSVUOZb8BfiZ/view",
        "invoiceDocUrl": "https://docs.google.com/document/d/1Yq_tOss6TGlJ4PKPSCAYmbA-JYokQREz/edit",
    },
    "coin cruiser": {
        "poNumber": "PO12020940",
        "invoiceStatus": "invoiced",
        "invoiceNumber": "11/25",
        "invoiceDate": "2026-11-25",
        "invoiceAmount": 1720.0,
        "invoiceHours": 43.0,
        "quoteUrl": "https://drive.google.com/file/d/1v-a0QbbLwDbE_BRoBfV1eqT3QKQ_vLR-/view",
        "invoiceUrl": "https://drive.google.com/file/d/1RVa_bWc_hz-Jcp6txOd96hZXdkX7D3xd/view",
        "invoiceDocUrl": "https://docs.google.com/document/d/1mHx5PqLdsT5gV7_M-uFeD6nLQ0mJmALd/edit",
    },
}


# Filename tags → board task name (casefold). Newer files use full game name.
# Drive quote folder uses Quote_SL_<tag>_YYYY.MM.DD.pdf (BShip, Cleopatra2_ReSkin, …).
SLOTOMANIA_INVOICE_ALIASES = {
    "snl": "snakes and ladders",
    "bs": "battle ship",
    "bship": "battle ship",
    "coin cruiser": "coin cruiser",
    "characters": "characters playable",
    "char": "characters playable",
    "char pl": "characters playable",
    "char_pl": "characters playable",
    "cleopatra2_reskin": "cleopatra",
    "cleopatra2 reskin": "cleopatra",
    "cleopatra reskin": "cleopatra",
    "crazytrain": "crazy train",
    "sad lucy": "sad lucy",
}
_INVOICE_NAME_RE = re.compile(
    r"^SLM_PA_invoice_(\d{4})\.(\d{2})\.(\d{2})(?:_(.+))?$",
    re.I,
)
_QUOTE_NAME_RE = re.compile(
    r"^SLM_PA_quote_(\d{4})\.(\d{2})\.(\d{2})(?:_(.+))?$",
    re.I,
)
# Live Drive names: Quote_SL_BShip_2026.09.29.pdf / Quote_SL_Snakes and Ladders_2026.10.01.pdf
_QUOTE_SL_RE = re.compile(
    r"^Quote_SL_(.+)_(\d{4})\.(\d{2})\.(\d{2})$",
    re.I,
)
_INVOICE_SYNC_GAP_SEC = 300
_QUOTE_SYNC_GAP_SEC = 300
_MONEY_EXTS = {"pdf", "docx", "doc", "xlsx", "xls"}


def _parse_slotomania_dated_money_filename(name: str, pattern: re.Pattern[str]) -> dict | None:
    raw = str(name or "").strip()
    if not raw:
        return None
    stem, _, ext = raw.rpartition(".")
    if not stem or ext.lower() not in _MONEY_EXTS:
        return None
    m = pattern.match(stem)
    if not m:
        return None
    year, month, day, tag = m.group(1), m.group(2), m.group(3), (m.group(4) or "").strip()
    seq = ""
    if tag:
        seq_m = re.search(r"_(\d+)$", tag)
        if seq_m:
            seq = seq_m.group(1)
            tag = tag[: seq_m.start()].strip(" _-")
    return {
        "date": f"{year}-{month}-{day}",
        "tag": tag,
        "seq": seq,
        "ext": ext.lower(),
        "invoiceNumber": f"{month}/{day}_{seq}" if seq else f"{month}/{day}",
    }


def parse_slotomania_invoice_filename(name: str) -> dict | None:
    """Parse SLM_PA_invoice_YYYY.MM.DD[_tag].pdf|docx → date + project tag."""
    return _parse_slotomania_dated_money_filename(name, _INVOICE_NAME_RE)


def parse_slotomania_quote_filename(name: str) -> dict | None:
    """Parse Drive quote names → date + project tag.

    Live folder uses Quote_SL_<tag>_YYYY.MM.DD.pdf (and .xlsx). Also accepts
    SLM_PA_quote_YYYY.MM.DD[_tag] for older experiments.
    """
    raw = str(name or "").strip()
    if not raw:
        return None
    stem, _, ext = raw.rpartition(".")
    if not stem or ext.lower() not in _MONEY_EXTS:
        return None
    m = _QUOTE_SL_RE.match(stem)
    if m:
        tag, year, month, day = m.group(1).strip(), m.group(2), m.group(3), m.group(4)
        return {
            "date": f"{year}-{month}-{day}",
            "tag": tag,
            "seq": "",
            "ext": ext.lower(),
        }
    parsed = _parse_slotomania_dated_money_filename(name, _QUOTE_NAME_RE)
    if parsed:
        parsed.pop("invoiceNumber", None)
        return parsed
    return None


def parse_slotomania_money_filename(name: str, *, kind: str = "invoice") -> dict | None:
    """Invoice/quote dated patterns, else freeform stem as the project tag.

    Quotes on Drive are Quote_SL_<game>_YYYY.MM.DD. Invoices may reuse that
    stem or keep SLM_PA_invoice_DATE_tag.
    """
    kind = str(kind or "invoice").strip().lower()
    if kind == "quote":
        parsed = parse_slotomania_quote_filename(name)
    else:
        parsed = parse_slotomania_invoice_filename(name)
        if not parsed:
            # Same basename as the quote PDF (Quote_SL_…_DATE) dropped into invoice/.
            parsed = parse_slotomania_quote_filename(name)
            if parsed:
                parsed = {
                    **parsed,
                    "invoiceNumber": "",
                }
    if parsed:
        return parsed
    raw = str(name or "").strip()
    if not raw:
        return None
    stem, _, ext = raw.rpartition(".")
    if not stem or ext.lower() not in _MONEY_EXTS:
        return None
    tag = stem
    for prefix in ("SLM_PA_invoice_", "SLM_PA_quote_", "Quote_SL_", "SLM_PA_"):
        if tag.lower().startswith(prefix.lower()):
            tag = tag[len(prefix) :]
            break
    tag = re.sub(r"_\d{4}\.\d{2}\.\d{2}$", "", tag).strip(" _-")
    if not tag:
        return None
    out = {"date": "", "tag": tag, "seq": "", "ext": ext.lower()}
    if kind != "quote":
        out["invoiceNumber"] = ""
    return out


def _norm_invoice_key(text: str) -> str:
    return re.sub(r"[\s_]+", " ", unicodedata.normalize("NFKC", str(text or "")).casefold()).strip()


def resolve_slotomania_money_tasks(db: dict, tag: str) -> list[dict]:
    """Match a Drive quote/invoice tag to one or more live Slotomania cards.

    Pack quotes (Cleopatra2_ReSkin) can light every Cleopatra reskin card.
    """
    key = _norm_invoice_key(tag)
    if not key:
        return []
    underscored = key.replace(" ", "_")
    mapped = (
        SLOTOMANIA_INVOICE_ALIASES.get(key)
        or SLOTOMANIA_INVOICE_ALIASES.get(underscored)
        or key
    )
    mapped = _norm_invoice_key(mapped)
    tasks = [t for t in (db.get("tasks") or []) if isinstance(t, dict) and is_slotomania(t)]
    hits: list[dict] = []
    for task in tasks:
        name = _norm_invoice_key(task.get("name") or task.get("game") or "")
        if not name:
            continue
        if name == mapped or mapped in name or name in mapped:
            hits.append(task)
    if hits:
        return hits
    # Loose: every word of the tag appears in the task name.
    parts = [p for p in re.split(r"[\s_\-]+", mapped) if p and p not in {"sl", "quote", "reskin", "2"}]
    if len(parts) >= 1:
        for task in tasks:
            name = _norm_invoice_key(task.get("name") or task.get("game") or "")
            if name and all(p in name for p in parts):
                hits.append(task)
    return hits


def resolve_slotomania_invoice_task(db: dict, tag: str) -> dict | None:
    """Match a Drive invoice tag/alias to a live Slotomania board card."""
    hits = resolve_slotomania_money_tasks(db, tag)
    return hits[0] if hits else None


def _slotomania_drive_link(row: dict, ext: str) -> str:
    link = str(row.get("webViewLink") or "").strip()
    file_id = str(row.get("id") or "").strip()
    if link:
        return link
    if not file_id:
        return ""
    if ext == "pdf":
        return f"https://drive.google.com/file/d/{file_id}/view"
    if ext in {"xlsx", "xls"}:
        return f"https://docs.google.com/spreadsheets/d/{file_id}/edit"
    return f"https://docs.google.com/document/d/{file_id}/edit"


def _pick_slotomania_drive_matches(
    db: dict, files: list[dict] | None, *, kind: str
) -> dict[str, dict]:
    """Best PDF/sheet per task for quote or invoice Drive files."""
    best: dict[str, dict] = {}
    for row in files or []:
        if not isinstance(row, dict):
            continue
        parsed = parse_slotomania_money_filename(row.get("name") or "", kind=kind)
        if not parsed or not parsed.get("tag"):
            continue
        tasks = resolve_slotomania_money_tasks(db, parsed["tag"])
        if not tasks:
            continue
        ext = parsed["ext"]
        score = 3 if ext == "pdf" else 2 if ext in {"docx", "doc"} else 1
        for task in tasks:
            tid = str(task.get("id") or "")
            if not tid:
                continue
            prev = best.get(tid)
            if prev and prev["score"] > score:
                continue
            if prev and prev["score"] == score and str(prev["parsed"].get("date") or "") >= str(
                parsed.get("date") or ""
            ):
                continue
            best[tid] = {"task": task, "row": row, "parsed": parsed, "score": score}
    return best


def apply_slotomania_drive_invoices(db: dict, files: list[dict] | None) -> bool:
    """Set invoiceStatus=invoiced when a matching invoice file is on Drive.

    Prefers PDF over Word for the same game. One-way: appearing files mark
    Invoiced; removing a file does not clear the stamp. Filenames may match the
    quote name (freeform stem) or SLM_PA_invoice_DATE_tag.
    """
    dirty = False
    stamp = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    for pack in _pick_slotomania_drive_matches(db, files, kind="invoice").values():
        task = pack["task"]
        row = pack["row"]
        parsed = pack["parsed"]
        link = _slotomania_drive_link(row, parsed["ext"])
        changed = False
        if str(task.get("invoiceStatus") or "").strip().lower() not in {"invoiced", "paid"}:
            task["invoiceStatus"] = "invoiced"
            changed = True
        if parsed.get("date") and task.get("invoiceDate") != parsed["date"]:
            task["invoiceDate"] = parsed["date"]
            changed = True
        if parsed.get("invoiceNumber") and task.get("invoiceNumber") != parsed["invoiceNumber"]:
            task["invoiceNumber"] = parsed["invoiceNumber"]
            changed = True
        if link:
            if parsed["ext"] == "pdf":
                if task.get("invoiceUrl") != link:
                    task["invoiceUrl"] = link
                    changed = True
            else:
                if task.get("invoiceDocUrl") != link:
                    task["invoiceDocUrl"] = link
                    changed = True
        if changed:
            dirty = True
            note = f"Drive invoice · {row.get('name')}"
            activity = task.setdefault("activity", [])
            if not any(str(r.get("text") or "") == note for r in activity if isinstance(r, dict)):
                activity.append({"at": stamp, "text": note})
    return dirty


def apply_slotomania_drive_quotes(db: dict, files: list[dict] | None) -> bool:
    """Mark Quoted when a matching file is in LLC/.../SLOTOMANIA/quote.

    File in the folder = quote sent. Prefers PDF over Word. One-way stamp —
    removing a Drive file does not clear quoteStatus / quoteUrl.
    """
    dirty = False
    stamp = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    for pack in _pick_slotomania_drive_matches(db, files, kind="quote").values():
        task = pack["task"]
        row = pack["row"]
        parsed = pack["parsed"]
        link = _slotomania_drive_link(row, parsed["ext"])
        changed = False
        if str(task.get("quoteStatus") or "").strip().lower() not in {"sent", "quoted", "quote"}:
            task["quoteStatus"] = "sent"
            changed = True
        if parsed.get("date") and task.get("quoteDate") != parsed["date"]:
            task["quoteDate"] = parsed["date"]
            changed = True
        if link:
            if parsed["ext"] == "pdf":
                if task.get("quoteUrl") != link:
                    task["quoteUrl"] = link
                    changed = True
            elif not str(task.get("quoteUrl") or "").strip():
                # Excel/Word-only quote still counts as sent.
                task["quoteUrl"] = link
                changed = True
        if changed:
            dirty = True
            note = f"Drive quote · {row.get('name')}"
            activity = task.setdefault("activity", [])
            if not any(str(r.get("text") or "") == note for r in activity if isinstance(r, dict)):
                activity.append({"at": stamp, "text": note})
    return dirty


def _sync_slotomania_money_from_drive(
    db: dict,
    *,
    meta_key: str,
    gap_sec: int,
    list_fn_name: str,
    apply_fn,
    label: str,
    force: bool = False,
) -> bool:
    meta = db.setdefault("meta", {})
    now = datetime.now(timezone.utc)
    if not force:
        raw = str(meta.get(meta_key) or "").strip()
        if raw:
            try:
                prev = datetime.fromisoformat(raw.replace("Z", "+00:00"))
                if (now - prev).total_seconds() < gap_sec:
                    return False
            except ValueError:
                pass
    try:
        import drive_io

        if not drive_io.drive_token():
            return False
        files = getattr(drive_io, list_fn_name)()
    except Exception as e:
        print(f"[slotomania] {label} list: {e}", flush=True)
        return False
    before = str(meta.get(meta_key) or "")
    meta[meta_key] = now.strftime("%Y-%m-%dT%H:%M:%SZ")
    applied = apply_fn(db, files)
    return applied or before != meta[meta_key]


def sync_slotomania_invoices_from_drive(db: dict, *, force: bool = False) -> bool:
    """Throttled Drive pull of Slotomania invoice files → board Invoiced stamps."""
    return _sync_slotomania_money_from_drive(
        db,
        meta_key="slotomaniaInvoiceSyncAt",
        gap_sec=_INVOICE_SYNC_GAP_SEC,
        list_fn_name="list_slotomania_invoices",
        apply_fn=apply_slotomania_drive_invoices,
        label="invoice",
        force=force,
    )


def sync_slotomania_quotes_from_drive(db: dict, *, force: bool = False) -> bool:
    """Throttled Drive pull of Slotomania quote folder → Quoted markers on cards."""
    return _sync_slotomania_money_from_drive(
        db,
        meta_key="slotomaniaQuoteSyncAt",
        gap_sec=_QUOTE_SYNC_GAP_SEC,
        list_fn_name="list_slotomania_quotes",
        apply_fn=apply_slotomania_drive_quotes,
        label="quote",
        force=force,
    )


def actualize_slotomania(db: dict) -> bool:
    """Idempotent Slotomania board heal from the Drive invoice audit.

    Drops cancelled Characters Playable (and remembers the name), then fills
    PO / invoice / quote PDF links on the three live October cards when those
    fields are missing or stale vs the audited Drive files. Never creates cards.
    """
    dirty = False
    tasks = db.setdefault("tasks", [])
    cancelled = {n.strip().lower() for n in CANCELLED_SLOTOMANIA}
    kept: list[dict] = []
    dropped = db.setdefault("droppedNames", [])
    for task in tasks:
        name = str(task.get("name") or "").strip()
        if of_task(task) == SLOTOMANIA and name.lower() in cancelled:
            if name and name not in dropped:
                dropped.append(name)
                dirty = True
            dirty = True
            continue
        kept.append(task)
    if len(kept) != len(tasks):
        db["tasks"] = kept
        tasks = kept
        dirty = True
    for name in CANCELLED_SLOTOMANIA:
        if name not in dropped:
            dropped.append(name)
            dirty = True
    stamp = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    for task in tasks:
        if of_task(task) != SLOTOMANIA:
            continue
        key = str(task.get("name") or "").strip().lower()
        patch = SLOTOMANIA_MONEY_AUDIT.get(key)
        if not patch:
            continue
        changed = False
        for field, value in patch.items():
            cur = task.get(field)
            if cur != value:
                task[field] = value
                changed = True
        if changed:
            dirty = True
            note = (
                f"Audit sync · invoice {patch['invoiceNumber']} · {patch['invoiceDate']} · "
                f"PO {patch['poNumber']} · ${int(patch['invoiceAmount'])}"
            )
            activity = task.setdefault("activity", [])
            if not any(str(row.get("text") or "") == note for row in activity if isinstance(row, dict)):
                activity.append({"at": stamp, "text": note})
    if sync_slotomania_quotes_from_drive(db):
        dirty = True
    if sync_slotomania_invoices_from_drive(db):
        dirty = True
    return dirty


def ensure_tasks(db: dict) -> bool:
    """Normalize live Slotomania cards. Never re-seed deleted ones.

    Board is the source of truth (Excel / Drive only follow). OCTOBER_TASKS is
    fixture/history data for tests — not an auto-create list. Deletes stick via
    droppedNames; load_db must not put those names back on the board.
    """
    dirty = actualize_slotomania(db)
    tasks = db.setdefault("tasks", [])
    sl_names = {
        str(t.get("name") or "").strip().lower()
        for t in tasks
        if of_task(t) == SLOTOMANIA
    }
    if sl_names:
        kept = []
        for task in tasks:
            name = str(task.get("name") or "").strip().lower()
            if (
                of_task(task) == SUPERPLAY
                and name in sl_names
                and str(task.get("source") or "") == "excel"
            ):
                dirty = True
                continue
            kept.append(task)
        if len(kept) != len(tasks):
            db["tasks"] = kept
            tasks = kept
            dirty = True
    for task in tasks:
        cid = of_task(task)
        if cid == SLOTOMANIA:
            if line_of(task) != "SL" or task.get("line") != "SL":
                task["line"] = "SL"
                dirty = True
            if task.get("clientId") != SLOTOMANIA:
                task["clientId"] = SLOTOMANIA
                dirty = True
            if task.get("department") != "Playables":
                task["department"] = "Playables"
                dirty = True
            continue
        if cid == PLAYTIKA:
            # Packs in SGH_RD must show SGH on the board — never a blank line pill.
            want = line_of(task) or "SGH"
            if str(task.get("line") or "").upper() != want:
                task["line"] = want
                dirty = True
            if task.get("clientId") != PLAYTIKA:
                task["clientId"] = PLAYTIKA
                dirty = True
            if task.get("department") != "MGX":
                task["department"] = "MGX"
                dirty = True
    return dirty
