"""FOP acts module — monthly contractor acts from Finance (studio FOP ↔ executor FOP).

Board money stays tax-free. This module adds +6% (5% EP + 1% military) when building
an act and when Finance shows real studio cost for flagged FOP people.
"""
from __future__ import annotations

import json
import re
import zipfile
from copy import deepcopy
from calendar import monthrange
from datetime import date, datetime, timedelta
from io import BytesIO
from pathlib import Path
from typing import Any
from urllib.error import URLError
from urllib.request import Request, urlopen
from uuid import uuid4

import client_io
import direction_io
import finance_io

ROOT = Path(__file__).resolve().parent
TEMPLATE_PATH = ROOT / "data" / "finance" / "templates" / "act_fop.docx"
CONTRACT_TEMPLATE_PATH = ROOT / "data" / "finance" / "templates" / "contract_fop.docx"
ACTS_DIR = ROOT / "data" / "fop_acts"

# LLC / employees / PE — person packs live under PE_*.
EMPLOYEES_DRIVE_ID = "1k7syE3mVA5CT1dpwpsoUzDqqpIYbteMA"
PE_DRIVE_ID = "1OjJlZgV6eOicgSRXOIr3QLXUhWUC_ufF"

# Act/contract DOCX templates were authored on Yulia's pack — replace these
# strings when rendering for another executor.
_TEMPLATE_EXECUTOR = {
    "legalName": "Пахомова Юлія Олегівна",
    "shortName": "Пахомова Ю.О.",
    "edrpou": "201160000000000176427",
    "edrpouDate": "08.12.2026",
    "rnokpp": "3311309863",
    "address": "69068, Запорізька обл., місто Запоріжжя, вул. Деповська, буд. 83, кв. 129",
    "iban": "UA223052990000026003020225467",
    "bank": "АТ КБ «ПриватБанк»",
    "mfo": "305299",
    "email": "yulia.pakhomova90@gmail.com",
    "workPhrase": "створення художнього оформлення (арту) для інтерактивних рекламних анімацій",
    "workTitleLong": "Створення художнього оформлення (арту) інтерактивної рекламної анімації",
    "workTitleShort": "Створення художнього оформлення (арту) інтерактивної реклами",
}

# Single SoT with Finance TAX_PCT / FOP_PCT (no second 0.06 literal).
FOP_PCT = float(finance_io.TAX_PCT)
DEFAULT_AD_RATE = float(finance_io.PLAYABLE_FIXED_AD)
NBU_URL = "https://bank.gov.ua/NBUStatService/v1/statdirectory/exchange?valcode=USD&date={ymd}&json"

# Studio (customer) block — matches the signed template.
STUDIO = {
    "legalName": "Лісенбарт Дмитро В’ячеславович",
    "shortName": "Лісенбарт Д.В.",
    "edrpou": "20690000000046690",
    "edrpouDate": "19.03.2019",
    "rnokpp": "2750612938",
    "address": "04213, місто Київ, вул. Прирічна, буд. 9-А, кв. 81",
    "iban": "UA403220010000026007310029661",
    "bank": "АТ «Універсал Банк»",
    "mfo": "322001",
    "email": "dmytro@lisenbart.com",
}

# Seed profiles — enabled FOP executors. ensure_profiles merges without wiping edits.
SEED_PROFILES = {
    "artdir2": {
        "enabled": True,
        "seat": "AD",
        "rateUsd": DEFAULT_AD_RATE,
        "contractNo": "09/12/26",
        "contractDate": "2026-12-09",
        "workTitle": "Створення художнього оформлення (арту) інтерактивної рекламної анімації",
        "workPhrase": "створення художнього оформлення (арту) для інтерактивних рекламних анімацій",
        "legalName": "Пахомова Юлія Олегівна",
        "shortName": "Пахомова Ю.О.",
        "edrpou": "201160000000000176427",
        "edrpouDate": "08.12.2026",
        "rnokpp": "3311309863",
        "address": "69068, Запорізька обл., місто Запоріжжя, вул. Деповська, буд. 83, кв. 129",
        "iban": "UA223052990000026003020225467",
        "bank": "АТ КБ «ПриватБанк»",
        "mfo": "305299",
        "email": "yulia.pakhomova90@gmail.com",
        "phone": "+380991515660",
        "taxNote": "Платник єдиного податку 3 групи, 5%, без ПДВ",
        "driveFolderId": "1xeoDI6MH7u3tyPefSAYigqEPYgoX-5LE",
        "actsFolderId": "1s2QXk_bsF4nfM8oy6s0PUqXPJ444Pp8C",
        "agreementFolderId": "1Wpt5cqtQYlPVmKW5IwrsxNFvWU2-RvwB",
        "paidFolderId": "1fRpgt6-sGxPS_BP6OnvT7k2F5Wzn0cYq",
        "actSeq": 0,
    },
    "programmer1": {
        "enabled": True,
        "seat": "DEV",
        "rateUsd": float(finance_io.PLAYABLE_FIXED_DEV),
        "contractNo": "21/12/26",
        "contractDate": "2026-12-21",
        "workTitle": "Розробка HTML5 інтерактивної рекламної анімації",
        "workPhrase": "розроблення HTML5 інтерактивної рекламної анімації",
        "legalName": "Льопа Богдан Вікторович",
        "shortName": "Льопа Б.В.",
        "edrpou": "201160000000000181865",
        "edrpouDate": "21.12.2026",
        "rnokpp": "3681804179",
        "address": "21015, Вінницька обл., місто Вінниця, вул. Запорізька, буд. 20а, кв. 125",
        "iban": "UA413220010000026008380135777",
        "bank": "АТ «Універсал Банк»",
        "mfo": "322001",
        "bankEdrpou": "21133352",
        "email": "bogdanlyopa@gmail.com",
        "phone": "+380972522512",
        "taxNote": "Платник єдиного податку 3 групи, 5%, без ПДВ",
        "driveFolderId": "1GGC-z9tzwep4tcE_ftReFELEzCfH2pM5",
        "actsFolderId": "1Yu3Tk2fSRCvpKLDiVRPmZ0WWV1fTtVXK",
        "agreementFolderId": "1HaZo6FG04M3OUjmXDZ2cAQy8Bj9sYTJF",
        "paidFolderId": "19A_dkGwuJah_3ap2gjad3l36ifATfXc5",
        "actSeq": 0,
    },
    "manager": {
        "enabled": True,
        "seat": "LP",
        "rateUsd": float(finance_io.PLAYABLE_FIXED_LP),
        "contractNo": "16/12/26",
        "contractDate": "2026-12-16",
        # LP quals (KVED 73.11 / 70.22 / 59.xx) — Dmytro may refine later.
        "workTitle": "Продюсування інтерактивних рекламних анімацій",
        "workPhrase": "продюсування інтерактивних рекламних анімацій",
        "legalName": "Верлінська Анастасія Олегівна",
        "shortName": "Верлінська А.О.",
        "edrpou": "24150000000098167",
        "edrpouDate": "12.03.2019",
        "rnokpp": "3265003800",
        "address": "04052, місто Київ, вул. Глибочицька, буд. 13, кв. 84",
        "iban": "UA933220010000026002340074142",
        "bank": "АТ «Універсал Банк»",
        "mfo": "322001",
        "bankEdrpou": "21133352",
        "email": "averlinskaya@gmail.com",
        "phone": "+380676589797",
        "taxNote": "Платник єдиного податку 3 групи, 5%, без ПДВ",
        "driveFolderId": "1PYRZV_3z5fPLqOGvHsgZ0fqYkmmPMEYY",
        "actsFolderId": "1EAY9AwMlN3v2nVf2kVpLd6zhK67xLaQ4",
        "agreementFolderId": "1rznMky1Y5s7hod_Ujoy027FgCggLuDlv",
        "paidFolderId": "1Nwv1RfTlfwYOwFVWlTR7A-88q6_2FlgT",
        "actSeq": 0,
    },
}

# One-shot stamps: force-write full seed onto the person card (Pay + FOP),
# then never overwrite hand edits again until the stamp value changes.
FOP_CARD_APPLY = {
    "manager": "2026-12-16-anastasiia-fop-card-v2",
    "programmer1": "2026-12-22-bohdan-fop-card-v1",
}

UA_ONES = [
    "",
    "одна",
    "дві",
    "три",
    "чотири",
    "пʼять",
    "шість",
    "сім",
    "вісім",
    "девʼять",
    "десять",
    "одинадцять",
    "дванадцять",
    "тринадцять",
    "чотирнадцять",
    "пʼятнадцять",
    "шістнадцять",
    "сімнадцять",
    "вісімнадцять",
    "девʼятнадцять",
]
UA_TENS = [
    "",
    "",
    "двадцять",
    "тридцять",
    "сорок",
    "пʼятдесят",
    "шістдесят",
    "сімдесят",
    "вісімдесят",
    "девʼяносто",
]
UA_HUNDREDS = [
    "",
    "сто",
    "двісті",
    "триста",
    "чотириста",
    "пʼятсот",
    "шістсот",
    "сімсот",
    "вісімсот",
    "девʼятсот",
]
UA_MONTHS = [
    "",
    "січня",
    "лютого",
    "березня",
    "квітня",
    "травня",
    "червня",
    "липня",
    "серпня",
    "вересня",
    "жовтня",
    "листопада",
    "грудня",
]

W_T = re.compile(r"(<w:t(?:\s[^>]*)?>)(.*?)(</w:t>)", re.DOTALL)
W_P = re.compile(r"<w:p[ >].*?</w:p>", re.DOTALL)

ACT_STATUSES = ("draft", "pending_sign", "pending_payment", "paid")


def drive_folder_url(folder_id: str) -> str:
    fid = str(folder_id or "").strip()
    return f"https://drive.google.com/drive/folders/{fid}" if fid else ""


def fop_pct() -> float:
    return FOP_PCT


def with_fop(amount_usd: float) -> float:
    return round(float(amount_usd or 0) * (1.0 + FOP_PCT), 2)


def fop_tax(amount_usd: float) -> float:
    base = round(float(amount_usd or 0), 2)
    return round(with_fop(base) - base, 2)


def profile(person: dict | None) -> dict:
    raw = (person or {}).get("fop")
    return dict(raw) if isinstance(raw, dict) else {}


def is_fop(person: dict | None) -> bool:
    pack = profile(person)
    if pack:
        return bool(pack.get("enabled"))
    # Legacy hard ids until ensure_profiles runs on live db.
    return str((person or {}).get("id") or "") in SEED_PROFILES


def _mirror_fop_onto_person_card(person: dict, fop: dict, *, overwrite: bool = False) -> bool:
    """Copy FOP identity into the person Pay card fields (Employees SoT)."""
    dirty = False
    mapping = (
        ("legalName", "legalName"),
        ("iban", "iban"),
        ("bank", "bank"),
        ("email", "email"),
        ("phone", "phone"),
        ("rnokpp", "taxId"),
    )
    for fop_key, person_key in mapping:
        val = str(fop.get(fop_key) or "").strip()
        if not val:
            continue
        cur = str(person.get(person_key) or "").strip()
        if cur == val:
            continue
        if cur and not overwrite:
            continue
        person[person_key] = val
        dirty = True
    return dirty


def ensure_profiles(db: dict) -> bool:
    """Attach FOP profiles to known people and mirror onto the person card.

    Missing keys are filled from SEED_PROFILES. For ids in FOP_CARD_APPLY, the
    full seed is written onto person.fop + Pay fields once per stamp (so
    Anastasiia's card is not left empty after Drive-only onboarding).
    """
    dirty = False
    people = db.setdefault("people", [])
    by_id = {str(p.get("id") or ""): p for p in people}
    meta = db.setdefault("meta", {})
    applied = meta.setdefault("fopCardApplied", {})
    if not isinstance(applied, dict):
        applied = {}
        meta["fopCardApplied"] = applied
    for pid, seed in SEED_PROFILES.items():
        person = by_id.get(pid)
        if not person:
            continue
        cur = profile(person)
        stamp = FOP_CARD_APPLY.get(pid)
        force = bool(stamp) and applied.get(pid) != stamp
        if force:
            merged = deepcopy(seed)
            # Keep a higher act counter if acts were already drafted.
            try:
                merged["actSeq"] = max(int(seed.get("actSeq") or 0), int(cur.get("actSeq") or 0))
            except (TypeError, ValueError):
                merged["actSeq"] = int(seed.get("actSeq") or 0)
            person["fop"] = merged
            _mirror_fop_onto_person_card(person, merged, overwrite=True)
            applied[pid] = stamp
            dirty = True
            continue
        if not cur:
            person["fop"] = deepcopy(seed)
            _mirror_fop_onto_person_card(person, person["fop"], overwrite=True)
            dirty = True
            continue
        # Fill missing keys only.
        for key, val in seed.items():
            if key not in cur or cur.get(key) in (None, ""):
                cur[key] = deepcopy(val)
                dirty = True
        person["fop"] = cur
        if _mirror_fop_onto_person_card(person, cur, overwrite=False):
            dirty = True
    if "fopActs" not in meta:
        meta["fopActs"] = []
        dirty = True
    employees_url = drive_folder_url(EMPLOYEES_DRIVE_ID)
    pe_url = drive_folder_url(PE_DRIVE_ID)
    if meta.get("driveEmployees") != employees_url:
        meta["driveEmployees"] = employees_url
        dirty = True
    if meta.get("driveEmployeesPe") != pe_url:
        meta["driveEmployeesPe"] = pe_url
        dirty = True
    return dirty


def acts_list(db: dict) -> list[dict]:
    meta = db.get("meta") or {}
    rows = meta.get("fopActs") or []
    return [r for r in rows if isinstance(r, dict)]


def _parse_day(raw) -> date | None:
    text = str(raw or "").strip()
    if not text:
        return None
    for fmt in ("%Y-%m-%d", "%d.%m.%Y", "%d/%m/%Y"):
        try:
            return datetime.strptime(text[:10], fmt).date()
        except ValueError:
            continue
    return None


def _fmt_dot(d: date) -> str:
    return d.strftime("%d.%m.%Y")


def _fmt_city_date(d: date) -> str:
    return f"«{d.day}» {UA_MONTHS[d.month]} {d.year} року"


def _fmt_uah(amount: float) -> str:
    n = round(float(amount) + 1e-9, 2)
    whole = int(n)
    kop = int(round((n - whole) * 100)) % 100
    body = f"{whole:,}".replace(",", " ")
    return f"{body},{kop:02d}"


def _under_1000(n: int, *, feminine: bool = False) -> str:
    if n < 20:
        if feminine and n == 1:
            return "одна"
        if feminine and n == 2:
            return "дві"
        return UA_ONES[n]
    if n < 100:
        ones = n % 10
        head = UA_TENS[n // 10]
        if not ones:
            return head
        return f"{head} {_under_1000(ones, feminine=feminine)}"
    rest = n % 100
    head = UA_HUNDREDS[n // 100]
    if not rest:
        return head
    return f"{head} {_under_1000(rest, feminine=feminine)}"


def uah_in_words(amount: float) -> str:
    n = round(float(amount) + 1e-9, 2)
    hry = int(n)
    kop = int(round((n - hry) * 100)) % 100
    if hry == 0:
        hry_words = "нуль гривень"
    else:
        parts = []
        millions, rest = divmod(hry, 1_000_000)
        thousands, rest = divmod(rest, 1000)
        if millions:
            parts.append(f"{_under_1000(millions)} мільйон{_ua_million_suffix(millions)}")
        if thousands:
            parts.append(f"{_under_1000(thousands, feminine=True)} тисяч{_ua_thousand_suffix(thousands)}")
        if rest or not parts:
            parts.append(_under_1000(rest, feminine=True))
        words = " ".join(p for p in parts if p).strip()
        hry_words = f"{words} грив{_ua_hry_suffix(hry)}"
    kop_words = f"{kop:02d} коп."
    body = f"{hry_words} {kop_words}"
    return body[:1].upper() + body[1:]


def _ua_hry_suffix(n: int) -> str:
    n = abs(n) % 100
    if 11 <= n <= 14:
        return "ень"
    d = n % 10
    if d == 1:
        return "ня"
    if d in {2, 3, 4}:
        return "ні"
    return "ень"


def _ua_thousand_suffix(n: int) -> str:
    n = abs(n) % 100
    if 11 <= n <= 14:
        return ""
    d = n % 10
    if d == 1:
        return "а"
    if d in {2, 3, 4}:
        return "і"
    return ""


def _ua_million_suffix(n: int) -> str:
    n = abs(n) % 100
    if 11 <= n <= 14:
        return "ів"
    d = n % 10
    if d == 1:
        return ""
    if d in {2, 3, 4}:
        return "и"
    return "ів"


def nbu_rate_on(day: date, fallback: float | None = None) -> dict:
    ymd = day.strftime("%Y%m%d")
    try:
        req = Request(NBU_URL.format(ymd=ymd), headers={"User-Agent": "lg-board-fop"})
        with urlopen(req, timeout=8) as res:
            rows = json.loads(res.read().decode("utf-8"))
        rate = float((rows or [{}])[0].get("rate") or 0)
        if rate > 0:
            return {"rate": round(rate, 4), "date": day.isoformat(), "source": "nbu"}
    except (URLError, TimeoutError, ValueError, TypeError, IndexError, json.JSONDecodeError):
        pass
    fb = float(fallback or finance_io.FALLBACK_NBU)
    return {"rate": fb, "date": day.isoformat(), "source": "fallback"}


def _covered_task_ids(db: dict, person_id: str = "", *, exclude_act_id: str = "") -> set[str]:
    """Packs already on this person's acts. Never block other FOP seats on the same DM."""
    person_id = str(person_id or "").strip()
    used: set[str] = set()
    for act in acts_list(db):
        if person_id and str(act.get("personId") or "") != person_id:
            continue
        if exclude_act_id and str(act.get("id") or "") == exclude_act_id:
            continue
        for tid in act.get("taskIds") or []:
            tid = str(tid or "").strip()
            if tid:
                used.add(tid)
    return used


def list_open_packs(db: dict, person_id: str, *, months: list[str] | None = None) -> list[dict]:
    """Selectable fixed DM packs for this FOP seat — same project set for every FOP.

    Not limited to the Finance active month. Not limited to who is currently
    assigned on the card: fixed DM always bills LP / AD / DEV seats, so each
    enabled FOP person sees the same open packs at their profile rate. Packs
    already on *this* person's act stay locked; other people's acts do not.
    """
    ensure_profiles(db)
    person = next((p for p in (db.get("people") or []) if str(p.get("id") or "") == person_id), None)
    if not person or not is_fop(person):
        return []
    pack = profile(person)
    seat = str(pack.get("seat") or "AD").upper()
    rate = float(pack.get("rateUsd") or DEFAULT_AD_RATE)
    used = _covered_task_ids(db, person_id)
    want_months = set(months or [])
    out: list[dict] = []
    for task in db.get("tasks") or []:
        if not direction_io.is_playables(task) or not client_io.is_superplay(task):
            continue
        if finance_io.playable_billing_mode(task) != "fixed":
            continue
        ym = str(task.get("month") or "")[:7]
        if not re.match(r"^\d{4}-\d{2}$", ym):
            day = finance_io.task_board_day(task)
            ym = day.strftime("%Y-%m") if day else ""
        if want_months and ym not in want_months:
            continue
        tid = str(task.get("id") or "").strip()
        if not tid or tid in used:
            continue
        base = round(float(rate), 2)
        out.append(
            {
                "taskId": tid,
                "month": ym,
                "name": task.get("name") or task.get("game") or tid,
                "seat": seat,
                "baseUsd": base,
                "fopUsd": fop_tax(base),
                "payUsd": with_fop(base),
                "studioStatus": task.get("studioStatus") or "",
            }
        )
    out.sort(key=lambda r: (r.get("month") or "", r.get("name") or ""))
    return out


def _next_act_no(person: dict) -> tuple[str, int]:
    pack = profile(person)
    contract = str(pack.get("contractNo") or "").strip() or "00/00/00"
    seq = int(pack.get("actSeq") or 0) + 1
    return f"{contract}-{seq}", seq


def _month_start(ym: str) -> date:
    y, m = str(ym)[:7].split("-")
    return date(int(y), int(m), 1)


def _month_end(ym: str) -> date:
    y, m = (int(x) for x in str(ym)[:7].split("-"))
    return date(y, m, monthrange(y, m)[1])


def _add_months(day: date, delta: int) -> date:
    y = day.year + (day.month - 1 + delta) // 12
    m = (day.month - 1 + delta) % 12 + 1
    return date(y, m, min(day.day, monthrange(y, m)[1]))


def suggest_act_date(packs: list[dict], *, today: date | None = None) -> date:
    """Default act/signing date: 15th of the month after the latest pack month.

    Matches studio cash cycle: client pays ~15th, money lands 16–17, FOP payout
    follows. If that 15th is already past, use today.
    """
    today = today or date.today()
    months = sorted({str(p.get("month") or "")[:7] for p in packs if re.match(r"^\d{4}-\d{2}$", str(p.get("month") or "")[:7])})
    if months:
        pay = _add_months(_month_start(months[-1]), 1).replace(day=15)
    elif today.day <= 15:
        pay = today.replace(day=15)
    else:
        pay = _add_months(today.replace(day=1), 1).replace(day=15)
    return pay if pay >= today else today


def _period_from(person: dict, packs: list[dict], act_day: date, db: dict | None = None) -> tuple[date, date]:
    """Work period on the act: pack months, not forever from contract day.

    Start = 1st of earliest pack month (clamped up to contract date on the first
    stretch). End = last day of latest pack month — so a January payout act for
    December packs reads «… по 31.12.2026», while act date stays ~15.01.
    """
    contract_day = _parse_day(profile(person).get("contractDate")) or act_day
    months = sorted(
        {
            str(p.get("month") or "")[:7]
            for p in packs
            if re.match(r"^\d{4}-\d{2}$", str(p.get("month") or "")[:7])
        }
    )
    if months:
        start = _month_start(months[0])
        end = _month_end(months[-1])
    else:
        start = date(act_day.year, act_day.month, 1)
        end = act_day

    # Continue after the previous act's period when packs are later months.
    person_id = str(person.get("id") or "")
    if db is not None and person_id:
        prev_ends = []
        for act in acts_list(db):
            if str(act.get("personId") or "") != person_id:
                continue
            pe = _parse_day(act.get("periodTo"))
            if pe:
                prev_ends.append(pe)
        if prev_ends:
            nxt = max(prev_ends) + timedelta(days=1)
            if nxt > start:
                start = nxt

    if contract_day > start:
        start = contract_day
    if start > end:
        end = start
    return start, end


def _plain_wt(xml: str) -> str:
    return "".join(m.group(2) for m in W_T.finditer(xml))


def _strip_marker_highlights(xml: str) -> str:
    """Drop Word yellow marker ribbons — they are template scaffolding, not for print/PDF."""
    xml = re.sub(r'<w:highlight\s+w:val="yellow"\s*/>', "", xml, flags=re.I)
    xml = re.sub(r'<w:highlight\s+w:val="yellow"\s*></w:highlight>', "", xml, flags=re.I)
    return xml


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
        joined = joined.replace(old, new, 1)
        seen = 0

        def put(tm: re.Match) -> str:
            nonlocal seen
            seen += 1
            if seen == 1:
                return tm.group(1) + joined + tm.group(3)
            return tm.group(1) + tm.group(3)

        return W_T.sub(put, block)

    return W_P.sub(para, xml)


def _fill_underscores(xml: str, values: list[str]) -> str:
    """Replace underscore runs in document order with provided values."""
    plain = _plain_wt(xml)
    # Find underscore groups in plain text.
    spans = [(m.start(), m.end()) for m in re.finditer(r"_{2,}", plain)]
    if len(spans) < len(values):
        # Fallback: fewer blanks than expected — still fill what we can.
        pass
    mapping: list[tuple[int, int, str]] = []
    for i, val in enumerate(values):
        if i >= len(spans):
            break
        mapping.append((spans[i][0], spans[i][1], val))
    if not mapping:
        return xml

    runs = list(W_T.finditer(xml))
    parts = [r.group(2) for r in runs]
    # Map plain offsets → run slices.
    new_parts = list(parts)
    for start, end, val in mapping:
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
                new_parts[i] = part[:local_s] + val + part[local_e:]
                placed = True
            else:
                new_parts[i] = part[:local_s] + part[local_e:]
        parts = list(new_parts)

    chunks: list[str] = []
    last = 0
    for i, r in enumerate(runs):
        chunks.append(xml[last : r.start()])
        chunks.append(r.group(1) + new_parts[i] + r.group(3))
        last = r.end()
    chunks.append(xml[last:])
    return "".join(chunks)


def _executor_replacements(pack: dict | None) -> list[tuple[str, str]]:
    """Map Yulia-authored template strings → this executor's FOP pack."""
    pack = pack or {}
    t = _TEMPLATE_EXECUTOR
    legal = str(pack.get("legalName") or t["legalName"]).strip()
    short = str(pack.get("shortName") or t["shortName"]).strip()
    edrpou = str(pack.get("edrpou") or t["edrpou"]).strip()
    edrpou_date = str(pack.get("edrpouDate") or t["edrpouDate"]).strip()
    rnokpp = str(pack.get("rnokpp") or t["rnokpp"]).strip()
    address = str(pack.get("address") or t["address"]).strip()
    iban = str(pack.get("iban") or t["iban"]).strip()
    bank = str(pack.get("bank") or t["bank"]).strip()
    mfo = str(pack.get("mfo") or t["mfo"]).strip()
    email = str(pack.get("email") or t["email"]).strip()
    work_phrase = str(pack.get("workPhrase") or pack.get("workTitle") or t["workPhrase"]).strip()
    work_title = str(pack.get("workTitle") or t["workTitleLong"]).strip()
    tax_note = str(pack.get("taxNote") or "Платник єдиного податку 3 групи, 5%, без ПДВ").strip()
    return [
        (t["legalName"], legal),
        (f"ФОП {t['legalName']}", f"ФОП {legal}"),
        (t["shortName"], short),
        (t["edrpou"], edrpou),
        (t["edrpouDate"], edrpou_date),
        (t["rnokpp"], rnokpp),
        (t["address"], address),
        (t["iban"], iban),
        (t["bank"], bank),
        (t["mfo"], mfo),
        (t["email"], email),
        (t["workPhrase"], work_phrase),
        (t["workTitleLong"], work_title),
        (t["workTitleShort"], work_title),
        ("Платник єдиного податку 3 групи, 5%, без ПДВ", tax_note),
    ]


def _rewrite_docx(src: bytes, replacements: list[tuple[str, str]]) -> bytes:
    zin = zipfile.ZipFile(BytesIO(src))
    xmls = {}
    for name in zin.namelist():
        if name.startswith("word/") and name.endswith(".xml"):
            xmls[name] = zin.read(name).decode("utf-8")
    body = xmls.get("word/document.xml", "")
    for old, new in replacements:
        body = _replace_in_xml(body, old, new)
    body = _strip_marker_highlights(body)
    xmls["word/document.xml"] = body
    for name, chunk in list(xmls.items()):
        if name != "word/document.xml":
            xmls[name] = _strip_marker_highlights(chunk)
    out = BytesIO()
    with zipfile.ZipFile(out, "w", compression=zipfile.ZIP_DEFLATED) as zout:
        for info in zin.infolist():
            data = xmls.get(info.filename)
            if data is None:
                data = zin.read(info.filename)
            else:
                data = data.encode("utf-8")
            zout.writestr(info, data)
    return out.getvalue()


def render_contract_docx(*, pack: dict, contract_no: str, contract_date: date) -> bytes:
    if not CONTRACT_TEMPLATE_PATH.exists():
        raise FileNotFoundError(f"FOP contract template missing: {CONTRACT_TEMPLATE_PATH}")
    src = CONTRACT_TEMPLATE_PATH.read_bytes()
    # Template is Yulia's signed pack: № 09/12/26 · 09 грудня 2026.
    ua_months_gen = {
        1: "січня",
        2: "лютого",
        3: "березня",
        4: "квітня",
        5: "травня",
        6: "червня",
        7: "липня",
        8: "серпня",
        9: "вересня",
        10: "жовтня",
        11: "листопада",
        12: "грудня",
    }
    date_ua = f"{contract_date.day} {ua_months_gen[contract_date.month]} {contract_date.year} року"
    replacements = [
        ("Договір № 09/12/26", f"Договір № {contract_no}"),
        ("09 грудня 2026 року", date_ua),
        *_executor_replacements(pack),
    ]
    return _rewrite_docx(src, replacements)


def render_act_docx(
    *,
    act_no: str,
    contract_no: str,
    contract_date: date,
    act_day: date,
    period_from: date,
    period_to: date,
    qty: int,
    unit_uah: float,
    total_uah: float,
    work_title: str,
    pack: dict | None = None,
) -> bytes:
    if not TEMPLATE_PATH.exists():
        raise FileNotFoundError(f"FOP act template missing: {TEMPLATE_PATH}")
    src = TEMPLATE_PATH.read_bytes()

    words = uah_in_words(total_uah)
    qty_s = str(int(qty))
    unit_s = _fmt_uah(unit_uah)
    total_s = _fmt_uah(total_uah)

    replacements = [
        ("АКТ № 09/12/26-1", f"АКТ № {act_no}"),
        ("Договору № 09/12/26 від 09.12.2026", f"Договору № {contract_no} від {_fmt_dot(contract_date)}"),
        ("«31» грудня 2026 року", _fmt_city_date(act_day)),
        (
            "з 09.12.2026 року по 31.12.2026 року включно",
            f"з {_fmt_dot(period_from)} року по {_fmt_dot(period_to)} року включно",
        ),
        *_executor_replacements(pack),
        (
            "Створення художнього оформлення (арту) інтерактивної рекламної анімації",
            work_title,
        ),
        (
            "Створення художнього оформлення (арту) інтерактивної реклами",
            work_title,
        ),
        ("«QTY»", qty_s),
        ("«UNIT_UAH»", unit_s),
        ("«LINE_UAH»", total_s),
        ("«SUM_UAH»", total_s),
        ("«TOTAL_UAH»", total_s),
        ("«TOTAL_WORDS»", words),
    ]
    return _rewrite_docx(src, replacements)


def build_act(
    db: dict,
    *,
    person_id: str,
    task_ids: list[str],
    act_date: str,
    nbu_rate: float | None = None,
) -> dict:
    ensure_profiles(db)
    person = next((p for p in (db.get("people") or []) if str(p.get("id") or "") == person_id), None)
    if not person or not is_fop(person):
        raise ValueError("person is not an enabled FOP executor")
    pack = profile(person)
    if not str(pack.get("contractNo") or "").strip():
        raise ValueError("FOP contract number missing on this person")

    act_day = _parse_day(act_date) or date.today()
    open_packs = {p["taskId"]: p for p in list_open_packs(db, person_id)}
    chosen = []
    for tid in task_ids:
        tid = str(tid or "").strip()
        if not tid:
            continue
        row = open_packs.get(tid)
        if not row:
            raise ValueError(f"pack not available for act: {tid}")
        chosen.append(row)
    if not chosen:
        raise ValueError("pick at least one pack")

    base = round(sum(float(p["baseUsd"]) for p in chosen), 2)
    pay_usd = with_fop(base)
    nbu = (
        {"rate": float(nbu_rate), "date": act_day.isoformat(), "source": "manual"}
        if nbu_rate not in (None, "")
        else nbu_rate_on(act_day)
    )
    fx = float(nbu.get("rate") or finance_io.FALLBACK_NBU)
    qty = len(chosen)
    unit_base = float(pack.get("rateUsd") or chosen[0]["baseUsd"] or DEFAULT_AD_RATE)
    unit_uah = round(with_fop(unit_base) * fx, 2)
    total_uah = round(pay_usd * fx, 2)
    period_from, period_to = _period_from(person, chosen, act_day, db)
    act_no, seq = _next_act_no(person)
    contract_no = str(pack.get("contractNo"))
    contract_date = _parse_day(pack.get("contractDate")) or period_from
    work_title = str(pack.get("workTitle") or "Виконані роботи")

    docx = render_act_docx(
        act_no=act_no,
        contract_no=contract_no,
        contract_date=contract_date,
        act_day=act_day,
        period_from=period_from,
        period_to=period_to,
        qty=qty,
        unit_uah=unit_uah,
        total_uah=total_uah,
        work_title=work_title,
        pack=pack,
    )

    ACTS_DIR.mkdir(parents=True, exist_ok=True)
    safe_no = re.sub(r"[^\w.-]+", "_", act_no)
    filename = f"Akt_{safe_no}_FOP.docx"
    path = ACTS_DIR / filename
    path.write_bytes(docx)

    act_id = f"fopact_{uuid4().hex[:10]}"
    record = {
        "id": act_id,
        "personId": person_id,
        "personName": person.get("name") or person_id,
        "actNo": act_no,
        "contractNo": contract_no,
        "actDate": act_day.isoformat(),
        "periodFrom": period_from.isoformat(),
        "periodTo": period_to.isoformat(),
        "taskIds": [p["taskId"] for p in chosen],
        "packs": chosen,
        "qty": qty,
        "baseUsd": base,
        "fopUsd": fop_tax(base),
        "payUsd": pay_usd,
        "fx": fx,
        "nbu": nbu,
        "unitUah": unit_uah,
        "totalUah": total_uah,
        "totalWords": uah_in_words(total_uah),
        "workTitle": work_title,
        "filename": filename,
        "path": str(path),
        "pdfName": "",
        "pdfPath": "",
        "status": "draft",
        "createdAt": datetime.utcnow().strftime("%Y-%m-%dT%H:%M:%SZ"),
        "driveFolderId": pack.get("actsFolderId") or pack.get("driveFolderId") or "",
    }

    pack["actSeq"] = seq
    person["fop"] = pack
    meta = db.setdefault("meta", {})
    rows = list(meta.get("fopActs") or [])
    rows.append(record)
    meta["fopActs"] = rows
    return record


def push_act_to_drive(act: dict) -> dict:
    """Upload the drafted act into the person's Drive ACTs folder (PDF when possible).

    Local DOCX always stays on disk. Drive is best-effort: missing folder / offline
    Drive leaves the draft usable and records driveError on the act.
    """
    import drive_io

    folder_id = str(act.get("driveFolderId") or "").strip()
    if not folder_id:
        act["driveError"] = "no ACTs folder on this FOP profile"
        return act

    path = Path(str(act.get("path") or ""))
    if not path.is_file():
        act["driveError"] = "local act file missing"
        return act

    docx_bytes = path.read_bytes()
    docx_name = str(act.get("filename") or path.name)
    pdf_name = re.sub(r"\.docx$", ".pdf", docx_name, flags=re.I)
    if pdf_name == docx_name:
        pdf_name = f"{path.stem}.pdf"
    pdf_path = path.with_suffix(".pdf")
    pdf_bytes = b""
    pdf_error = ""
    try:
        pdf_bytes = finance_io.docx_to_pdf(docx_bytes, pdf_path)
    except FileNotFoundError as e:
        pdf_error = str(e)
    except Exception as e:  # noqa: BLE001 — keep draft even if convert fails
        pdf_error = str(e)

    docx_mime = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
    pdf_mime = "application/pdf"
    try:
        uploaded_docx = drive_io.upload_bytes(folder_id, docx_name, docx_bytes, docx_mime)
        act["driveDocxId"] = uploaded_docx.get("id") or ""
        act["driveDocxUrl"] = uploaded_docx.get("url") or ""
        if pdf_bytes:
            uploaded_pdf = drive_io.upload_bytes(folder_id, pdf_name, pdf_bytes, pdf_mime)
            act["driveFileId"] = uploaded_pdf.get("id") or ""
            act["driveUrl"] = uploaded_pdf.get("url") or ""
            act["driveName"] = pdf_name
            act["pdfName"] = pdf_name
            act["pdfPath"] = str(pdf_path)
            act["pdfReady"] = True
        else:
            act["driveFileId"] = act.get("driveDocxId") or ""
            act["driveUrl"] = act.get("driveDocxUrl") or ""
            act["driveName"] = docx_name
            act["pdfReady"] = False
            if pdf_error:
                act["pdfError"] = pdf_error
        act.pop("driveError", None)
    except Exception as e:  # noqa: BLE001 — draft stays local
        act["driveError"] = str(e)
        if pdf_error:
            act["pdfError"] = pdf_error
    return act


def set_act_status(db: dict, act_id: str, status: str) -> dict:
    status = str(status or "").strip()
    if status not in ACT_STATUSES:
        raise ValueError("bad act status")
    rows = acts_list(db)
    act = next((r for r in rows if str(r.get("id") or "") == act_id), None)
    if not act:
        raise ValueError("act not found")
    act["status"] = status
    act["updatedAt"] = datetime.utcnow().strftime("%Y-%m-%dT%H:%M:%SZ")
    if status == "paid":
        act["paidAt"] = act["updatedAt"]
        push_paid_act_to_drive(db, act)
    meta = db.setdefault("meta", {})
    meta["fopActs"] = rows
    return act


def push_paid_act_to_drive(db: dict, act: dict) -> dict:
    """Copy the paid act into the person's Drive Paid folder. Soft-fail."""
    import drive_io

    if str(act.get("paidDriveFileId") or "").strip():
        return act
    person_id = str(act.get("personId") or "").strip()
    person = next((p for p in (db.get("people") or []) if str(p.get("id") or "") == person_id), None)
    folder_id = str(profile(person).get("paidFolderId") or "").strip()
    if not folder_id:
        act["paidDriveError"] = "no Paid folder on this FOP profile"
        return act

    uploads: list[tuple[str, bytes, str]] = []
    try:
        pdf = resolve_act_file(act, "pdf")
        uploads.append((pdf.name, pdf.read_bytes(), "application/pdf"))
    except FileNotFoundError:
        pass
    try:
        docx = resolve_act_file(act, "docx")
        uploads.append(
            (
                docx.name,
                docx.read_bytes(),
                "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            )
        )
    except FileNotFoundError:
        pass
    if not uploads:
        act["paidDriveError"] = "local act file missing"
        return act

    try:
        last = None
        for name, blob, mime in uploads:
            last = drive_io.upload_bytes(folder_id, name, blob, mime)
            if mime == "application/pdf":
                act["paidDriveFileId"] = last.get("id") or ""
                act["paidDriveUrl"] = last.get("url") or ""
                act["paidDriveName"] = name
            else:
                act["paidDriveDocxId"] = last.get("id") or ""
                act["paidDriveDocxUrl"] = last.get("url") or ""
        if not act.get("paidDriveFileId") and last:
            act["paidDriveFileId"] = last.get("id") or ""
            act["paidDriveUrl"] = last.get("url") or ""
            act["paidDriveName"] = str(act.get("filename") or "")
        act.pop("paidDriveError", None)
    except Exception as e:  # noqa: BLE001 — paid stamp still stands
        act["paidDriveError"] = str(e)
    return act


def resolve_act_file(act: dict, kind: str = "docx") -> Path:
    """Local path for download / print. kind: docx | pdf."""
    kind = str(kind or "docx").strip().lower()
    if kind == "pdf":
        for cand in (
            Path(str(act.get("pdfPath") or "")),
            Path(str(act.get("path") or "")).with_suffix(".pdf") if act.get("path") else Path(),
            ACTS_DIR / str(act.get("pdfName") or ""),
            ACTS_DIR / re.sub(r"\.docx$", ".pdf", str(act.get("filename") or ""), flags=re.I),
        ):
            if cand and str(cand) not in {".", ""} and cand.is_file() and cand.stat().st_size > 200:
                return cand
        raise FileNotFoundError("PDF not ready — open DOCX or regenerate after LibreOffice is on the server")
    path = Path(str(act.get("path") or ""))
    if path.is_file():
        return path
    alt = ACTS_DIR / str(act.get("filename") or "")
    if alt.is_file():
        return alt
    raise FileNotFoundError("act file missing")


def _trash_act_drive_files(act: dict) -> dict:
    """Best-effort trash of Drive DOCX/PDF for this act (same Remove action)."""
    import drive_io

    ids: list[str] = []
    for key in ("driveFileId", "driveDocxId", "paidDriveFileId", "paidDriveDocxId"):
        fid = str(act.get(key) or "").strip()
        if fid and fid not in ids:
            ids.append(fid)
    trashed: list[str] = []
    errors: list[str] = []
    for fid in ids:
        try:
            if drive_io.trash_file(fid):
                trashed.append(fid)
        except Exception as e:  # noqa: BLE001 — board remove still proceeds
            errors.append(f"{fid}: {e}")
    return {"trashedIds": trashed, "errors": errors}


def delete_act(db: dict, act_id: str) -> dict:
    """Remove an act from the board and trash its Drive ACTs files when known.

    Local DOCX/PDF under data/fop_acts are unlinked when present. Act numbers
    roll back when the deleted act was the latest for that person. Drive trash
    is best-effort (already-gone files do not block Remove).
    """
    ensure_profiles(db)
    act_id = str(act_id or "").strip()
    rows = acts_list(db)
    act = next((r for r in rows if str(r.get("id") or "") == act_id), None)
    if not act:
        raise ValueError("act not found")
    person_id = str(act.get("personId") or "")
    act_no = str(act.get("actNo") or "")
    drive_trash = _trash_act_drive_files(act)
    kept = [r for r in rows if str(r.get("id") or "") != act_id]
    meta = db.setdefault("meta", {})
    meta["fopActs"] = kept

    person = next((p for p in (db.get("people") or []) if str(p.get("id") or "") == person_id), None)
    if person and is_fop(person):
        pack = profile(person)
        seq = int(pack.get("actSeq") or 0)
        m = re.search(r"-(\d+)$", act_no)
        if m and int(m.group(1)) == seq and seq > 0:
            pack["actSeq"] = seq - 1
            person["fop"] = pack

    for key in ("path", "pdfPath"):
        p = Path(str(act.get(key) or ""))
        if p.is_file() and ACTS_DIR.resolve() in p.resolve().parents:
            try:
                p.unlink()
            except OSError:
                pass
    fname = str(act.get("filename") or "")
    if fname:
        alt = ACTS_DIR / fname
        if alt.is_file():
            try:
                alt.unlink()
            except OSError:
                pass
        pdf_alt = ACTS_DIR / re.sub(r"\.docx$", ".pdf", fname, flags=re.I)
        if pdf_alt.is_file():
            try:
                pdf_alt.unlink()
            except OSError:
                pass

    return {
        "removed": act,
        "personId": person_id,
        "unlockedTaskIds": list(act.get("taskIds") or []),
        "driveTrashedIds": drive_trash.get("trashedIds") or [],
        "driveTrashErrors": drive_trash.get("errors") or [],
    }


def person_act_summary(db: dict, person_id: str) -> dict:
    ensure_profiles(db)
    person = next((p for p in (db.get("people") or []) if str(p.get("id") or "") == person_id), None)
    acts = [a for a in acts_list(db) if str(a.get("personId") or "") == person_id]
    acts.sort(key=lambda a: a.get("createdAt") or "", reverse=True)
    open_packs = list_open_packs(db, person_id) if is_fop(person) else []
    suggest = suggest_act_date(open_packs)
    return {
        "fop": is_fop(person),
        "profile": profile(person) if is_fop(person) else {},
        "openPacks": open_packs,
        "acts": acts,
        "fopPct": FOP_PCT,
        "suggestActDate": suggest.isoformat(),
        "payHint": "Act date ≈ 15th after pack months (client pay → FOP payout).",
    }
