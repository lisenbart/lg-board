"""SUPERPLAY MGX calculator + Superplay invoice (Word), from the studio files."""
from __future__ import annotations

import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import zipfile
from datetime import date, datetime, timedelta, timezone
from io import BytesIO
from pathlib import Path
from urllib.request import urlopen, Request
from urllib.error import URLError

import client_io
import direction_io
import excel_io
import playables_io
from openpyxl import Workbook, load_workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

import board_env

ROOT = Path(__file__).resolve().parent
CALC_PATH = board_env.finance_dir() / "SUPERPLAY_MGX_Calculator.xlsx"
PLAY_CALC_PATH = board_env.finance_dir() / "SUPERPLAY_Playable_Calculator.xlsx"
SLOTO_CALC_PATH = board_env.finance_dir() / "SLOTOMANIA_Calculator.xlsx"
TEMPLATE_DIR = ROOT / "data" / "finance" / "templates"
INVOICES_DIR = ROOT / "data" / "invoices"
W_T = re.compile(r"(<w:t(?:\s[^>]*)?>)(.*?)(</w:t>)", re.DOTALL)
W_P = re.compile(r"<w:p[ >].*?</w:p>", re.DOTALL)
SOFFICE_BINS = [
    "/usr/bin/soffice",
    "/usr/bin/libreoffice",
    "/usr/bin/lowriter",
    "/Applications/LibreOffice.app/Contents/MacOS/soffice",
]
NBU_URL = "https://bank.gov.ua/NBUStatService/v1/statdirectory/exchange?valcode=USD&json"
TAX_PCT = 0.06
# Same 6% as fop_io.FOP_PCT (fop_io reads TAX_PCT — one literal here).
FOP_PCT = TAX_PCT
# Legacy Excel writers for the SuperPlay client only — SoT is client_io.rate_of(client_id, …).
CLIENT_RATE = float(client_io.rate_of(client_io.SUPERPLAY, "mgx"))
PLAYABLE_CLIENT_RATE = float(client_io.rate_of(client_io.SUPERPLAY, "playables"))
MANAGER_RATE = 5.0
PLAYABLE_MANAGER_RATE = 7.0
DESIGNER_RATE = 15.0
FALLBACK_NBU = 41.2
_NBU_CACHE: dict = {"at": 0.0, "data": None}

# SuperPlay DM Playables fixed pack (from 2026-11-15). DS/DD/DX stay hourly.
PLAYABLE_FIXED_FROM = date(2026, 11, 15)
PLAYABLE_FIXED_LINES = frozenset({"DM"})
PLAYABLE_FIXED_CLIENT = 1100.0
PLAYABLE_FIXED_LP = 100.0
PLAYABLE_FIXED_AD = 120.0
PLAYABLE_FIXED_DEV = 160.0
PLAYABLE_FIXED_SOUND = 15.0  # 1h × $15 → Anna
PLAYABLE_SOUND_PERSON_ID = "artdir1"
PLAYABLE_MD_RATE = 15.0

# Client paid as for 20 DM packs while the board only had the cards that already
# existed. Those missing packs stay a prepaid balance until new fixed DM cards
# appear. Do not invent empty pipeline cards to make the counter 20.
DM_PREPAID_PACKS = 5
DM_PREPAID_SEATS = (
    ("manager", "LP", PLAYABLE_FIXED_LP),
    ("artdir2", "AD", PLAYABLE_FIXED_AD),
    ("programmer1", "DEV", PLAYABLE_FIXED_DEV),
    ("artdir1", "Sound", PLAYABLE_FIXED_SOUND),
)


def _fop_seed_ids() -> frozenset[str]:
    """Keep Finance legacy id list aligned with Employees FOP seed profiles."""
    try:
        import fop_io

        return frozenset(fop_io.SEED_PROFILES)
    except Exception:
        return frozenset({"programmer1", "artdir2", "manager"})


# Legacy snapshot field; SoT for who is FOP is people[].fop via Employees.
FOP_PERSON_IDS = _fop_seed_ids()


def person_is_fop(person: dict | None) -> bool:
    try:
        import fop_io

        return fop_io.is_fop(person)
    except Exception:
        return str((person or {}).get("id") or "") in FOP_PERSON_IDS

ONES = [
    "", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine",
    "ten", "eleven", "twelve", "thirteen", "fourteen", "fifteen", "sixteen",
    "seventeen", "eighteen", "nineteen",
]
TENS = ["", "", "twenty", "thirty", "forty", "fifty", "sixty", "seventy", "eighty", "ninety"]


def _join(*parts: str) -> str:
    return " ".join(p for p in parts if p)


def _under_1000(n: int) -> str:
    if n < 20:
        return ONES[n]
    if n < 100:
        return _join(TENS[n // 10], ONES[n % 10]).replace(" ", "-") if n % 10 else TENS[n // 10]
    rest = n % 100
    return _join(ONES[n // 100], "hundred", _under_1000(rest) if rest else "")


def usd_in_words(amount: float) -> str:
    dollars = int(round(float(amount) + 1e-9))
    cents = int(round((float(amount) - int(float(amount))) * 100 + 1e-9)) % 100
    if dollars == 0:
        body = "Zero"
    else:
        chunks = []
        scales = [(1_000_000, "million"), (1_000, "thousand"), (1, "")]
        n = dollars
        for size, name in scales:
            q, n = divmod(n, size)
            if not q:
                continue
            chunks.append(_join(_under_1000(q), name))
        body = " ".join(chunks).strip()
        body = body[0].upper() + body[1:] if body else "Zero"
    return f"{body} United States dollars {cents:02d} cents"


def fetch_nbu(force: bool = False) -> dict:
    """USD/UAH for Money · snapshot · Excel.

    Prefer **Monobank** public ``/bank/currency`` (same as Owner Finance — no token).
    Fall back to bank.gov.ua NBU, then ``FALLBACK_NBU``. Manual ``meta.nbuRate`` is
    no longer the primary source (see ``_nbu_from``).
    """
    now = time.time()
    cached = _NBU_CACHE.get("data")
    if cached and not force:
        src = str(cached.get("source") or "")
        ttl = 1800 if src == "monobank" else (3600 if src == "NBU" else 60)
        if now - float(_NBU_CACHE.get("at") or 0) < ttl:
            return dict(cached)

    # 1) Monobank commercial USD→UAH (public endpoint).
    try:
        import monobank_io

        pack = monobank_io.fetch_usd_uah(force=force)
        rate = float(pack.get("usdUah") or 0)
        if rate > 0:
            at = str(pack.get("at") or "")
            data = {
                "rate": round(rate, 4),
                "date": at[:10] if at else "",
                "source": "monobank",
                "side": str(pack.get("side") or "rateBuy"),
                "cached": bool(pack.get("cached")),
            }
            _NBU_CACHE["at"] = now
            _NBU_CACHE["data"] = data
            return dict(data)
    except Exception:
        pass

    # 2) Official NBU.
    try:
        req = Request(NBU_URL, headers={"User-Agent": "LG-Board/1.0"})
        with urlopen(req, timeout=2) as res:
            import json

            rows = json.loads(res.read().decode("utf-8"))
        row = rows[0] if rows else {}
        rate = float(row.get("rate") or 0)
        if rate <= 0:
            raise ValueError("empty rate")
        data = {
            "rate": round(rate, 4),
            "date": row.get("exchangedate") or "",
            "source": "NBU",
        }
    except (URLError, TimeoutError, ValueError, OSError, IndexError):
        data = {
            "rate": FALLBACK_NBU,
            "date": "",
            "source": "fallback",
        }
    _NBU_CACHE["at"] = now
    _NBU_CACHE["data"] = data
    return dict(data)


def slotomania_playables(db: dict, month: str, meta: dict | None = None, nbu: dict | None = None) -> dict:
    """One pack per Slotomania playable: who to pay, Due / Paid / Waiting."""
    meta = meta or db.get("meta") or {}
    shift_hours = float(meta.get("shiftHours") or 9)
    nbu = _nbu_from(db, nbu)
    fx = float(nbu.get("rate") or FALLBACK_NBU)
    packs = []
    totals = {
        "dueUsd": 0.0,
        "paidUsd": 0.0,
        "waitingUsd": 0.0,
        "dueCount": 0,
        "paidCount": 0,
        "waitingCount": 0,
        "dueHours": 0.0,
        "paidHours": 0.0,
        "waitingHours": 0.0,
    }
    for task in client_io.tasks_for(db, client_io.SLOTOMANIA, month):
        # Heal: pack Paid stamps every seat; person toggles keep the pack flag in sync.
        person_ids = []
        paid_people = crew_paid_people(task)
        people = []
        empl = 0.0
        for person in pay_people(db):
            pid = str(person.get("id") or "")
            ph = excel_io.hours_for_person(task, pid, shift_hours)
            if ph <= 0:
                continue
            person_ids.append(pid)
            rate = person_rate(person, meta=meta, direction=direction_io.PLAYABLES)
            pay = round(ph * rate, 2)
            empl += pay
            people.append(
                {
                    "id": pid,
                    "name": person.get("name") or pid,
                    "role": person.get("role") or "",
                    "hours": round(ph, 1),
                    "rate": rate,
                    "payUsd": pay,
                    "payUah": round(pay * fx, 2),
                    "payOrder": person.get("payOrder") or 99,
                    "bankCard": person.get("bankCard") or "",
                    "iban": person.get("iban") or "",
                    "legalName": person.get("legalName") or "",
                    "jobTitle": person.get("jobTitle") or "",
                    "paid": pid in paid_people or crew_paid(task),
                    "paidAt": paid_people.get(pid) or (task.get("crewPaidAt") if crew_paid(task) else "") or "",
                }
            )
        if crew_paid(task) and person_ids:
            # Legacy pack Paid without per-person map → treat everyone as Paid.
            missing = [pid for pid in person_ids if pid not in paid_people]
            if missing:
                stamp = str(task.get("crewPaidAt") or "") or _utc_stamp()
                paid_people = {pid: paid_people.get(pid) or stamp for pid in person_ids}
                task["crewPaidPeople"] = paid_people
                for row in people:
                    row["paid"] = True
                    row["paidAt"] = paid_people.get(row["id"]) or stamp
        elif person_ids and not crew_paid(task):
            if person_ids and all(pid in paid_people for pid in person_ids):
                stamp = str(max(paid_people.values()) if paid_people else "") or _utc_stamp()
                task["crewPaid"] = True
                task["crewPaidAt"] = stamp
        status = crew_pay_status(task)
        people.sort(key=lambda r: (r.get("payOrder") or 99, r["name"]))
        empl = round(empl, 2)
        hours = round(hours_of(task, shift_hours), 1)
        packs.append(
            {
                "id": task.get("id"),
                "name": task.get("name") or task.get("game") or task.get("id"),
                "game": task.get("game") or "",
                "hours": hours,
                "quoteHours": client_io.quote_hours(task),
                "quoteAmount": client_io.quote_amount(task),
                "crewStatus": status,
                "crewPaid": crew_paid(task),
                "crewPaidAt": str(task.get("crewPaidAt") or ""),
                "moneyStatus": client_io.money_status(task),
                "moneyLabel": client_io.money_label(task),
                "people": people,
                "emplUsd": empl,
                "emplUah": round(empl * fx, 2),
            }
        )
        if status in {"due", "paid", "waiting"}:
            totals[f"{status}Usd"] = round(totals[f"{status}Usd"] + empl, 2)
            totals[f"{status}Count"] += 1
            totals[f"{status}Hours"] = round(totals[f"{status}Hours"] + hours, 1)
    return {"playables": packs, **totals}


def combine_playables(packs: list, ids) -> list[dict]:
    """Merge crew rows for a pay pack (Andrew once for Snakes + Battle Ship)."""
    want = {str(i).strip() for i in (ids or []) if str(i or "").strip()}
    merged: dict[str, dict] = {}
    for pack in packs or []:
        if str(pack.get("id") or "") not in want:
            continue
        for row in pack.get("people") or []:
            pid = str(row.get("id") or "")
            if not pid:
                continue
            cur = merged.get(pid)
            if not cur:
                merged[pid] = dict(row)
                continue
            cur["hours"] = round(float(cur.get("hours") or 0) + float(row.get("hours") or 0), 1)
            cur["payUsd"] = round(float(cur.get("payUsd") or 0) + float(row.get("payUsd") or 0), 2)
            cur["payUah"] = round(float(cur.get("payUah") or 0) + float(row.get("payUah") or 0), 2)
    return sorted(merged.values(), key=lambda r: (r.get("payOrder") or 99, r.get("name") or ""))


def _parse_day(raw) -> date | None:
    if raw is None or raw == "":
        return None
    text = str(raw).strip()
    if not text:
        return None
    try:
        return date.fromisoformat(text[:10])
    except ValueError:
        pass
    for fmt in ("%d.%m.%Y", "%d/%m/%Y", "%Y/%m/%d"):
        try:
            return datetime.strptime(text[:10], fmt).date()
        except ValueError:
            continue
    return None


def task_board_day(task: dict | None) -> date | None:
    """Best available calendar day on a playable card for fixed cutover."""
    task = task or {}
    for key in ("createdAt", "openedAt", "created", "deadline", "due", "dueDate"):
        day = _parse_day(task.get(key))
        if day:
            return day
    return None


def playable_billing_mode(task: dict | None) -> str:
    """hourly | fixed — SuperPlay DM only (from 2026-11-15); DS/DD/DX and others stay hourly."""
    task = task or {}
    flag = str(task.get("playableBilling") or task.get("billing") or "").strip().lower()
    if flag in {"hourly", "hour", "h"}:
        return "hourly"
    if not direction_io.is_playables(task):
        return "hourly"
    if not client_io.is_superplay(task):
        return "hourly"
    line = str(client_io.line_of(task) or "").strip().upper()
    if line not in PLAYABLE_FIXED_LINES:
        return "hourly"
    if flag in {"fixed", "fix", "f", "pack"}:
        return "fixed"
    ym = str(task.get("month") or "")
    if ym and ym < "2026-11":
        return "hourly"
    if ym and ym > "2026-11":
        return "fixed"
    day = task_board_day(task)
    if day is None:
        # Nov 2026 without a day: DM packs after the deal → fixed.
        return "fixed" if (not ym or ym >= "2026-11") else "hourly"
    return "fixed" if day >= PLAYABLE_FIXED_FROM else "hourly"


def _seat_row(
    person: dict | None,
    *,
    pid: str,
    seat: str,
    pay_usd: float,
    hours: float = 0.0,
    rate: float | None = None,
    fx: float = FALLBACK_NBU,
) -> dict:
    person = person or {}
    pay = round(float(pay_usd or 0), 2)
    return {
        "id": pid,
        "name": person.get("name") or pid,
        "role": person.get("role") or "",
        "seat": seat,
        "hours": round(float(hours or 0), 1),
        "rate": rate,
        "payUsd": pay,
        "payUah": round(pay * float(fx or FALLBACK_NBU), 2),
        "payOrder": person.get("payOrder") or 99,
        "bankCard": person.get("bankCard") or "",
        "iban": person.get("iban") or "",
        "legalName": person.get("legalName") or "",
        "jobTitle": person.get("jobTitle") or "",
        "fop": person_is_fop(person),
    }


def superplay_fixed_pack_seats(task: dict, people: list[dict] | None = None, fx: float = FALLBACK_NBU) -> list[dict]:
    """Fixed seats on one SuperPlay playable: LP / AD / DEV / sound→Anna / MD hourly extras."""
    people = people or []
    by_id = {str(p.get("id") or ""): p for p in people}
    seats: list[dict] = []

    lp_id = str(task.get("producerId") or "manager").strip() or "manager"
    seats.append(
        _seat_row(by_id.get(lp_id), pid=lp_id, seat="LP", pay_usd=PLAYABLE_FIXED_LP, fx=fx)
    )

    ad = playables_io.ad_id(task, people)
    if ad:
        seats.append(
            _seat_row(by_id.get(ad), pid=ad, seat="AD", pay_usd=PLAYABLE_FIXED_AD, fx=fx)
        )

    dev = str(task.get("programmerId") or "").strip()
    if dev:
        seats.append(
            _seat_row(by_id.get(dev), pid=dev, seat="DEV", pay_usd=PLAYABLE_FIXED_DEV, fx=fx)
        )

    sound_id = PLAYABLE_SOUND_PERSON_ID
    seats.append(
        _seat_row(
            by_id.get(sound_id),
            pid=sound_id,
            seat="Sound",
            pay_usd=PLAYABLE_FIXED_SOUND,
            hours=1.0,
            rate=PLAYABLE_MD_RATE,
            fx=fx,
        )
    )

    motion_id = str(task.get("motionId") or "").strip()
    motion_h = excel_io.round_hours(task.get("motionHours"))
    if motion_id and motion_h > 0:
        seats.append(
            _seat_row(
                by_id.get(motion_id),
                pid=motion_id,
                seat="MD",
                pay_usd=round(motion_h * PLAYABLE_MD_RATE, 2),
                hours=motion_h,
                rate=PLAYABLE_MD_RATE,
                fx=fx,
            )
        )

    # Same person can hold AD + Sound (Anna): keep separate seat rows for clarity.
    return seats


def _fixed_dm_tasks(db: dict) -> list[dict]:
    out: list[dict] = []
    for task in db.get("tasks") or []:
        if playable_billing_mode(task) == "fixed" and task.get("id"):
            out.append(task)
    return out


def _dm_task_order_key(task: dict) -> tuple[str, str]:
    created = ""
    for row in task.get("activity") or []:
        text = str((row or {}).get("text") or "")
        if text.startswith("Created"):
            created = str((row or {}).get("at") or "")
            break
    if not created:
        created = str(task.get("createdAt") or task.get("statusAt") or "")
    return (created, str(task.get("id") or ""))


def dm_prepaid_view(db: dict, *, fx: float | None = None) -> dict:
    """Prepaid DM packs: baseline cards stay billed; later cards consume the balance."""
    meta = db.get("meta") or {}
    raw = meta.get("dmPrepaid")
    inactive = {
        "active": False,
        "packsTotal": 0,
        "packsLeft": 0,
        "packsUsed": 0,
        "consumedTaskIds": [],
        "coveredSeats": {},
        "clientReceivedUsd": 0.0,
        "clientLeftUsd": 0.0,
        "peoplePaidUsd": 0.0,
        "peopleLeftUsd": 0.0,
        "people": [],
    }
    if not isinstance(raw, dict) or not isinstance(raw.get("baselineTaskIds"), list):
        return inactive
    try:
        total = int(raw.get("packsTotal") or DM_PREPAID_PACKS)
    except (TypeError, ValueError):
        total = DM_PREPAID_PACKS
    if total <= 0:
        return inactive
    fx_rate = float(fx if fx is not None else FALLBACK_NBU)
    baseline = {str(item) for item in raw.get("baselineTaskIds") or [] if item}
    newcomers = [task for task in _fixed_dm_tasks(db) if str(task.get("id") or "") not in baseline]
    newcomers.sort(key=_dm_task_order_key)
    consumed = newcomers[:total]
    people_src = {str(p.get("id") or ""): p for p in pay_people(db)}
    pools: dict[str, dict] = {}
    for pid, seat, rate in DM_PREPAID_SEATS:
        person = people_src.get(pid) or {"id": pid}
        fop = person_is_fop(person)
        unit = round(float(rate) * (1.0 + FOP_PCT), 2) if fop else round(float(rate), 2)
        pools[pid] = {
            "id": pid,
            "name": person.get("name") or pid,
            "seat": seat,
            "rateUsd": float(rate),
            "fop": fop,
            "unitUsd": unit,
            "packsTotal": total,
            "packsUsed": 0,
            "packsLeft": total,
        }
    covered: dict[str, list[dict]] = {}
    consumed_ids: list[str] = []
    for task in consumed:
        tid = str(task.get("id") or "")
        consumed_ids.append(tid)
        hit: list[dict] = []
        for seat in superplay_fixed_pack_seats(task, list(people_src.values()), fx=fx_rate):
            pid = str(seat.get("id") or "")
            seat_name = str(seat.get("seat") or "")
            pool = pools.get(pid)
            if not pool or seat_name != pool["seat"]:
                continue
            if int(pool["packsLeft"]) <= 0:
                continue
            pool["packsLeft"] = int(pool["packsLeft"]) - 1
            pool["packsUsed"] = int(pool["packsUsed"]) + 1
            hit.append({"id": pid, "seat": seat_name})
        covered[tid] = hit
    people_rows = []
    people_paid = 0.0
    people_left = 0.0
    for pid, _seat, _rate in DM_PREPAID_SEATS:
        pool = pools[pid]
        paid = round(float(pool["unitUsd"]) * total, 2)
        left = round(float(pool["unitUsd"]) * int(pool["packsLeft"]), 2)
        people_paid = round(people_paid + paid, 2)
        people_left = round(people_left + left, 2)
        people_rows.append(
            {
                "id": pid,
                "name": pool["name"],
                "seat": pool["seat"],
                "packsTotal": total,
                "packsUsed": int(pool["packsUsed"]),
                "packsLeft": int(pool["packsLeft"]),
                "rateUsd": pool["rateUsd"],
                "fop": pool["fop"],
                "unitUsd": pool["unitUsd"],
                "paidUsd": paid,
                "leftUsd": left,
                "leftUah": round(left * fx_rate, 2),
            }
        )
    used = len(consumed_ids)
    left_packs = max(0, total - used)
    client_received = round(total * PLAYABLE_FIXED_CLIENT, 2)
    client_left = round(left_packs * PLAYABLE_FIXED_CLIENT, 2)
    return {
        "active": True,
        "packsTotal": total,
        "packsLeft": left_packs,
        "packsUsed": used,
        "baselineCount": len(baseline),
        "consumedTaskIds": consumed_ids,
        "coveredSeats": covered,
        "clientPerPack": PLAYABLE_FIXED_CLIENT,
        "clientReceivedUsd": client_received,
        "clientLeftUsd": client_left,
        "clientLeftUah": round(client_left * fx_rate, 2),
        "peoplePaidUsd": people_paid,
        "peopleLeftUsd": people_left,
        "peopleLeftUah": round(people_left * fx_rate, 2),
        "people": people_rows,
    }


def ensure_dm_prepaid(db: dict) -> bool:
    """Seed the prepaid DM balance once from the fixed cards that already exist."""
    meta = db.setdefault("meta", {})
    raw = meta.get("dmPrepaid")
    dirty = False
    if not isinstance(raw, dict) or not isinstance(raw.get("baselineTaskIds"), list):
        ids = sorted({str(task.get("id") or "") for task in _fixed_dm_tasks(db) if task.get("id")})
        meta["dmPrepaid"] = {
            "packsTotal": DM_PREPAID_PACKS,
            "baselineTaskIds": ids,
            "consumedTaskIds": [],
            "seededAt": _utc_stamp(),
        }
        raw = meta["dmPrepaid"]
        dirty = True
    view = dm_prepaid_view(db)
    consumed = list(view.get("consumedTaskIds") or [])
    if list(raw.get("consumedTaskIds") or []) != consumed:
        raw["consumedTaskIds"] = consumed
        dirty = True
    return dirty


def superplay_playable_fixed(db: dict, month: str, meta: dict | None = None, nbu: dict | None = None) -> dict:
    """Fixed-pack SuperPlay Playables for Finance page 2 + FOP 6% on monthly payout."""
    meta = meta or db.get("meta") or {}
    shift_hours = float(meta.get("shiftHours") or 9)
    nbu = _nbu_from(db, nbu)
    fx = float(nbu.get("rate") or FALLBACK_NBU)
    people = pay_people(db)
    by_id = {str(p.get("id") or ""): p for p in people}
    play_rate = direction_io.client_rate(direction_io.PLAYABLES, meta)

    packs: list[dict] = []
    hourly_only = 0
    hourly_hours = 0.0
    hourly_client_in = 0.0
    hourly_empl = 0.0
    hourly_mgr_h = 0.0
    pay_acc: dict[str, dict] = {}
    prepaid = dm_prepaid_view(db, fx=fx)
    covered_ids = set(prepaid.get("consumedTaskIds") or [])
    covered_seats = prepaid.get("coveredSeats") or {}

    for task in excel_io.tasks_for_finance(db, month):
        if not direction_io.is_playables(task) or not client_io.is_superplay(task):
            continue
        if playable_billing_mode(task) != "fixed":
            hourly_only += 1
            h = round(hours_of(task, shift_hours), 1)
            hourly_hours = round(hourly_hours + h, 1)
            hourly_client_in = round(hourly_client_in + h * play_rate, 2)
            hourly_mgr_h = round(hourly_mgr_h + playables_io.producer_hours(task), 1)
            for person in people:
                pid = str(person.get("id") or "")
                if not pid or person.get("role") == "manager":
                    continue
                ph = excel_io.hours_for_person(task, pid, shift_hours)
                if ph <= 0:
                    continue
                hourly_empl = round(
                    hourly_empl + ph * person_rate(person, meta=meta, direction=direction_io.PLAYABLES),
                    2,
                )
            continue
        seats = superplay_fixed_pack_seats(task, people, fx=fx)
        empl = round(sum(float(s.get("payUsd") or 0) for s in seats), 2)
        hours = round(hours_of(task, shift_hours), 1)
        hourly_client = round(hours * play_rate, 2)
        tid = str(task.get("id") or "")
        covered = tid in covered_ids
        covered_here = {
            (str(item.get("id") or ""), str(item.get("seat") or ""))
            for item in (covered_seats.get(tid) or [])
        }
        pack_due = 0.0
        for seat in seats:
            key = (str(seat.get("id") or ""), str(seat.get("seat") or ""))
            seat_covered = covered and key in covered_here
            seat["prepaid"] = seat_covered
            seat["payDueUsd"] = 0.0 if seat_covered else round(float(seat.get("payUsd") or 0), 2)
            pack_due = round(pack_due + float(seat["payDueUsd"]), 2)
        client_pack = 0.0 if covered else PLAYABLE_FIXED_CLIENT
        pack = {
            "id": task.get("id"),
            "name": task.get("name") or task.get("game") or task.get("id"),
            "game": task.get("game") or "",
            "line": client_io.line_of(task),
            "hours": hours,
            "billing": "fixed",
            "prepaid": covered,
            "clientIn": client_pack,
            "hourlyClientIn": hourly_client,
            "deltaClientIn": round(client_pack - hourly_client, 2),
            "emplUsd": empl,
            "emplDueUsd": pack_due,
            "emplUah": round(empl * fx, 2),
            "people": seats,
        }
        packs.append(pack)
        for seat in seats:
            pid = str(seat.get("id") or "")
            if not pid:
                continue
            cur = pay_acc.get(pid)
            if not cur:
                person = by_id.get(pid) or {}
                pay_acc[pid] = {
                    "id": pid,
                    "name": seat.get("name") or person.get("name") or pid,
                    "role": seat.get("role") or person.get("role") or "",
                    "payOrder": seat.get("payOrder") or person.get("payOrder") or 99,
                    "bankCard": seat.get("bankCard") or person.get("bankCard") or "",
                    "iban": seat.get("iban") or person.get("iban") or "",
                    "legalName": seat.get("legalName") or person.get("legalName") or "",
                    "jobTitle": seat.get("jobTitle") or person.get("jobTitle") or "",
                    "packs": 0,
                    "packsCovered": 0,
                    "hours": 0.0,
                    "payUsd": 0.0,
                    "payDueUsd": 0.0,
                    "seats": [],
                    "fop": person_is_fop(person),
                }
                cur = pay_acc[pid]
            cur["packs"] += 1
            if seat.get("prepaid"):
                cur["packsCovered"] = int(cur.get("packsCovered") or 0) + 1
            cur["hours"] = round(float(cur["hours"]) + float(seat.get("hours") or 0), 1)
            cur["payUsd"] = round(float(cur["payUsd"]) + float(seat.get("payUsd") or 0), 2)
            cur["payDueUsd"] = round(float(cur.get("payDueUsd") or 0) + float(seat.get("payDueUsd") or 0), 2)
            cur["seats"].append(seat.get("seat") or "")

    payroll = []
    for row in pay_acc.values():
        base = round(float(row.get("payUsd") or 0), 2)
        person = by_id.get(str(row.get("id") or ""))
        row["fop"] = person_is_fop(person) if person is not None else bool(row.get("fop"))
        fop = round(base * FOP_PCT, 2) if row.get("fop") else 0.0
        due = round(float(row.get("payDueUsd") or 0), 2)
        due_fop = round(due * FOP_PCT, 2) if row.get("fop") else 0.0
        row["payUsd"] = base
        row["fopUsd"] = fop
        row["payWithFopUsd"] = round(base + fop, 2)
        row["payUah"] = round(base * fx, 2)
        row["fopUah"] = round(fop * fx, 2)
        row["payWithFopUah"] = round((base + fop) * fx, 2)
        row["payDueUsd"] = due
        row["fopDueUsd"] = due_fop
        row["payDueWithFopUsd"] = round(due + due_fop, 2)
        row["payDueUah"] = round(due * fx, 2)
        row["fopDueUah"] = round(due_fop * fx, 2)
        row["payDueWithFopUah"] = round((due + due_fop) * fx, 2)
        row["packsCovered"] = int(row.get("packsCovered") or 0)
        row["seats"] = sorted({s for s in row.get("seats") or [] if s})
        payroll.append(row)
    payroll.sort(key=lambda r: (r.get("payOrder") or 99, r.get("name") or ""))

    covered_count = sum(1 for pack in packs if pack.get("prepaid"))
    billable_count = len(packs) - covered_count
    client_in = round(sum(float(pack.get("clientIn") or 0) for pack in packs), 2)
    empl_base = round(sum(float(r.get("payUsd") or 0) for r in payroll), 2)
    empl_fop = round(sum(float(r.get("fopUsd") or 0) for r in payroll), 2)
    empl = round(empl_base + empl_fop, 2)
    empl_due_base = round(sum(float(r.get("payDueUsd") or 0) for r in payroll), 2)
    empl_due_fop = round(sum(float(r.get("fopDueUsd") or 0) for r in payroll), 2)
    empl_due = round(empl_due_base + empl_due_fop, 2)
    hourly_client = round(sum(float(p.get("hourlyClientIn") or 0) for p in packs), 2)
    mgr = next((p for p in people if p.get("role") == "manager"), None)
    if hourly_mgr_h > 0 and mgr:
        hourly_empl = round(
            hourly_empl + hourly_mgr_h * person_rate(mgr, meta=meta, direction=direction_io.PLAYABLES),
            2,
        )
    hourly_play = {
        "hours": round(hourly_hours, 1),
        "projects": hourly_only,
        "clientIn": round(hourly_client_in, 2),
        "empl": round(hourly_empl, 2),
        "rate": play_rate,
    }
    return {
        "from": PLAYABLE_FIXED_FROM.isoformat(),
        "clientPerPack": PLAYABLE_FIXED_CLIENT,
        "seats": {
            "LP": PLAYABLE_FIXED_LP,
            "AD": PLAYABLE_FIXED_AD,
            "DEV": PLAYABLE_FIXED_DEV,
            "Sound": PLAYABLE_FIXED_SOUND,
            "MD": PLAYABLE_MD_RATE,
        },
        "fopPct": FOP_PCT,
        "fopPersonIds": sorted(FOP_PERSON_IDS),
        "packs": packs,
        "payroll": payroll,
        "packCount": len(packs),
        "billablePackCount": billable_count,
        "coveredPackCount": covered_count,
        "hourlyOnlyCount": hourly_only,
        "hourlyPlay": hourly_play,
        "clientIn": client_in,
        "hourlyClientIn": hourly_client,
        "deltaClientIn": round(client_in - hourly_client, 2),
        "emplBase": empl_base,
        "emplFop": empl_fop,
        "empl": empl,
        "emplDueBase": empl_due_base,
        "emplDueFop": empl_due_fop,
        "emplDue": empl_due,
        "emplUah": round(empl * fx, 2),
        "emplDueUah": round(empl_due * fx, 2),
        "clientInUah": round(client_in * fx, 2),
        "prepaid": prepaid,
    }


def _utc_stamp() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


# --- paid flags (Finance owns payout stamps; Client only owns quote/PO money fields) ---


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
    if not client_io.is_slotomania(task):
        return ""
    if crew_paid(task):
        return "paid"
    if not client_io.hours_approved(task):
        return "waiting"
    return "due"


def crew_person_ids(task: dict, db: dict | None = None) -> list[str]:
    """People with hours on this Slotomania card (same seats Employeers pays)."""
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
        if str(task.get("id") or "") != tid or not client_io.is_slotomania(task):
            continue
        people = crew_person_ids(task, db)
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
        if not client_io.is_slotomania(task):
            continue
        people = crew_person_ids(task, db)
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
    """meta.employeePaid[client][month] → { payKey → stamp }.

    Keys (newest first):
      - ``hourly:{dir}:{personId}`` — hours payout (MGX / Playables hourly / …)
      - ``fixed:{dir}:{personId}`` — SuperPlay Playables fixed DM seats
      - legacy ``{dir}:{personId}`` / bare ``personId`` — treated as **hourly** only
    Hourly and fixed Paid must never share a key.
    """
    cid = client_io.norm(client_id) or client_io.SUPERPLAY
    ym = str(month or "").strip()
    root = ((db or {}).get("meta") or {}).get("employeePaid")
    if not isinstance(root, dict):
        return {}
    by_client = root.get(cid)
    if not isinstance(by_client, dict):
        return {}
    by_month = by_client.get(ym)
    return dict(by_month) if isinstance(by_month, dict) else {}


def norm_employee_pay_mode(mode: str | None) -> str:
    raw = str(mode or "").strip().lower()
    if raw in {"fixed", "fix", "f", "pack", "dm"}:
        return "fixed"
    return "hourly"


def employee_paid_key(person_id: str, direction: str = "", mode: str = "hourly") -> str:
    """SoT key for one person Paid stamp on Money · Payouts.

    ``mode`` is ``hourly`` or ``fixed`` — Playables hours and fixed DM are
    different payouts and must not flip together.
    """
    pid = str(person_id or "").strip()
    direction = str(direction or "").strip().lower()
    pay_mode = norm_employee_pay_mode(mode)
    if direction in {"mgx", "playables", "slotomania"}:
        return f"{pay_mode}:{direction}:{pid}"
    if pay_mode == "fixed":
        return f"fixed:{pid}"
    return pid


def employee_paid_legacy_keys(person_id: str, direction: str = "") -> list[str]:
    """Pre-mode keys that counted as hourly before hourly/fixed split."""
    pid = str(person_id or "").strip()
    direction = str(direction or "").strip().lower()
    out: list[str] = []
    if direction in {"mgx", "playables", "slotomania"}:
        out.append(f"{direction}:{pid}")
    if pid:
        out.append(pid)
    return out


def is_employee_paid(
    db: dict | None,
    client_id: str,
    month: str,
    person_id: str,
    direction: str = "",
    mode: str = "hourly",
) -> bool:
    paid = employee_paid_map(db, client_id, month)
    pay_mode = norm_employee_pay_mode(mode)
    key = employee_paid_key(person_id, direction, pay_mode)
    if key in paid:
        return True
    # Legacy dir:person / bare person only apply to hourly — never to fixed DM.
    if pay_mode != "hourly":
        return False
    for legacy in employee_paid_legacy_keys(person_id, direction):
        if legacy in paid:
            return True
    return False


def set_employee_paid(
    db: dict,
    client_id: str,
    month: str,
    person_id: str,
    paid: bool,
    direction: str = "",
    at: str = "",
    mode: str = "hourly",
) -> int:
    """Toggle Paid for one person on Money · Payouts (hours vs fixed separately)."""
    cid = client_io.norm(client_id) or client_io.SUPERPLAY
    ym = str(month or "").strip()
    pid = str(person_id or "").strip()
    if not ym or not pid:
        return 0
    pay_mode = norm_employee_pay_mode(mode)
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
    key = employee_paid_key(pid, direction, pay_mode)
    legacy = employee_paid_legacy_keys(pid, direction) if pay_mode == "hourly" else []
    if paid:
        changed = 0
        if key not in by_month:
            by_month[key] = stamp
            changed = 1
        # Drop ambiguous legacy keys so they cannot light up the other mode.
        for old in legacy:
            if old in by_month and old != key:
                by_month.pop(old, None)
                changed = 1
        return changed
    changed = 0
    if key in by_month:
        by_month.pop(key, None)
        changed = 1
    for old in legacy:
        if old in by_month:
            by_month.pop(old, None)
            changed = 1
    if not changed:
        return 0
    if not by_month:
        by_client.pop(ym, None)
    if not by_client:
        root.pop(cid, None)
    return 1


def hours_of(task: dict, shift_hours: float = 9) -> float:
    """Board / bank / CLIENT IN hours — same as excel_io.client_hours.

    Playtika: people hours (assigneeHours + help), not a stale task.hours field.
    SuperPlay / Slotomania: task.hours, else shifts × shiftHours.
    """
    return excel_io.client_hours(task, shift_hours)


def default_pay_rate(person: dict | None, meta: dict | None = None, direction: str = "mgx") -> float:
    meta = meta or {}
    if person and person.get("role") == "manager":
        if direction_io.norm_dir(direction) == direction_io.PLAYABLES:
            return PLAYABLE_MANAGER_RATE
        raw = meta.get("managerRateUsd")
        fallback = MANAGER_RATE
    else:
        raw = meta.get("designerRateUsd")
        fallback = DESIGNER_RATE
    if raw is None or raw == "":
        return fallback
    try:
        n = float(raw)
    except (TypeError, ValueError):
        return fallback
    return n if n >= 0 else fallback


def person_rate(person: dict | None, default: float | None = None, meta: dict | None = None, direction: str = "mgx") -> float:
    fallback = default if default is not None else default_pay_rate(person, meta, direction)
    if not person:
        return fallback
    return direction_io.person_rate_for(person, direction, fallback)


def _nbu_from(db: dict, nbu: dict | None = None) -> dict:
    """Resolve FX: explicit pack → live Monobank/NBU → legacy meta.nbuRate → fallback."""
    if nbu and nbu.get("rate"):
        try:
            rate = float(nbu.get("rate"))
            if rate > 0:
                return {
                    "rate": round(rate, 4),
                    "date": str(nbu.get("date") or ""),
                    "source": str(nbu.get("source") or "passed"),
                }
        except (TypeError, ValueError):
            pass
    live = fetch_nbu()
    if float(live.get("rate") or 0) > 0 and str(live.get("source") or "") != "fallback":
        return live
    meta = (db or {}).get("meta") or {}
    if meta.get("nbuRate"):
        try:
            rate = float(meta.get("nbuRate"))
            if rate > 0:
                return {"rate": round(rate, 4), "date": "", "source": "manual"}
        except (TypeError, ValueError):
            pass
    return live if float(live.get("rate") or 0) > 0 else {
        "rate": FALLBACK_NBU,
        "date": "",
        "source": "fallback",
    }


def _by_pay_order(people: list[dict]) -> list[dict]:
    return sorted(people, key=lambda p: (p.get("payOrder") or 99, p.get("name") or ""))


def hours_people(db: dict) -> list[dict]:
    """Performers: TL / MD on MGX, AD / Dev / Motion on Playables."""
    return _by_pay_order(
        [
            p
            for p in db.get("people") or []
            if p.get("role") in {"teamlead", "designer", "art_director", "programmer"}
        ]
    )


def empl_people(db: dict) -> list[dict]:
    """Calculator EMPL columns: manager, then performers."""
    mgr = [p for p in db.get("people") or [] if p.get("role") == "manager"]
    return _by_pay_order(mgr) + hours_people(db)


def pay_people(db: dict) -> list[dict]:
    return empl_people(db)


_STALE_BANK_CARDS = {
    "432345037851582": "4323345037851582",
}


def normalize_bank_card(raw) -> str:
    return re.sub(r"\D", "", str(raw or ""))


def normalize_iban(raw) -> str:
    return "".join(str(raw or "").split()).upper()


def apply_bank_card_fixes(db: dict) -> bool:
    """One-shot typo fixes so a later Employeers write does not undo a sheet edit."""
    dirty = False
    for person in db.get("people") or []:
        raw = normalize_bank_card(person.get("bankCard"))
        nxt = _STALE_BANK_CARDS.get(raw)
        if nxt:
            person["bankCard"] = nxt
            dirty = True
    return dirty


def bill_rate_for_task(task: dict | None, meta: dict | None = None) -> float:
    """Client $/h for a Work card: always from that client's registry.

    SuperPlay alone still honors old desk meta knobs (clientRateUsd /
    playableClientRateUsd). Other clients never inherit SuperPlay rates.
    """
    direction = direction_io.of_task(task)
    cid = client_io.of_task(task)
    if client_io.is_superplay(task):
        return float(direction_io.client_rate(direction, meta))
    return float(client_io.rate_of(cid, direction))


def _pay_row(person: dict, meta: dict | None = None) -> dict:
    return {
        "id": person.get("id"),
        "name": person.get("name") or person.get("id"),
        "legalName": person.get("legalName") or "",
        "jobTitle": person.get("jobTitle") or "",
        "bank": person.get("bank") or "",
        "bankCard": person.get("bankCard") or "",
        "iban": person.get("iban") or "",
        "phone": person.get("phone") or "",
        "payOrder": person.get("payOrder") or 99,
        "role": person.get("role") or "",
        "rate": person_rate(person, meta=meta),
        "projects": 0,
        "shifts": 0.0,
        "hours": 0.0,
        "payUsd": 0.0,
        "allHours": person.get("role") == "manager",
    }


def snapshot(db: dict, month: str, nbu: dict | None = None) -> dict:
    meta = db.get("meta") or {}
    tax = float(meta.get("taxPct") if meta.get("taxPct") is not None else TAX_PCT)
    shift_hours = float(meta.get("shiftHours") or 9)
    nbu = _nbu_from(db, nbu)
    fx = float(nbu.get("rate") or FALLBACK_NBU)
    tasks = excel_io.tasks_for_finance(db, month)
    hours_source = f"board · {excel_io.sheet_name_for(month)}"
    pay = {p["id"]: _pay_row(p, meta) for p in pay_people(db)}
    for row in pay.values():
        row["rateMgx"] = person_rate(next((p for p in db.get("people") or [] if p.get("id") == row["id"]), None), meta=meta, direction="mgx")
        row["ratePlay"] = person_rate(next((p for p in db.get("people") or [] if p.get("id") == row["id"]), None), meta=meta, direction="playables")
        row["hoursMgx"] = 0.0
        row["hoursPlay"] = 0.0
        row["hoursSl"] = 0.0
        row["hoursPt"] = 0.0
        row["payUsd"] = 0.0
        row["payUsdMgx"] = 0.0
        row["payUsdPlay"] = 0.0
        row["payUsdSl"] = 0.0
        row["payUsdPt"] = 0.0
        row["allHours"] = False
    unassigned = {"projects": 0, "shifts": 0.0, "hours": 0.0}
    by_line = []
    buckets = {}
    for dir_key, dir_label in ((direction_io.MGX, "MGX"), (direction_io.PLAYABLES, "Playable")):
        # Seed empty SuperPlay line buckets from that client’s rates (finance_tasks are SuperPlay).
        rate = client_io.rate_of(client_io.SUPERPLAY, dir_key)
        for line in direction_io.KNOWN_LINES:
            buckets[(dir_key, line)] = {
                "direction": dir_key,
                "label": f"{dir_label} {line}",
                "line": line,
                "projects": 0,
                "shifts": 0.0,
                "hours": 0.0,
                "bill": 0.0,
                "rate": rate,
            }
    # Per-client Work lanes kept apart for Employeers.
    mgr_hours = {
        direction_io.MGX: 0.0,
        direction_io.PLAYABLES: 0.0,
        client_io.SLOTOMANIA: 0.0,
        client_io.PLAYTIKA: 0.0,
    }
    mgr_projects = {
        direction_io.MGX: 0,
        direction_io.PLAYABLES: 0,
        client_io.SLOTOMANIA: 0,
        client_io.PLAYTIKA: 0,
    }
    for t in tasks:
        direction = direction_io.of_task(t)
        line = client_io.line_of(t)
        # Bill from the Client record on the card (meta override only for SuperPlay desk knobs).
        rate = bill_rate_for_task(t, meta)
        if (direction, line) not in buckets:
            buckets[(direction, line)] = {
                "direction": direction,
                "label": f"{'Playable' if direction == direction_io.PLAYABLES else 'MGX'} {line}",
                "line": line,
                "projects": 0,
                "shifts": 0.0,
                "hours": 0.0,
                "bill": 0.0,
                "rate": rate,
            }
        h = hours_of(t, shift_hours)
        sh = float(t.get("shifts") or 0)
        bucket = buckets[(direction, line)]
        bucket["projects"] += 1
        bucket["shifts"] += sh
        bucket["hours"] += h
        bucket["bill"] += h * rate
        if direction == direction_io.PLAYABLES:
            mgr_h = playables_io.producer_hours(t)
        else:
            mgr_h = h
        mgr_hours[direction] += mgr_h
        mgr_projects[direction] += 1
        allocated = 0.0
        for pid, row in list(pay.items()):
            if row.get("role") == "manager":
                continue
            ph = excel_io.hours_for_person(t, pid, shift_hours)
            if ph <= 0:
                continue
            pay_rate = person_rate(
                next((p for p in db.get("people") or [] if p.get("id") == pid), None),
                meta=meta,
                direction=direction,
            )
            row["projects"] += 1
            row["shifts"] += round(ph / shift_hours, 2) if shift_hours and direction == direction_io.MGX else 0
            row["hours"] += ph
            row["payUsd"] += ph * pay_rate
            if direction == direction_io.PLAYABLES:
                row["hoursPlay"] += ph
                row["payUsdPlay"] += ph * pay_rate
            else:
                row["hoursMgx"] += ph
                row["payUsdMgx"] += ph * pay_rate
            allocated = round(allocated + ph, 1)
        leftover = round(max(0.0, (mgr_h if direction == direction_io.PLAYABLES else h) - allocated), 1)
        if leftover > 0.05 and direction == direction_io.MGX:
            unassigned["projects"] += 1
            unassigned["shifts"] += round(leftover / shift_hours, 2) if shift_hours else sh
            unassigned["hours"] += leftover
    sl_tasks = client_io.tasks_for(db, client_io.SLOTOMANIA, month)
    sl_rate = client_io.rate_of(client_io.SLOTOMANIA, direction_io.PLAYABLES)
    sl_hours = 0.0
    sl_bill = 0.0
    sl_quote_h = 0.0
    sl_quote_bill = 0.0
    for t in sl_tasks:
        direction = direction_io.PLAYABLES
        h = hours_of(t, shift_hours)
        sl_hours += h
        sl_bill += h * sl_rate
        sl_quote_h += client_io.quote_hours(t)
        sl_quote_bill += client_io.quote_amount(t)
        mgr_h = playables_io.producer_hours(t)
        mgr_hours[client_io.SLOTOMANIA] += mgr_h
        mgr_projects[client_io.SLOTOMANIA] += 1
        allocated = 0.0
        for pid, row in list(pay.items()):
            if row.get("role") == "manager":
                continue
            ph = excel_io.hours_for_person(t, pid, shift_hours)
            if ph <= 0:
                continue
            pay_rate = person_rate(
                next((p for p in db.get("people") or [] if p.get("id") == pid), None),
                meta=meta,
                direction=direction,
            )
            row["projects"] += 1
            row["hours"] += ph
            row["payUsd"] += ph * pay_rate
            row["hoursSl"] += ph
            row["payUsdSl"] += ph * pay_rate
            allocated = round(allocated + ph, 1)
    # Playtika MGX — own CLIENT IN; crew pay uses the same MGX rates as SuperPlay MGX.
    pt_tasks = client_io.tasks_for(db, client_io.PLAYTIKA, month)
    pt_rate = client_io.rate_of(client_io.PLAYTIKA, direction_io.MGX)
    pt_hours = 0.0
    pt_bill = 0.0
    pt_crew_pay = 0.0
    pt_buckets: dict[str, dict] = {}
    for t in pt_tasks:
        h = hours_of(t, shift_hours)
        line = client_io.line_of(t) or client_io.playtika_line(t.get("line") or "SGH") or "SGH"
        pt_hours += h
        pt_bill += h * pt_rate
        if line not in pt_buckets:
            pt_buckets[line] = {
                "clientId": client_io.PLAYTIKA,
                "direction": direction_io.MGX,
                "label": f"MGX {line}",
                "line": line,
                "projects": 0,
                "shifts": 0.0,
                "hours": 0.0,
                "bill": 0.0,
                "rate": pt_rate,
            }
        bucket = pt_buckets[line]
        bucket["projects"] += 1
        bucket["hours"] += h
        bucket["bill"] += h * pt_rate
        mgr_hours[client_io.PLAYTIKA] += h
        mgr_projects[client_io.PLAYTIKA] += 1
        for pid, row in list(pay.items()):
            if row.get("role") == "manager":
                continue
            ph = excel_io.hours_for_person(t, pid, shift_hours)
            if ph <= 0:
                continue
            pay_rate = person_rate(
                next((p for p in db.get("people") or [] if p.get("id") == pid), None),
                meta=meta,
                direction=direction_io.MGX,
            )
            usd = ph * pay_rate
            row["projects"] += 1
            row["hours"] += ph
            row["payUsd"] += usd
            row["hoursPt"] += ph
            row["payUsdPt"] += usd
            pt_crew_pay += usd
    people_by_id = {p["id"]: p for p in db.get("people") or []}
    pt_mgr_pay = 0.0
    for row in pay.values():
        if row.get("role") != "manager":
            continue
        person = people_by_id.get(row["id"])
        mgx_h = round(mgr_hours[direction_io.MGX], 1)
        play_h = round(mgr_hours[direction_io.PLAYABLES], 1)
        sl_h = round(mgr_hours[client_io.SLOTOMANIA], 1)
        pt_h = round(mgr_hours[client_io.PLAYTIKA], 1)
        row["hoursMgx"] = mgx_h
        row["hoursPlay"] = play_h
        row["hoursSl"] = sl_h
        row["hoursPt"] = pt_h
        row["hours"] = round(mgx_h + play_h + sl_h + pt_h, 1)
        row["projects"] = (
            mgr_projects[direction_io.MGX]
            + mgr_projects[direction_io.PLAYABLES]
            + mgr_projects[client_io.SLOTOMANIA]
            + mgr_projects[client_io.PLAYTIKA]
        )
        mgr_rate = person_rate(person, meta=meta, direction="mgx")
        pay_mgx = mgx_h * mgr_rate
        pay_play = play_h * person_rate(person, meta=meta, direction="playables")
        pay_sl = sl_h * person_rate(person, meta=meta, direction="playables")
        pay_pt = pt_h * mgr_rate
        row["payUsdMgx"] = pay_mgx
        row["payUsdPlay"] = pay_play
        row["payUsdSl"] = pay_sl
        row["payUsdPt"] = pay_pt
        row["payUsd"] = pay_mgx + pay_play + pay_sl + pay_pt
        row["allHours"] = True
        row["rate"] = mgr_rate
        pt_mgr_pay += pay_pt
    payroll = sorted(pay.values(), key=lambda r: (r.get("payOrder") or 99, r["name"]))
    for row in payroll:
        if not row.get("allHours"):
            row["rate"] = row.get("ratePlay") if row.get("hoursPlay") and not row.get("hoursMgx") and not row.get("hoursPt") else row.get("rateMgx") or row.get("rate")
        row["payUsdMgx"] = round(row.get("payUsdMgx") or 0, 2)
        row["payUsdPlay"] = round(row.get("payUsdPlay") or 0, 2)
        row["payUsdSl"] = round(row.get("payUsdSl") or 0, 2)
        row["payUsdPt"] = round(row.get("payUsdPt") or 0, 2)
        row["payUah"] = round(row["payUsd"] * fx, 2)
        row["payUsd"] = round(row["payUsd"], 2)
        row["hours"] = round(row["hours"], 1)
        row["hoursMgx"] = round(row.get("hoursMgx") or 0, 1)
        row["hoursPlay"] = round(row.get("hoursPlay") or 0, 1)
        row["hoursSl"] = round(row.get("hoursSl") or 0, 1)
        row["hoursPt"] = round(row.get("hoursPt") or 0, 1)
        row["shifts"] = round(row["shifts"], 2)
    for key in ((direction_io.MGX, "DX"), (direction_io.MGX, "DD"), (direction_io.MGX, "DS"),
                (direction_io.PLAYABLES, "DX"), (direction_io.PLAYABLES, "DD"), (direction_io.PLAYABLES, "DS"),
                (direction_io.PLAYABLES, "DM")):
        row = buckets[key]
        row["hours"] = round(row["hours"], 1)
        row["shifts"] = round(row["shifts"], 2)
        row["bill"] = round(row["bill"], 2)
        keep = row["projects"] or (key[0] == direction_io.MGX and key[1] != "DS")
        if keep:
            by_line.append(row)
    sl_hours = round(sl_hours, 1)
    sl_bill = round(sl_bill, 2)
    sl_quote_h = round(sl_quote_h, 1)
    sl_quote_bill = round(sl_quote_bill, 2)
    sl_row = {
        "clientId": client_io.SLOTOMANIA,
        "direction": direction_io.PLAYABLES,
        "label": "Playable SL",
        "line": "SL",
        "projects": len(sl_tasks),
        "shifts": 0.0,
        "hours": sl_hours,
        "bill": sl_bill,
        "quotedHours": sl_quote_h,
        "quotedBill": sl_quote_bill,
        "rate": sl_rate,
    }
    pt_hours = round(pt_hours, 1)
    pt_bill = round(pt_bill, 2)
    pt_lines = []
    for line, row in sorted(pt_buckets.items(), key=lambda item: item[0]):
        row["hours"] = round(row["hours"], 1)
        row["bill"] = round(row["bill"], 2)
        if row["projects"]:
            pt_lines.append(row)
    sp_hours = round(sum(r["hours"] for r in by_line), 1)
    sp_shifts = round(sum(r["shifts"] for r in by_line), 2)
    sp_in = round(sum(r["bill"] for r in by_line), 2)
    hours = round(sp_hours + sl_hours + pt_hours, 1)
    shifts = sp_shifts
    client_in = round(sp_in + sl_bill + pt_bill, 2)
    after_tax = round(client_in - client_in * tax, 2)
    empl = round(sum(r["payUsd"] for r in payroll), 2)
    studio = round(after_tax - empl, 2)
    pt_empl = round(sum(r.get("payUsdPt") or 0 for r in payroll), 2)
    # hoursMgx / payUsdMgx are SuperPlay-only; Playtika sits on hoursPt / payUsdPt.
    sp_empl = round(sum((r.get("payUsdMgx") or 0) + (r.get("payUsdPlay") or 0) for r in payroll), 2)
    sl_empl = round(sum(r.get("payUsdSl") or 0 for r in payroll), 2)
    sl_pay = slotomania_playables(db, month, meta=meta, nbu=nbu)
    sp_fixed = superplay_playable_fixed(db, month, meta=meta, nbu=nbu)
    mgx_only_in = round(sum(r["bill"] for r in by_line if r["direction"] == direction_io.MGX), 2)
    mgx_only_hours = round(sum(r["hours"] for r in by_line if r["direction"] == direction_io.MGX), 1)
    mgx_only_projects = sum(r["projects"] for r in by_line if r["direction"] == direction_io.MGX)
    mgx_only_shifts = round(sum(r["shifts"] for r in by_line if r["direction"] == direction_io.MGX), 2)
    mgx_empl = round(sum(r.get("payUsdMgx") or 0 for r in payroll), 2)
    hourly_play = sp_fixed.get("hourlyPlay") or {}
    hourly_play_in = round(float(hourly_play.get("clientIn") or 0), 2)
    hourly_play_empl = round(float(hourly_play.get("empl") or 0), 2)
    hourly_play_hours = round(float(hourly_play.get("hours") or 0), 1)
    hourly_play_projects = int(hourly_play.get("projects") or 0)
    # Fixed books = MGX hourly + DM fixed packs + DS/DD/DX (and other) hourly Playables.
    sp_fixed_client_in = round(mgx_only_in + float(sp_fixed.get("clientIn") or 0) + hourly_play_in, 2)
    sp_fixed_empl = round(mgx_empl + float(sp_fixed.get("empl") or 0) + hourly_play_empl, 2)
    sp_fixed_after = round(sp_fixed_client_in - sp_fixed_client_in * tax, 2)
    sp_fixed_studio = round(sp_fixed_after - sp_fixed_empl, 2)
    sp_fixed_hours = round(
        mgx_only_hours
        + hourly_play_hours
        + sum(float(p.get("hours") or 0) for p in sp_fixed.get("packs") or []),
        1,
    )
    sp_fixed_projects = mgx_only_projects + hourly_play_projects + int(sp_fixed.get("packCount") or 0)
    sp_after = round(sp_in - sp_in * tax, 2)
    sl_after = round(sl_bill - sl_bill * tax, 2)
    pt_after = round(pt_bill - pt_bill * tax, 2)
    sp_studio = round(sp_after - sp_empl, 2)
    sl_studio = round(sl_after - sl_empl, 2)
    pt_studio = round(pt_after - pt_empl, 2)
    mgx_in = round(sum(r["bill"] for r in by_line if r["direction"] == direction_io.MGX) + pt_bill, 2)
    play_in = round(sum(r["bill"] for r in by_line if r["direction"] == direction_io.PLAYABLES) + sl_bill, 2)
    by_client = [
        {
            "id": client_io.SUPERPLAY,
            "label": client_io.label(client_io.SUPERPLAY),
            "money": client_io.money_of(client_io.SUPERPLAY),
            "byLine": by_line,
            "hours": sp_hours,
            "shifts": sp_shifts,
            "clientIn": sp_in,
            "afterTax": sp_after,
            "empl": sp_empl,
            "studio": sp_studio,
            "projects": len(tasks),
        },
        {
            "id": client_io.PLAYTIKA,
            "label": client_io.label(client_io.PLAYTIKA),
            "money": client_io.money_of(client_io.PLAYTIKA),
            "byLine": pt_lines,
            "hours": pt_hours,
            "shifts": 0.0,
            "clientIn": pt_bill,
            "afterTax": pt_after,
            "empl": pt_empl,
            "studio": pt_studio,
            "projects": len(pt_tasks),
        },
        {
            "id": client_io.SLOTOMANIA,
            "label": client_io.label(client_io.SLOTOMANIA),
            "money": client_io.money_of(client_io.SLOTOMANIA),
            "byLine": [sl_row] if sl_tasks else [],
            "hours": sl_hours,
            "shifts": 0.0,
            "clientIn": sl_bill,
            "afterTax": sl_after,
            "empl": sl_empl,
            "studio": sl_studio,
            "quotedHours": sl_quote_h,
            "quotedIn": sl_quote_bill,
            "projects": len(sl_tasks),
        },
    ]
    return {
        "month": month,
        "hoursSource": hours_source,
        # Desk summary fields for the SuperPlay client (not a global Client default).
        "clientRate": direction_io.client_rate(direction_io.MGX, meta),
        "playableClientRate": direction_io.client_rate(direction_io.PLAYABLES, meta),
        "taxPct": tax,
        "nbu": nbu,
        "hours": hours,
        "shifts": shifts,
        "projects": len(tasks) + len(sl_tasks) + len(pt_tasks),
        "byLine": by_line,
        "byClient": by_client,
        "byDirection": [
            {"direction": direction_io.MGX, "label": "MGX", "hours": round(sum(r["hours"] for r in by_line if r["direction"] == direction_io.MGX), 1), "bill": mgx_in},
            {"direction": direction_io.PLAYABLES, "label": "Playable", "hours": round(sum(r["hours"] for r in by_line if r["direction"] == direction_io.PLAYABLES) + sl_hours, 1), "bill": play_in},
        ],
        "payroll": payroll,
        "unassigned": {
            "projects": unassigned["projects"],
            "shifts": round(unassigned["shifts"], 2),
            "hours": round(unassigned["hours"], 1),
        },
        "clientIn": client_in,
        "afterTax": after_tax,
        "empl": empl,
        "studio": studio,
        "clientInUah": round(client_in * fx, 2),
        "afterTaxUah": round(after_tax * fx, 2),
        "emplUah": round(empl * fx, 2),
        "studioUah": round(studio * fx, 2),
        "slPlayables": sl_pay.get("playables") or [],
        "slPay": {key: val for key, val in sl_pay.items() if key != "playables"},
        "employeePaid": {
            client_io.SUPERPLAY: employee_paid_map(db, client_io.SUPERPLAY, month),
            client_io.PLAYTIKA: employee_paid_map(db, client_io.PLAYTIKA, month),
            client_io.SLOTOMANIA: employee_paid_map(db, client_io.SLOTOMANIA, month),
        },
        "spPlayableFixed": {
            **sp_fixed,
            "mgx": {
                "hours": mgx_only_hours,
                "shifts": mgx_only_shifts,
                "projects": mgx_only_projects,
                "clientIn": mgx_only_in,
                "empl": mgx_empl,
            },
            "books": {
                "clientIn": sp_fixed_client_in,
                "afterTax": sp_fixed_after,
                "empl": sp_fixed_empl,
                "studio": sp_fixed_studio,
                "hours": sp_fixed_hours,
                "projects": sp_fixed_projects,
                "clientInUah": round(sp_fixed_client_in * fx, 2),
                "afterTaxUah": round(sp_fixed_after * fx, 2),
                "emplUah": round(sp_fixed_empl * fx, 2),
                "studioUah": round(sp_fixed_studio * fx, 2),
            },
        },
    }


INVOICE_NAME = re.compile(
    r"^(invoice[A-Z]{2}_\d{4}\.\d{2}\.\d{2}|invoice_Playable_[A-Z]{2}_\d{4}\.\d{2}\.\d{2})\.(docx|pdf)$"
)


def now_kyiv() -> datetime:
    try:
        from zoneinfo import ZoneInfo

        return datetime.now(ZoneInfo("Europe/Kyiv"))
    except Exception:
        return datetime.now(timezone(timedelta(hours=3)))


def month_folder_name(ym: str) -> str:
    y, m = [int(x) for x in ym.split("-")]
    return f"{m:02d}_{datetime(y, m, 1).strftime('%B')}"


def invoice_filename(line: str, when: datetime | None = None, ext: str = "docx", direction: str = "mgx") -> str:
    when = when or now_kyiv()
    line = (line or "DD").upper()
    if direction_io.norm_dir(direction) == direction_io.PLAYABLES:
        return f"invoice_Playable_{line}_{when.strftime('%Y.%m.%d')}.{ext}"
    return f"invoice{line}_{when.strftime('%Y.%m.%d')}.{ext}"


def _plain_wt(xml: str) -> str:
    return "".join(m.group(2) for m in W_T.finditer(xml))


def _rewrite_unit_price(xml: str, rate: float) -> str:
    """Replace the unit price across split Word runs (35 | USD | per hour)."""
    if abs(float(rate) - round(float(rate))) < 0.005:
        num = str(int(round(float(rate))))
    else:
        num = f"{float(rate):g}"
    runs = list(W_T.finditer(xml))
    if not runs:
        return xml
    parts = [r.group(2) for r in runs]
    joined = "".join(parts)
    m = re.search(r"(\d+(?:[.,]\d+)?)(\s*USD\s+per\s+hour)", joined, re.I)
    if not m:
        return xml
    start, end = m.start(1), m.end(1)
    new_parts = list(parts)
    placed = False
    pos = 0
    for i, part in enumerate(parts):
        a, b = pos, pos + len(part)
        pos = b
        if b <= start or a >= end:
            continue
        local_s = max(0, start - a)
        local_e = min(len(part), end - a)
        if not placed:
            new_parts[i] = part[:local_s] + num + part[local_e:]
            placed = True
        else:
            new_parts[i] = part[:local_s] + part[local_e:]
    chunks: list[str] = []
    last = 0
    for i, r in enumerate(runs):
        chunks.append(xml[last : r.start()])
        chunks.append(r.group(1) + new_parts[i] + r.group(3))
        last = r.end()
    chunks.append(xml[last:])
    return "".join(chunks)


def _replace_in_xml(xml: str, old: str, new: str) -> str:
    if not old or old == new:
        return xml
    if old in xml:
        return xml.replace(old, new)

    def para(match: re.Match) -> str:
        block = match.group(0)
        runs = list(W_T.finditer(block))
        joined = "".join(r.group(2) for r in runs)
        if old not in joined:
            return block
        joined = joined.replace(old, new)
        seen = 0

        def put(tm: re.Match) -> str:
            nonlocal seen
            seen += 1
            if seen == 1:
                return tm.group(1) + joined + tm.group(3)
            return tm.group(1) + tm.group(3)

        return W_T.sub(put, block)

    return W_P.sub(para, xml)


def _detect_tokens(xml: str) -> dict:
    plain = _plain_wt(xml)
    tok: dict = {}
    m = re.search(r"Invoice\s*/\s*№\s*([A-Z]{2}\s+\d{2}/\d{2})", plain)
    if m:
        tok["number"] = m.group(1)
    m = re.search(r"Date and Place:\s*(\d{2}\.\d{2}\.\d{4})", plain)
    if m:
        tok["date"] = m.group(1)
    m = re.search(r"not later than\s*(\d{2}\.\d{2}\.\d{4})", plain)
    if m:
        tok["pay_by"] = m.group(1)
    m = re.search(r"(\d+[.,]\d+)\s*h", plain)
    if m:
        tok["hours"] = m.group(0)
    m = re.search(
        r"goods/services\s*:?\s*(\d+(?:[.,]\d+)?)\s*USD",
        plain,
        re.I,
    )
    if m:
        tok["amount"] = f"{m.group(1)} USD"
    else:
        totals = [
            a
            for a in re.findall(r"(\d+(?:[.,]\d+)?)\s*USD", plain)
            if a not in {"35", "40"} and "per hour" not in a
        ]
        if totals:
            tok["amount"] = f"{totals[-1]} USD"
    m = re.search(r"\d+(?:[.,]\d+)?\s*USD per hour", plain, re.I)
    if m:
        tok["unit"] = m.group(0)
    m = re.search(r"Total to pay/\s*(.+?United States dollars \d{2} cents)", plain)
    if m:
        tok["words"] = m.group(1).strip()
    m = re.search(r"Marketing video and design for ([A-Z]{2})", plain)
    if m:
        tok["line"] = m.group(1)
    return tok


def format_hours(hours: float, sample: str = "") -> str:
    sep = "," if "," in (sample or "0,0") else "."
    return f"{hours:.1f}".replace(".", sep) + " h"


def format_amount(amount: float) -> str:
    if abs(amount - round(amount)) < 0.005:
        return f"{int(round(amount))} USD"
    return f"{round(amount, 2):.2f} USD"


def format_unit_price(rate: float, sample: str = "35 USD per hour") -> str:
    sample = sample or "35 USD per hour"
    if abs(float(rate) - round(float(rate))) < 0.005:
        text = str(int(round(float(rate))))
    else:
        sep = "," if "," in sample else "."
        text = f"{float(rate):.2f}".rstrip("0").rstrip(".").replace(".", sep)
    return re.sub(r"\d+(?:[.,]\d+)?", text, sample, count=1)


def template_path(line: str) -> Path:
    line = (line or "DD").upper()
    key = "DD" if line == "DS" else line
    bundled = TEMPLATE_DIR / f"invoice{key}.docx"
    if bundled.exists():
        return bundled
    other = TEMPLATE_DIR / "invoiceDD.docx"
    if other.exists():
        return other
    raise FileNotFoundError(
        f"Superplay invoice template missing for {key}. Put invoice{key}.docx in {TEMPLATE_DIR}"
    )


def clone_invoice(
    line: str,
    hours: float,
    amount: float,
    when: datetime | None = None,
    direction: str = "mgx",
    rate: float | None = None,
) -> bytes:
    line = (line or "DD").upper()
    direction = direction_io.norm_dir(direction)
    when = when or now_kyiv()
    if rate is None:
        rate = direction_io.client_rate(direction)
    src = template_path(line).read_bytes()
    zin = zipfile.ZipFile(BytesIO(src))
    xmls = {}
    for name in zin.namelist():
        if name.startswith("word/") and name.endswith(".xml"):
            xmls[name] = zin.read(name).decode("utf-8")
    body = xmls.get("word/document.xml", "")
    tok = _detect_tokens(body)
    amt_s = format_amount(amount)
    hours_s = format_hours(hours, tok.get("hours") or "")
    words = usd_in_words(amount)
    replacements = [
        (tok.get("words") or "", words),
        (tok.get("hours") or "", hours_s),
        (tok.get("amount") or "", amt_s),
        (tok.get("number") or "", f"{line} {when.strftime('%d/%m')}"),
        (tok.get("date") or "", when.strftime("%d.%m.%Y")),
        (tok.get("pay_by") or "", (when + timedelta(days=21)).strftime("%d.%m.%Y")),
        (
            f"Marketing video and design for {tok.get('line') or line}",
            (
                f"Playable ads for {line}"
                if direction == direction_io.PLAYABLES
                else f"Marketing video and design for {line}"
            ),
        ),
        (tok.get("unit") or "", format_unit_price(float(rate), tok.get("unit") or "35 USD per hour")),
    ]
    replacements.sort(key=lambda p: len(p[0]), reverse=True)
    for name, xml in list(xmls.items()):
        for old, new in replacements:
            xml = _replace_in_xml(xml, old, new)
        xml = _rewrite_unit_price(xml, float(rate))
        xmls[name] = xml
    out = BytesIO()
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as zout:
        for item in zin.infolist():
            data = xmls[item.filename].encode("utf-8") if item.filename in xmls else zin.read(item.filename)
            zout.writestr(item, data)
    return out.getvalue()


def build_invoice(
    line: str,
    hours: float,
    amount: float,
    when: datetime | None = None,
    direction: str = "mgx",
    rate: float | None = None,
) -> bytes:
    return clone_invoice(line, hours, amount, when, direction=direction, rate=rate)


def invoice_destinations(ym: str, direction: str = "mgx") -> list[Path]:
    folder = "Playable" if direction_io.norm_dir(direction) == direction_io.PLAYABLES else "MGX"
    return [INVOICES_DIR / folder / month_folder_name(ym)]


def primary_invoice_dir(ym: str, direction: str = "mgx") -> Path:
    dests = invoice_destinations(ym, direction)
    for path in dests:
        if path.exists():
            return path
    return dests[-1]


def _which(path: str) -> str | None:
    p = Path(path)
    if p.exists():
        return str(p)
    found = shutil.which(path)
    return found


_PDF_ENGINE: dict | None = None


def pdf_engine() -> dict:
    global _PDF_ENGINE
    if _PDF_ENGINE is None:
        word = sys.platform == "darwin" and Path("/Applications/Microsoft Word.app").exists()
        soffice = ""
        for binary in SOFFICE_BINS:
            found = _which(binary)
            if found:
                soffice = found
                break
        _PDF_ENGINE = {"ready": bool(word or soffice), "word": bool(word), "soffice": soffice}
    return dict(_PDF_ENGINE)


def _word_mac_pdf(src: Path, dest: Path) -> bytes:
    if sys.platform != "darwin":
        return b""
    word = Path("/Applications/Microsoft Word.app")
    if not word.exists():
        return b""
    script = (
        f'set inFile to POSIX file "{src}"\n'
        f'set outFile to POSIX file "{dest}"\n'
        "tell application \"Microsoft Word\"\n"
        "  open inFile\n"
        "  save as active document file name outFile file format format PDF\n"
        "  close active document saving no\n"
        "end tell\n"
    )
    try:
        subprocess.run(["osascript", "-e", script], check=True, timeout=60, capture_output=True)
    except (subprocess.CalledProcessError, subprocess.TimeoutExpired, OSError):
        return b""
    if dest.exists() and dest.stat().st_size > 200:
        return dest.read_bytes()
    return b""


def _soffice_pdf(src: Path, dest: Path, tmp_p: Path) -> bytes:
    for binary in SOFFICE_BINS:
        exe = _which(binary)
        if not exe:
            continue
        profile = tmp_p / "lo-profile"
        profile.mkdir(exist_ok=True)
        try:
            subprocess.run(
                [
                    exe,
                    "--headless",
                    "--norestore",
                    "--nolockcheck",
                    f"-env:UserInstallation={profile.as_uri()}",
                    "--convert-to",
                    "pdf:writer_pdf_Export",
                    "--outdir",
                    str(tmp_p),
                    str(src),
                ],
                check=True,
                timeout=90,
                capture_output=True,
            )
        except (subprocess.CalledProcessError, subprocess.TimeoutExpired, OSError):
            continue
        produced = tmp_p / (src.stem + ".pdf")
        if produced.exists() and produced.stat().st_size > 200:
            data = produced.read_bytes()
            dest.write_bytes(data)
            return data
    return b""


def docx_to_pdf(docx_bytes: bytes, pdf_path: Path) -> bytes:
    """Export the cloned Word form. Never rebuild as HTML — that changes the table."""
    pdf_path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        tmp_p = Path(tmp)
        src = tmp_p / "invoice.docx"
        src.write_bytes(docx_bytes)
        word_pdf = tmp_p / "invoice-word.pdf"
        data = _word_mac_pdf(src, word_pdf)
        if data:
            pdf_path.write_bytes(data)
            return data
        data = _soffice_pdf(src, pdf_path, tmp_p)
        if data:
            return data
    raise FileNotFoundError(
        "PDF needs LibreOffice on the studio server: sudo apt-get install -y libreoffice-writer-nogui"
    )


def issue_invoice(
    line: str,
    hours: float,
    amount: float,
    month: str,
    when: datetime | None = None,
    direction: str = "mgx",
    rate: float | None = None,
) -> dict:
    line = (line or "DD").upper()
    direction = direction_io.norm_dir(direction)
    when = when or now_kyiv()
    if rate is None:
        rate = direction_io.client_rate(direction)
    docx_bytes = clone_invoice(line, hours, amount, when, direction=direction, rate=rate)
    docx_name = invoice_filename(line, when, "docx", direction)
    pdf_name = invoice_filename(line, when, "pdf", direction)
    dests = invoice_destinations(month, direction)
    written: list[Path] = []
    pdf_bytes = b""
    pdf_error = ""
    for dest in dests:
        dest.mkdir(parents=True, exist_ok=True)
        docx_path = dest / docx_name
        docx_path.write_bytes(docx_bytes)
        written.append(docx_path)
        pdf_path = dest / pdf_name
        if not pdf_bytes and not pdf_error:
            try:
                pdf_bytes = docx_to_pdf(docx_bytes, pdf_path)
            except FileNotFoundError as e:
                pdf_error = str(e)
        elif pdf_bytes:
            pdf_path.write_bytes(pdf_bytes)
        if pdf_path.exists() and pdf_path.stat().st_size > 200:
            written.append(pdf_path)
    primary = dests[0] if dests[0].exists() else dests[-1]
    files = [
        {
            "name": docx_name,
            "url": f"/api/finance/invoice/file?month={month}&name={docx_name}",
            "kind": "docx",
        }
    ]
    if pdf_bytes:
        files.append(
            {
                "name": pdf_name,
                "url": f"/api/finance/invoice/file?month={month}&name={pdf_name}",
                "kind": "pdf",
            }
        )
    urls = {
        "docx": f"/api/finance/invoice/file?month={month}&name={docx_name}",
    }
    if pdf_bytes:
        urls["pdf"] = f"/api/finance/invoice/file?month={month}&name={pdf_name}"
    return {
        "ok": True,
        "folder": month_folder_name(month),
        "folderPath": str(primary),
        "docxName": docx_name,
        "pdfName": pdf_name if pdf_bytes else "",
        "pdfError": pdf_error,
        "files": files,
        "paths": [str(p) for p in written],
        "written": [str(p) for p in written],
        "urls": urls,
        "hours": hours,
        "amount": round(float(amount), 2),
        "date": when.strftime("%d.%m.%Y"),
        "pdfReady": bool(pdf_bytes),
        "direction": direction,
        "line": line,
    }


def list_invoices(month: str) -> dict:
    folder = month_folder_name(month)
    dest = primary_invoice_dir(month)
    play = primary_invoice_dir(month, direction_io.PLAYABLES)
    files = []
    for folder_path in (dest, play):
        if not folder_path.exists():
            continue
        for path in sorted(folder_path.iterdir()):
            if path.is_file() and INVOICE_NAME.match(path.name):
                files.append(
                    {
                        "name": path.name,
                        "url": f"/api/finance/invoice/file?month={month}&name={path.name}",
                        "size": path.stat().st_size,
                    }
                )
    return {
        "folder": folder,
        "folderPath": str(dest),
        "playableFolderPath": str(play),
        "exists": dest.exists() or play.exists(),
        "files": files,
    }


def resolve_invoice_file(month: str, name: str) -> Path:
    name = Path(name).name
    if not INVOICE_NAME.match(name):
        raise ValueError("bad invoice file name")
    for dest in invoice_destinations(month) + invoice_destinations(month, direction_io.PLAYABLES):
        cand = dest / name
        if cand.is_file():
            return cand
    raise FileNotFoundError(name)


HEADER_FILL = PatternFill("solid", fgColor="D8D8D8")
THIN = Border(
    left=Side(style="hair", color="B4B4B4"),
    right=Side(style="hair", color="B4B4B4"),
    top=Side(style="hair", color="B4B4B4"),
    bottom=Side(style="hair", color="B4B4B4"),
)
CALIBRI = Font(name="Calibri", size=11)
CALIBRI_BOLD = Font(name="Calibri", size=11, bold=True)
CENTER = Alignment(horizontal="center", vertical="center")
LINE_FILL = {
    "DX": PatternFill("solid", fgColor="9DC3E6"),
    "DD": PatternFill("solid", fgColor="BFBFBF"),
    "DS": PatternFill("solid", fgColor="C6B19B"),
    "SL": PatternFill("solid", fgColor="B4A7D6"),
    "DM": PatternFill("solid", fgColor="E8B4D4"),
}
_SEAT_HEAD = ("EMPL", "LP ", "TL ", "MD ", "ARTD", "DEV ")


def _relabel_calculator_seats(wb, crew: list[dict], skip_title: str, board: str) -> None:
    labels = excel_io.seat_labels_for(crew, board=board)
    empl_start = 6
    for ws in wb.worksheets:
        if str(ws.title).strip().lower() in {"employeers", "invoices"}:
            continue
        for r in range(1, min((ws.max_row or 1), 80) + 1):
            a = str(ws.cell(r, 1).value or "").strip().upper()
            head = str(ws.cell(r, empl_start).value or "").strip().upper()
            if a not in {"DX", "DD", "DS", "DM"}:
                continue
            if not head.startswith(_SEAT_HEAD):
                continue
            for i, label in enumerate(labels):
                cur = str(ws.cell(r, empl_start + i).value or "").strip().upper()
                if cur.startswith(("TOTAL", "CLIENT", "STUDIO")):
                    break
                cell = ws.cell(r, empl_start + i, label)
                cell.fill = HEADER_FILL
                cell.font = CALIBRI_BOLD
                cell.alignment = CENTER
                cell.border = THIN
        excel_io.rewrite_empl_tokens_on_sheet(ws, labels)


def sheet_name_for(ym: str) -> str:
    y, m = [int(x) for x in ym.split("-")]
    return f"{datetime(y, m, 1).strftime('%B')} {str(y)[2:]}"


def _style_row(ws, row: int, cols: int) -> None:
    for c in range(1, cols + 1):
        cell = ws.cell(row, c)
        cell.font = CALIBRI
        cell.border = THIN
        cell.alignment = CENTER if c != 2 else Alignment(vertical="center")


def playable_calc_crew(db: dict) -> list[dict]:
    """LP, then Playables AD / DEV / MOTION."""
    people = db.get("people") or []
    mgr = [p for p in people if p.get("role") == "manager"]
    crew = [
        p
        for p in people
        if p.get("role") in {"art_director", "programmer", "designer"}
        and direction_io.person_on(p, direction_io.PLAYABLES)
    ]
    return _by_pay_order(mgr) + _by_pay_order(crew)


def write_playable_month(db: dict, ym: str, nbu_rate: float | None = None, path: Path | None = None) -> Path | None:
    """Write this month into SUPERPLAY_Playable_Calculator.xlsx. Other months stay."""
    path = Path(path or PLAY_CALC_PATH)
    live = path.resolve() == PLAY_CALC_PATH.resolve()
    if not path.exists() and live:
        try:
            import drive_sync

            drive_sync.download_playable_calculator()
        except Exception as e:
            print(f"[finance] playable calculator download: {e}", flush=True)
    if not path.exists():
        if live:
            print("[finance] playable calculator missing, skip write", flush=True)
            return None
        wb = Workbook()
        try:
            return _write_playable_month_body(db, ym, path, wb, nbu_rate)
        finally:
            try:
                wb.close()
            except Exception:
                pass
    wb = load_workbook(path)
    try:
        return _write_playable_month_body(db, ym, path, wb, nbu_rate)
    finally:
        try:
            wb.close()
        except Exception:
            pass


def _write_playable_month_body(db, ym, path, wb, nbu_rate) -> Path:
    meta = db.get("meta") or {}
    client_rate = float(meta.get("playableClientRateUsd") or PLAYABLE_CLIENT_RATE)
    tax = float(meta.get("taxPct") if meta.get("taxPct") is not None else TAX_PCT)
    fx = float(nbu_rate or (meta.get("nbuRate") or FALLBACK_NBU))
    crew = playable_calc_crew(db)
    tasks = [
        t
        for t in db.get("tasks") or []
        if (t.get("month") or ym) == ym
        and direction_io.is_playables(t)
        and client_io.is_superplay(t)
    ]
    by_line = {k: [] for k in direction_io.PLAYABLE_LINES}
    for t in tasks:
        line = client_io.line_of(t)
        if line not in by_line:
            by_line[line] = []
        by_line[line].append(t)
    for key in by_line:
        by_line[key].sort(key=lambda t: str(t.get("name") or ""))
    active_lines = [k for k in by_line if by_line[k] or k in {"DX", "DD"}]

    name = sheet_name_for(ym)
    if name in wb.sheetnames:
        del wb[name]
    ws = wb.create_sheet(name, 0)
    leftover = [n for n in wb.sheetnames if n not in {name, "Employeers"} and str(n).strip().lower() in {"sheet", "sheet1"}]
    for n in leftover:
        del wb[n]
    n_empl = max(len(crew), 1)
    empl_start = 6
    total_empl_col = empl_start + n_empl
    client_col = total_empl_col + 1
    y, m = [int(x) for x in ym.split("-")]
    ws.cell(2, 2, datetime(y, m, 1).strftime("%Y %B").upper())
    ws.cell(2, 2).font = CALIBRI_BOLD
    for i, person in enumerate(crew):
        cell = ws.cell(2, empl_start + i, person.get("name") or excel_io.role_seat_label(person, {}))
        cell.font = CALIBRI_BOLD
        cell.alignment = CENTER
    play_seats = excel_io.seat_labels_for(crew, board="playables")

    def write_header(row: int, line: str) -> None:
        labels = [line, "Playable", "SHIFTS", "HOURS", "D.LINE"]
        labels += play_seats
        labels += ["Total EMPL", "CLIENT IN"]
        for c, label in enumerate(labels, 1):
            cell = ws.cell(row, c, label)
            cell.fill = HEADER_FILL
            cell.font = CALIBRI_BOLD
            cell.border = THIN
            cell.alignment = CENTER
        ws.cell(row, 1).fill = LINE_FILL.get(line, HEADER_FILL)

    def write_task(row: int, task: dict) -> None:
        # HOURS / CLIENT IN = billed (crew + studioBuffer) — same as Finance snapshot.
        # LP EMPL stays on crew hours only (producer_hours), not the buffer margin.
        crew_h = playables_io.crew_hours(task)
        billed = hours_of(task)
        ws.cell(row, 2, task.get("name") or "")
        ws.cell(row, 3, None)
        ws.cell(row, 4, billed if billed else None)
        hours_ref = f"D{row}"
        for i, person in enumerate(crew):
            cell = ws.cell(row, empl_start + i)
            rate = person_rate(person, meta=meta, direction=direction_io.PLAYABLES)
            if person.get("role") == "manager":
                on_row = crew_h > 0
                if crew_h > 0:
                    if billed and abs(crew_h - billed) < 0.05:
                        cell.value = f"={hours_ref}*{rate:g}"
                    else:
                        cell.value = f"={crew_h:g}*{rate:g}"
            else:
                share = excel_io.hours_for_person(task, person["id"])
                on_row = share > 0
                if share > 0:
                    if billed and abs(share - billed) < 0.05:
                        cell.value = f"={hours_ref}*{rate:g}"
                    else:
                        cell.value = f"={share:g}*{rate:g}"
            if on_row:
                raw = (person.get("color") or "92D050").replace("#", "")
                cell.fill = PatternFill("solid", fgColor=raw[:6] or "92D050")
        last_empl = get_column_letter(empl_start + n_empl - 1)
        first_empl = get_column_letter(empl_start)
        ws.cell(row, total_empl_col, f"=SUM({first_empl}{row}:{last_empl}{row})")
        ws.cell(row, client_col, f"={hours_ref}*{client_rate:g}")
        _style_row(ws, row, client_col)

    r = 5
    first_data = None
    for line in active_lines:
        write_header(r, line)
        r += 1
        if not by_line[line]:
            r += 1
            continue
        for task in by_line[line]:
            if first_data is None:
                first_data = r
            write_task(r, task)
            r += 1
        r += 1
    if first_data is None:
        first_data = 6
    last_data = max(r - 2, first_data)
    total_row = r
    ws.cell(total_row, 1, "total")
    ws.cell(total_row, 3, f"=SUM(C{first_data}:C{last_data})")
    ws.cell(total_row, 4, f"=SUM(D{first_data}:D{last_data})")
    for i in range(n_empl):
        col = get_column_letter(empl_start + i)
        ws.cell(total_row, empl_start + i, f"=SUM({col}{first_data}:{col}{last_data})")
    first_empl = get_column_letter(empl_start)
    last_empl = get_column_letter(empl_start + n_empl - 1)
    ws.cell(total_row, total_empl_col, f"=SUM({first_empl}{total_row}:{last_empl}{total_row})")
    ws.cell(
        total_row,
        client_col,
        f"=SUM({get_column_letter(client_col)}{first_data}:{get_column_letter(client_col)}{last_data})",
    )
    _style_row(ws, total_row, client_col)
    for c in range(1, client_col + 1):
        ws.cell(total_row, c).fill = HEADER_FILL
        ws.cell(total_row, c).font = CALIBRI_BOLD

    uah_row = total_row + 1
    ws.cell(total_row, client_col + 2, "UAH").font = CALIBRI_BOLD
    ws.cell(total_row, client_col + 3, "USD").font = CALIBRI_BOLD
    for i in range(n_empl + 2):
        src = get_column_letter(empl_start + i)
        ws.cell(uah_row, empl_start + i, f"={src}{total_row}*{fx:g}")

    label_col = client_col + 1
    usd_col = client_col + 3
    uah_col = client_col + 2
    tax_row = uah_row + 1
    tax_col = usd_col + 1
    tax_cell = ws.cell(tax_row, tax_col, tax)
    tax_cell.number_format = "0.00%"
    tax_cell.font = CALIBRI_BOLD
    tax_cell.alignment = CENTER
    ws.cell(uah_row, tax_col, "TAX").font = CALIBRI_BOLD
    tax_ref = f"{get_column_letter(tax_col)}{tax_row}"
    rows = [
        (uah_row, "CLIENT IN", f"={get_column_letter(client_col)}{total_row}"),
        (tax_row, "STUDIO (TAX)", f"={get_column_letter(usd_col)}{uah_row}-{get_column_letter(usd_col)}{uah_row}*{tax_ref}"),
        (uah_row + 2, "EMPL", f"={get_column_letter(total_empl_col)}{total_row}"),
        (uah_row + 3, "STUDIO", f"={get_column_letter(usd_col)}{tax_row}-{get_column_letter(usd_col)}{uah_row + 2}"),
    ]
    for row, label, formula in rows:
        ws.cell(row, label_col, label).font = CALIBRI_BOLD
        ws.cell(row, usd_col, formula)
        ws.cell(row, uah_col, f"={get_column_letter(usd_col)}{row}*{fx:g}")

    ws.column_dimensions["A"].width = 11
    ws.column_dimensions["B"].width = 72
    for col in range(3, tax_col + 1):
        ws.column_dimensions[get_column_letter(col)].width = 14
    _write_employeers_sheet(wb, db)
    _relabel_calculator_seats(wb, crew, name, "playables")
    _atomic_save(wb, path)
    return path


def write_slotomania_month(db: dict, ym: str, nbu_rate: float | None = None, path: Path | None = None) -> Path | None:
    """Write SLOTOMANIA_Calculator.xlsx from the board. Same math as the Drive file Dmytro sent."""
    path = Path(path or SLOTO_CALC_PATH)
    path.parent.mkdir(parents=True, exist_ok=True)
    meta = db.get("meta") or {}
    client_rate = client_io.rate_of(client_io.SLOTOMANIA, direction_io.PLAYABLES)
    tax = float(meta.get("taxPct") if meta.get("taxPct") is not None else TAX_PCT)
    fx = float(nbu_rate or (meta.get("nbuRate") or FALLBACK_NBU))
    crew = playable_calc_crew(db)
    tasks = [
        t
        for t in db.get("tasks") or []
        if (t.get("month") or ym) == ym and client_io.is_slotomania(t)
    ]
    tasks.sort(key=lambda t: str(t.get("name") or ""))
    if path.exists():
        wb = load_workbook(path)
    else:
        wb = Workbook()
    try:
        name = sheet_name_for(ym)
        if name in wb.sheetnames:
            del wb[name]
        leftover = [n for n in wb.sheetnames if str(n).strip().lower() in {"sheet", "sheet1"}]
        for n in leftover:
            del wb[n]
        ws = wb.create_sheet(name, 0)
        n_empl = max(len(crew), 1)
        hours_col = 3
        empl_start = 4
        total_empl_col = empl_start + n_empl
        client_col = total_empl_col + 1
        y, m = [int(x) for x in ym.split("-")]
        ws.cell(2, 2, datetime(y, m, 1).strftime("%Y %B").upper()).font = CALIBRI_BOLD
        roles = {"manager": "Producer", "art_director": "Art.", "programmer": "Dev", "designer": "Anim"}
        for i, person in enumerate(crew):
            ws.cell(2, empl_start + i, roles.get(person.get("role") or "", "")).font = CALIBRI_BOLD
            ws.cell(2, empl_start + i).alignment = CENTER
            cell = ws.cell(3, empl_start + i, person.get("name") or excel_io.role_seat_label(person, {}))
            cell.font = CALIBRI_BOLD
            cell.alignment = CENTER
        labels = ["SL", "PlayableADs", "HOURS"]
        labels += [f"EMPL {i}" for i in range(1, n_empl + 1)]
        labels += ["Total EMPL", "TOTAL"]
        for c, label in enumerate(labels, 1):
            cell = ws.cell(4, c, label)
            cell.fill = HEADER_FILL
            cell.font = CALIBRI_BOLD
            cell.border = THIN
            cell.alignment = CENTER
        ws.cell(4, 1).fill = LINE_FILL["SL"]
        r = 5
        first_data = r
        for task in tasks:
            billed = hours_of(task)
            ws.cell(r, 2, task.get("name") or "")
            ws.cell(r, hours_col, billed if billed else None)
            hours_ref = f"C{r}"
            for i, person in enumerate(crew):
                cell = ws.cell(r, empl_start + i)
                rate = person_rate(person, meta=meta, direction=direction_io.PLAYABLES)
                if person.get("role") == "manager":
                    cell.value = f"={hours_ref}*{rate:g}" if billed else None
                    on_row = billed > 0
                else:
                    share = excel_io.hours_for_person(task, person["id"])
                    on_row = share > 0
                    if share > 0:
                        cell.value = f"={share:g}*{rate:g}"
                if on_row:
                    raw = (person.get("color") or "92D050").replace("#", "")
                    cell.fill = PatternFill("solid", fgColor=raw[:6] or "92D050")
            first_empl = get_column_letter(empl_start)
            last_empl = get_column_letter(empl_start + n_empl - 1)
            ws.cell(r, total_empl_col, f"=SUM({first_empl}{r}:{last_empl}{r})")
            ws.cell(r, client_col, f"={hours_ref}*{client_rate:g}")
            _style_row(ws, r, client_col)
            r += 1
        last_data = max(r - 1, first_data)
        total_row = r if tasks else r
        ws.cell(total_row, 1, "total")
        ws.cell(total_row, hours_col, f"=SUM(C{first_data}:C{last_data})")
        for i in range(n_empl):
            col = get_column_letter(empl_start + i)
            ws.cell(total_row, empl_start + i, f"=SUM({col}{first_data}:{col}{last_data})")
        first_empl = get_column_letter(empl_start)
        last_empl = get_column_letter(empl_start + n_empl - 1)
        ws.cell(total_row, total_empl_col, f"=SUM({first_empl}{total_row}:{last_empl}{total_row})")
        ws.cell(
            total_row,
            client_col,
            f"=SUM({get_column_letter(client_col)}{first_data}:{get_column_letter(client_col)}{last_data})",
        )
        _style_row(ws, total_row, client_col)
        for c in range(1, client_col + 1):
            ws.cell(total_row, c).fill = HEADER_FILL
            ws.cell(total_row, c).font = CALIBRI_BOLD
        uah_row = total_row + 1
        ws.cell(total_row, client_col + 2, "UAH").font = CALIBRI_BOLD
        ws.cell(total_row, client_col + 3, "USD").font = CALIBRI_BOLD
        for i in range(n_empl + 2):
            src = get_column_letter(empl_start + i)
            ws.cell(uah_row, empl_start + i, f"={src}{total_row}*{fx:g}")
        label_col = client_col + 1
        usd_col = client_col + 3
        uah_col = client_col + 2
        tax_row = uah_row + 1
        tax_col = usd_col + 1
        tax_cell = ws.cell(tax_row, tax_col, tax)
        tax_cell.number_format = "0.00%"
        tax_cell.font = CALIBRI_BOLD
        tax_cell.alignment = CENTER
        ws.cell(uah_row, tax_col, "TAX").font = CALIBRI_BOLD
        tax_ref = f"{get_column_letter(tax_col)}{tax_row}"
        rows = [
            (uah_row, "CLIENT IN", f"={get_column_letter(client_col)}{total_row}"),
            (tax_row, "STUDIO (TAX)", f"={get_column_letter(usd_col)}{uah_row}-{get_column_letter(usd_col)}{uah_row}*{tax_ref}"),
            (uah_row + 2, "EMPL", f"={get_column_letter(total_empl_col)}{total_row}"),
            (uah_row + 3, "STUDIO", f"={get_column_letter(usd_col)}{tax_row}-{get_column_letter(usd_col)}{uah_row + 2}"),
        ]
        for row, label, formula in rows:
            ws.cell(row, label_col, label).font = CALIBRI_BOLD
            ws.cell(row, usd_col, formula)
            ws.cell(row, uah_col, f"={get_column_letter(usd_col)}{row}*{fx:g}")
        hours_head = total_row + 6
        ws.cell(hours_head, 1, "SL").fill = LINE_FILL["SL"]
        ws.cell(hours_head, 2, f"{ym[:4]} PROJECT NAME").font = CALIBRI_BOLD
        ws.cell(hours_head, 3, "HOURS").font = CALIBRI_BOLD
        for i, person in enumerate(crew):
            ws.cell(hours_head, 4 + i, person.get("name") or "").font = CALIBRI_BOLD
        ws.cell(hours_head + 1, 1, "SL").fill = LINE_FILL["SL"]
        ws.cell(hours_head + 1, 2, "PlayableADs")
        hr = hours_head + 2
        first_h = hr
        for task in tasks:
            billed = hours_of(task)
            ws.cell(hr, 2, task.get("name") or "")
            ws.cell(hr, 3, billed if billed else None)
            for i, person in enumerate(crew):
                if person.get("role") == "manager":
                    ws.cell(hr, 4 + i, billed if billed else None)
                else:
                    share = excel_io.hours_for_person(task, person["id"])
                    ws.cell(hr, 4 + i, share or None)
            hr += 1
        last_h = max(hr - 1, first_h)
        ws.cell(hr, 1, "total")
        for i in range(n_empl + 1):
            col = get_column_letter(3 + i)
            ws.cell(hr, 3 + i, f"=SUM({col}{first_h}:{col}{last_h})")
        ws.column_dimensions["A"].width = 11
        ws.column_dimensions["B"].width = 72
        for col in range(3, tax_col + 1):
            ws.column_dimensions[get_column_letter(col)].width = 14
        _write_employeers_sheet(wb, db)
        _atomic_save(wb, path)
        return path
    finally:
        try:
            wb.close()
        except Exception:
            pass


def write_month(db: dict, ym: str, nbu_rate: float | None = None, path: Path | None = None) -> Path:
    """Write this month into SUPERPLAY_MGX_Calculator.xlsx. Other months stay."""
    path = Path(path or CALC_PATH)
    if not path.exists():
        raise FileNotFoundError(f"Calculator missing: {path}")
    meta = db.get("meta") or {}
    client_rate = float(meta.get("clientRateUsd") or CLIENT_RATE)
    tax = float(meta.get("taxPct") if meta.get("taxPct") is not None else TAX_PCT)
    fx = float(nbu_rate or (meta.get("nbuRate") or FALLBACK_NBU))
    crew = _by_pay_order(
        [p for p in db.get("people") or [] if p.get("role") == "manager"]
        + [p for p in db.get("people") or [] if p.get("role") in {"teamlead", "designer"}]
    )
    # SuperPlay MGX calculator only — Playtika has its own books / Drive CALC.
    tasks = [
        t
        for t in db.get("tasks") or []
        if (t.get("month") or ym) == ym
        and direction_io.is_mgx(t)
        and client_io.is_superplay(t)
    ]
    by_line = {k: [] for k in ("DX", "DD", "DS")}
    for t in tasks:
        line = t.get("line") if t.get("line") in by_line else "DD"
        by_line[line].append(t)
    for key in by_line:
        by_line[key].sort(key=lambda t: str(t.get("name") or ""))
    active_lines = [k for k in ("DX", "DD", "DS") if by_line[k] or k != "DS"]

    wb = load_workbook(path)
    try:
        return _write_month_body(db, ym, path, wb, client_rate, tax, fx, crew, by_line, active_lines)
    finally:
        try:
            wb.close()
        except Exception:
            pass


def _write_month_body(db, ym, path, wb, client_rate, tax, fx, crew, by_line, active_lines):
    meta = db.get("meta") or {}
    name = sheet_name_for(ym)
    if name in wb.sheetnames:
        del wb[name]
    ws = wb.create_sheet(name, 0)
    n_empl = max(len(crew), 1)
    empl_start = 6
    total_empl_col = empl_start + n_empl
    client_col = total_empl_col + 1
    y, m = [int(x) for x in ym.split("-")]
    ws.cell(2, 2, datetime(y, m, 1).strftime("%Y %B").upper())
    ws.cell(2, 2).font = CALIBRI_BOLD
    for i, person in enumerate(crew):
        cell = ws.cell(2, empl_start + i, person.get("name") or excel_io.role_seat_label(person, {}))
        cell.font = CALIBRI_BOLD
        cell.alignment = CENTER
    mgx_seats = excel_io.seat_labels_for(crew)

    def write_header(row: int, line: str) -> None:
        labels = [line, "MGX", "SHIFTS", "HOURS", "D.LINE"]
        labels += mgx_seats
        labels += ["Total EMPL", "CLIENT IN"]
        for c, label in enumerate(labels, 1):
            cell = ws.cell(row, c, label)
            cell.fill = HEADER_FILL
            cell.font = CALIBRI_BOLD
            cell.border = THIN
            cell.alignment = CENTER
        ws.cell(row, 1).fill = LINE_FILL.get(line, HEADER_FILL)

    def write_task(row: int, task: dict) -> None:
        shifts = task.get("shifts")
        ws.cell(row, 2, task.get("name") or "")
        ws.cell(row, 3, shifts if shifts not in (None, "") else None)
        ws.cell(row, 4, f"=C{row}*9")
        who = task.get("assigneeId") or ""
        help_rows = excel_io.help_entries(task)
        for i, person in enumerate(crew):
            cell = ws.cell(row, empl_start + i)
            rate = person_rate(person, meta=meta)
            share = excel_io.hours_for_person(task, person["id"])
            on_row = person.get("role") == "manager" or share > 0
            if person.get("role") == "manager":
                cell.value = f"=D{row}*{rate:g}"
            elif share > 0:
                cell.value = f"={share:g}*{rate:g}" if help_rows or person["id"] != who else f"=D{row}*{rate:g}"
            if on_row:
                raw = (person.get("color") or "92D050").replace("#", "")
                cell.fill = PatternFill("solid", fgColor=raw[:6] or "92D050")
        last_empl = get_column_letter(empl_start + n_empl - 1)
        first_empl = get_column_letter(empl_start)
        ws.cell(row, total_empl_col, f"=SUM({first_empl}{row}:{last_empl}{row})")
        ws.cell(row, client_col, f"=D{row}*{client_rate:g}")
        _style_row(ws, row, client_col)

    r = 5
    first_data = None
    for line in active_lines:
        write_header(r, line)
        r += 1
        if not by_line[line]:
            r += 1
            continue
        for task in by_line[line]:
            if first_data is None:
                first_data = r
            write_task(r, task)
            r += 1
        r += 1
    if first_data is None:
        first_data = 6
    last_data = max(r - 2, first_data)
    total_row = r
    ws.cell(total_row, 1, "total")
    ws.cell(total_row, 3, f"=SUM(C{first_data}:C{last_data})")
    ws.cell(total_row, 4, f"=SUM(D{first_data}:D{last_data})")
    for i in range(n_empl):
        col = get_column_letter(empl_start + i)
        ws.cell(total_row, empl_start + i, f"=SUM({col}{first_data}:{col}{last_data})")
    first_empl = get_column_letter(empl_start)
    last_empl = get_column_letter(empl_start + n_empl - 1)
    ws.cell(total_row, total_empl_col, f"=SUM({first_empl}{total_row}:{last_empl}{total_row})")
    ws.cell(total_row, client_col, f"=SUM({get_column_letter(client_col)}{first_data}:{get_column_letter(client_col)}{last_data})")
    _style_row(ws, total_row, client_col)
    for c in range(1, client_col + 1):
        ws.cell(total_row, c).fill = HEADER_FILL
        ws.cell(total_row, c).font = CALIBRI_BOLD

    uah_row = total_row + 1
    ws.cell(total_row, client_col + 2, "UAH").font = CALIBRI_BOLD
    ws.cell(total_row, client_col + 3, "USD").font = CALIBRI_BOLD
    for i in range(n_empl + 2):
        src = get_column_letter(empl_start + i)
        ws.cell(uah_row, empl_start + i, f"={src}{total_row}*{fx:g}")

    label_col = client_col + 1
    usd_col = client_col + 3
    uah_col = client_col + 2
    tax_row = uah_row + 1
    tax_col = usd_col + 1
    tax_cell = ws.cell(tax_row, tax_col, tax)
    tax_cell.number_format = "0.00%"
    tax_cell.font = CALIBRI_BOLD
    tax_cell.alignment = CENTER
    ws.cell(uah_row, tax_col, "TAX").font = CALIBRI_BOLD
    tax_ref = f"{get_column_letter(tax_col)}{tax_row}"
    rows = [
        (uah_row, "CLIENT IN", f"={get_column_letter(client_col)}{total_row}"),
        (tax_row, "STUDIO (TAX)", f"={get_column_letter(usd_col)}{uah_row}-{get_column_letter(usd_col)}{uah_row}*{tax_ref}"),
        (uah_row + 2, "EMPL", f"={get_column_letter(total_empl_col)}{total_row}"),
        (uah_row + 3, "STUDIO", f"={get_column_letter(usd_col)}{tax_row}-{get_column_letter(usd_col)}{uah_row + 2}"),
    ]
    for row, label, formula in rows:
        ws.cell(row, label_col, label).font = CALIBRI_BOLD
        ws.cell(row, usd_col, formula)
        ws.cell(row, uah_col, f"={get_column_letter(usd_col)}{row}*{fx:g}")

    ws.column_dimensions["A"].width = 11
    ws.column_dimensions["B"].width = 72
    for col in range(3, tax_col + 1):
        ws.column_dimensions[get_column_letter(col)].width = 14
    _write_employeers_sheet(wb, db)
    _relabel_calculator_seats(wb, crew, name, "mgx")
    _atomic_save(wb, path)
    return path


def _write_employeers_sheet(wb, db: dict) -> None:
    name = next((n for n in wb.sheetnames if n.strip().lower() == "employeers"), None)
    ws = wb[name] if name else wb.create_sheet("Employeers")
    for r in range(6, 31):
        for c in range(1, 9):
            ws.cell(r, c).value = None
    ws["E4"] = "LISENBART FILM CREW"
    headers = ["", "name", "phone", "email", "name of bank", "bank card", "IBAN", "ІПН"]
    fills = ["D9EAD3", "D9EAD3", "FCE4D6", "C9DAF8", "D9D9D9", "D9D9D9", "D9D9D9", "D9D9D9"]
    for i, (label, fill) in enumerate(zip(headers, fills), 1):
        cell = ws.cell(6, i, label or None)
        if label:
            cell.fill = PatternFill("solid", fgColor=fill)
            cell.font = CALIBRI_BOLD
    crew = sorted(pay_people(db), key=lambda p: p.get("payOrder") or 99)
    numbers = [1, 2, 3, 5, 6, 7]
    for i, person in enumerate(crew):
        r = 7 + i
        title = person.get("jobTitle") or ""
        legal = person.get("legalName") or person.get("name") or ""
        shown = f"{legal} - {title}" if title else legal
        ws.cell(r, 1, numbers[i] if i < len(numbers) else i + 1)
        ws.cell(r, 2, shown)
        ws.cell(r, 3, person.get("phone") or None)
        mail = person.get("email") or ""
        if mail.endswith("lisenbart.games"):
            mail = ""
        ws.cell(r, 4, mail or None)
        ws.cell(r, 5, person.get("bank") or None)
        card = normalize_bank_card(person.get("bankCard"))
        card_cell = ws.cell(r, 6, card or None)
        if card:
            card_cell.number_format = "@"
        iban = normalize_iban(person.get("iban"))
        iban_cell = ws.cell(r, 7, iban or None)
        if iban:
            iban_cell.number_format = "@"
        ws.cell(r, 8, person.get("taxId") or None)


def write_employeers(db: dict, path: Path | None = None) -> Path:
    path = Path(path or CALC_PATH)
    wb = load_workbook(path)
    try:
        _write_employeers_sheet(wb, db)
        _atomic_save(wb, path)
        return path
    finally:
        try:
            wb.close()
        except Exception:
            pass


def _atomic_save(wb, path: Path) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(suffix=".xlsx", dir=str(path.parent))
    os.close(fd)
    tmp_path = Path(tmp)
    try:
        wb.save(tmp_path)
        tmp_path.replace(path)
    except Exception:
        try:
            tmp_path.unlink(missing_ok=True)
        except OSError:
            pass
        raise
