"""Read/write SP_MGX_check.xlsx as a calculator: hours stay = shifts × 9."""
from __future__ import annotations

import os
import re
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

from io import BytesIO

from openpyxl import Workbook, load_workbook
from openpyxl.comments import Comment
from openpyxl.styles import Alignment, Font, PatternFill, Border, Side
from openpyxl.utils import get_column_letter

import board_env

ROOT = Path(__file__).resolve().parent
XLSX_PATH = board_env.mgx_xlsx_path()
NAME_ID = re.compile(r"^([A-Z]{2}-[A-Z0-9]+-\d+(?:-\d+)?)", re.I)
LG_ID = re.compile(r"lg-id:([A-Za-z0-9_-]+)")

HEADER_FILL = PatternFill("solid", fgColor="D8D8D8")
DX_FILL = PatternFill("solid", fgColor="9DC3E6")
DD_FILL = PatternFill("solid", fgColor="BFBFBF")
DS_FILL = PatternFill("solid", fgColor="C6B19B")
WIP_FILL = PatternFill("solid", fgColor="59BBFF")
CLOSED_FILL = PatternFill("solid", fgColor="92D050")
THIN = Border(
    left=Side(style="hair", color="B4B4B4"),
    right=Side(style="hair", color="B4B4B4"),
    top=Side(style="hair", color="B4B4B4"),
    bottom=Side(style="hair", color="B4B4B4"),
)
CALIBRI = Font(name="Calibri", size=11)
CALIBRI_BOLD = Font(name="Calibri", size=11, bold=True)
CALIBRI_TOTAL = Font(name="Calibri", size=12, bold=True, color="083358")
TOTAL_FILL = PatternFill("solid", fgColor="579BFC")
CENTER = Alignment(horizontal="center", vertical="center")

LINE_FILL = {"DX": DX_FILL, "DD": DD_FILL, "DS": DS_FILL}
LINE_MARKS = {"DX", "DD", "DS"}
ROW_LABELS = {"mgx", "shifts", "hours", "deadline", "project name", "d.line", "empl"}
PROJECT_NAME_RE = re.compile(r"^(DD|DX|DS)-.+$", re.I)

# ECMA theme index: 0 lt1, 1 dk1, 2 lt2, 3 dk2, 4–9 accents. Google Sheets
# paints WIP blue as theme 8 (accent5) and Closed green as theme 9 (accent6).
_THEME_FALLBACK = [
    "FFFFFF",
    "000000",
    "E7E6E6",
    "44546A",
    "5B9BD5",
    "ED7D31",
    "A5A5A5",
    "FFC000",
    "5B9BD5",
    "70AD47",
    "0563C1",
    "954F72",
]
_THEME_NAMES = (
    "lt1",
    "dk1",
    "lt2",
    "dk2",
    "accent1",
    "accent2",
    "accent3",
    "accent4",
    "accent5",
    "accent6",
    "hlink",
    "folHlink",
)
_WIP_STATUSES = {
    "quote",
    "wip",
    "revision",
    "tlcheck",
    "check",
    "done",
    "approve",
    "preview",
    "finalize",
    "new",
    "storyboard",
    "clientart",
    "finalart",
    "build",
    "htmlready",
    "artready",
    "paused",
    "cancelled",
}


def _apply_tint(rgb: str, tint: float) -> str:
    raw = str(rgb or "").replace("#", "").upper()
    if len(raw) != 6:
        return raw
    try:
        t = float(tint or 0)
    except (TypeError, ValueError):
        return raw
    if abs(t) < 1e-9:
        return raw
    out = []
    for i in range(0, 6, 2):
        c = int(raw[i : i + 2], 16)
        if t < 0:
            c = int(round(c * (1 + t)))
        else:
            c = int(round(c + (255 - c) * t))
        out.append(f"{max(0, min(255, c)):02X}")
    return "".join(out)


def theme_rgbs(wb) -> list[str]:
    """Resolve workbook theme scheme colors to RRGGBB, else Office-ish fallback."""
    colors = list(_THEME_FALLBACK)
    raw = getattr(wb, "loaded_theme", None)
    if not raw:
        return colors
    try:
        from xml.etree import ElementTree as ET

        root = ET.fromstring(raw)
        ns = {"a": "http://schemas.openxmlformats.org/drawingml/2006/main"}
        scheme = root.find(".//a:clrScheme", ns)
        if scheme is None:
            return colors
        by_name = {}
        for child in list(scheme):
            tag = child.tag.rsplit("}", 1)[-1]
            srgb = child.find(".//{http://schemas.openxmlformats.org/drawingml/2006/main}srgbClr")
            sys_el = child.find(".//{http://schemas.openxmlformats.org/drawingml/2006/main}sysClr")
            val = ""
            if srgb is not None:
                val = str(srgb.get("val") or "")
            elif sys_el is not None:
                val = str(sys_el.get("lastClr") or "")
            val = val.replace("#", "").upper()
            if len(val) == 8:
                val = val[2:]
            if len(val) == 6:
                by_name[tag] = val
        for i, name in enumerate(_THEME_NAMES):
            if by_name.get(name):
                colors[i] = by_name[name]
    except Exception:
        return list(_THEME_FALLBACK)
    return colors


def _cell_fill_hex(cell, theme: list[str] | None = None) -> str:
    fill = getattr(cell, "fill", None)
    if not fill or fill.patternType in (None, "none"):
        return ""
    color = fill.fgColor
    if not color:
        return ""
    ctype = getattr(color, "type", None)
    tint = getattr(color, "tint", 0) or 0
    palette = theme or _THEME_FALLBACK
    if ctype == "theme":
        try:
            idx = int(color.theme)
        except (TypeError, ValueError):
            return ""
        if 0 <= idx < len(palette):
            return _apply_tint(palette[idx], tint)
        return ""
    if ctype == "rgb" and color.rgb:
        raw = str(color.rgb).replace("#", "").upper()
        if raw in {"00000000", "FFFFFFFF"}:
            return ""
        if len(raw) == 8:
            raw = raw[2:]
        return _apply_tint(raw, tint) if len(raw) == 6 else ""
    return ""


def status_from_line_fill(hex_color: str) -> str:
    """Left DX/DD cell: green = Closed, blue = WIP. Same marks as SP_MGX_check."""
    raw = str(hex_color or "").replace("#", "").upper()
    if len(raw) == 8:
        raw = raw[2:]
    if len(raw) != 6:
        return ""
    r, g, b = int(raw[0:2], 16), int(raw[2:4], 16), int(raw[4:6], 16)
    if g >= 150 and g > b + 20 and g >= r:
        return "closed"
    if b >= 150 and b > r + 20:
        return "wip"
    return ""


def line_fill_for_status(status: str) -> PatternFill | None:
    if status == "closed":
        return CLOSED_FILL
    if status in _WIP_STATUSES:
        return WIP_FILL
    return None


def _hex_fill(color: str) -> PatternFill:
    raw = (color or "92D050").replace("#", "")
    if len(raw) == 8:
        raw = raw[2:]
    return PatternFill("solid", fgColor=raw[:6] or "92D050")


def sheet_name_for(ym: str) -> str:
    y, m = [int(x) for x in ym.split("-")]
    return f"{datetime(y, m, 1).strftime('%B')} {str(y)[2:]}"


def _sheet_aliases(ym: str) -> set[str]:
    y, m = [int(x) for x in ym.split("-")]
    dt = datetime(y, m, 1)
    yy = str(y)[2:]
    return {
        f"{dt.strftime('%B')} {yy}".lower(),
        f"{dt.strftime('%B')} {y}".lower(),
        f"{dt.strftime('%b')} {yy}".lower(),
        f"{dt.strftime('%b')} {y}".lower(),
    }


def find_sheet(wb, ym: str):
    want = _sheet_aliases(ym)
    for name in wb.sheetnames:
        if name.strip().lower() in want:
            return wb[name]
    return None


def _looks_like_project(name: str) -> bool:
    return bool(PROJECT_NAME_RE.match(str(name or "").strip()))


def _cell_text(value) -> str:
    if value in (None, ""):
        return ""
    return str(value).strip()


def _project_name(col_a: str, col_b: str) -> str:
    """PROJECT NAME is column B. A project typed only in A still counts."""
    b = col_b.strip()
    a = col_a.strip()
    if b and b.lower() not in ROW_LABELS and b.upper() not in LINE_MARKS:
        return b
    if _looks_like_project(a):
        return a
    return ""


def designers(db: dict) -> list[dict]:
    people = [p for p in db.get("people") or [] if p.get("role") in {"teamlead", "designer"}]
    return sorted(people, key=lambda p: (p.get("payOrder") or 99, p.get("name") or ""))


def role_seat_label(person: dict | None, used: dict, board: str = "mgx") -> str:
    """EMPL N → LP 1 / TL 1 / MD 1 / ARTD 1 / DEV 1, counted left to right."""
    role = str((person or {}).get("role") or "")
    if role == "manager":
        used["lp"] = used.get("lp", 0) + 1
        return f"LP {used['lp']}"
    if role == "teamlead":
        used["tl"] = used.get("tl", 0) + 1
        return f"TL {used['tl']}"
    if role == "programmer":
        used["dev"] = used.get("dev", 0) + 1
        return f"DEV {used['dev']}"
    if role == "art_director":
        used["art"] = used.get("art", 0) + 1
        return f"ARTD {used['art']}"
    if board == "playables":
        return "MOTION"
    used["md"] = used.get("md", 0) + 1
    return f"MD {used['md']}"


def seat_labels_for(people: list[dict], board: str = "mgx") -> list[str]:
    used: dict = {}
    return [role_seat_label(p, used, board=board) for p in people or []]


_EMPL_SEAT_RE = re.compile(r"^EMPL\s*(\d+)$", re.I)
_ROLE_SEAT_RE = re.compile(r"^(LP|TL|MD|ARTD|DEV)\s*\d+$", re.I)


def is_empl_seat(value) -> bool:
    return bool(_EMPL_SEAT_RE.match(str(value or "").strip()))


def rewrite_empl_tokens_on_sheet(ws, labels: list[str]) -> None:
    """EMPL 1 / EMPL 2… → LP 1, TL 1, MD 1… on header rows. Leave Total EMPL alone."""
    if not labels:
        return
    max_r = min(ws.max_row or 1, 160)
    max_c = min(ws.max_column or 1, 36)
    for r in range(1, max_r + 1):
        b = _cell_text(ws.cell(r, 2).value)
        if PROJECT_NAME_RE.match(b or ""):
            continue
        a = _cell_text(ws.cell(r, 1).value)
        if a.isdigit() and len(b) > 18:
            continue
        empl_cols: list[int] = []
        present: list[str] = []
        for c in range(1, max_c + 1):
            v = str(ws.cell(r, c).value or "").strip()
            if is_empl_seat(v):
                empl_cols.append(c)
            elif _ROLE_SEAT_RE.match(v):
                present.append(v)
        if not empl_cols:
            continue
        needed = [lab for lab in labels if lab not in present]
        for i, c in enumerate(empl_cols):
            cell = ws.cell(r, c)
            cell.value = needed[i] if i < len(needed) else None
            cell.fill = HEADER_FILL
            cell.font = CALIBRI_BOLD
            cell.alignment = CENTER
            cell.border = THIN


def _as_shift(value) -> float:
    if value in (None, ""):
        return 0.0
    if isinstance(value, str) and value.strip().startswith("="):
        return 0.0
    try:
        return float(str(value).replace(",", "."))
    except (TypeError, ValueError):
        return 0.0


def _hours_value(value, shifts: float) -> float:
    if isinstance(value, str) and value.strip().startswith("="):
        return round(shifts * 9, 1)
    try:
        if value not in (None, ""):
            return float(str(value).replace(",", "."))
    except (TypeError, ValueError):
        pass
    return round(shifts * 9, 1) if shifts else 0.0


def round_hours(value) -> float:
    try:
        n = float(str(value).replace(",", "."))
    except (TypeError, ValueError):
        return 0.0
    if n <= 0:
        return 0.0
    return round(n, 1)


def help_entries(task: dict) -> list[dict]:
    """Studio hours given to helpers. Client HOURS stay on the task."""
    who = str(task.get("assigneeId") or "").strip()
    out: list[dict] = []
    seen: set[str] = set()
    for row in task.get("help") or []:
        pid = str((row or {}).get("id") or "").strip()
        lengths = normalize_length_rows((row or {}).get("lengthHours"))
        hours = person_hours_from_lengths((row or {}).get("hours"), lengths)
        if not pid or pid == who or hours <= 0 or pid in seen:
            continue
        seen.add(pid)
        item = {"id": pid, "hours": hours}
        if lengths:
            item["lengthHours"] = lengths
        out.append(item)
    return out


def parse_length_sec(raw) -> int | None:
    """Accept 30, 30s, 60 sec → integer seconds. Empty / junk → None."""
    text = str(raw or "").strip().lower().replace(",", ".")
    if not text:
        return None
    text = text.replace("seconds", "").replace("second", "").replace("secs", "").replace("sec", "")
    text = text.replace("s", "").strip()
    try:
        n = float(text)
    except (TypeError, ValueError):
        return None
    if n <= 0 or n > 3600:
        return None
    return int(round(n))


def normalize_length_rows(raw) -> list[dict]:
    """[{sec, hours}, ...] for one performer. Same sec twice keeps the first."""
    out: list[dict] = []
    seen: set[int] = set()
    for row in raw or []:
        sec = parse_length_sec((row or {}).get("sec") if (row or {}).get("sec") is not None else (row or {}).get("length"))
        hours = round_hours((row or {}).get("hours"))
        if sec is None or hours <= 0 or sec in seen:
            continue
        seen.add(sec)
        out.append({"sec": sec, "hours": hours})
    out.sort(key=lambda row: (-row["sec"], row["hours"]))
    return out


def length_rows_total(rows) -> float:
    return round(sum(float(row.get("hours") or 0) for row in normalize_length_rows(rows)), 1)


def length_rows_override_total(rows) -> bool:
    """True only when length breakdown has real rows.

    Contract (Playtika Who · hours):
    - non-empty length rows → person total = sum(lengths), typed total is derived
    - empty list / missing rows → typed total (assigneeHours) is source of truth

    Never treat ``[]`` like "present data" via ``is not None`` — that wiped LP totals.
    """
    return bool(normalize_length_rows(rows))


def apply_length_roll_to_lead(task: dict, pending_length_rows) -> bool:
    """Roll lead assigneeHours from length rows when they are non-empty.

    ``pending_length_rows`` is None when the payload omitted lengthHours.
    An empty list means clear the breakdown and keep the typed total.
    Returns True when lead hours were overwritten from lengths.
    """
    if pending_length_rows is None:
        return False
    if not length_rows_override_total(pending_length_rows):
        return False
    if not str(task.get("assigneeId") or "").strip():
        return False
    task["assigneeHours"] = length_rows_total(pending_length_rows)
    return True


def person_hours_from_lengths(hours_value, length_rows) -> float:
    """If the performer has length breakdown, that sum is their hours."""
    lengths = normalize_length_rows(length_rows)
    if lengths:
        return length_rows_total(lengths)
    return round_hours(hours_value)


def length_hours_entries(task: dict) -> list[dict]:
    """All chronometry rows on the card (lead + helpers) for client report."""
    rows: list[dict] = []
    rows.extend(normalize_length_rows(task.get("lengthHours")))
    for help_row in task.get("help") or []:
        rows.extend(normalize_length_rows((help_row or {}).get("lengthHours")))
    # Merge same sec across people for the client-facing breakdown.
    by_sec: dict[int, float] = {}
    for row in rows:
        sec = int(row["sec"])
        by_sec[sec] = round(by_sec.get(sec, 0.0) + float(row["hours"] or 0), 1)
    out = [{"sec": sec, "hours": hours} for sec, hours in by_sec.items() if hours > 0]
    out.sort(key=lambda row: (-row["sec"], row["hours"]))
    return out


def length_hours_total(task: dict) -> float:
    return round(sum(row["hours"] for row in length_hours_entries(task)), 1)


def playtika_people_hours(task: dict) -> float:
    owned = person_hours_from_lengths(task.get("assigneeHours"), task.get("lengthHours"))
    given = 0.0
    who = str(task.get("assigneeId") or "").strip()
    for row in task.get("help") or []:
        pid = str((row or {}).get("id") or "").strip()
        if not pid or pid == who:
            continue
        given += person_hours_from_lengths((row or {}).get("hours"), (row or {}).get("lengthHours"))
    return round(max(0.0, owned) + given, 1)


def client_hours(task: dict, shift_hours: float = 9) -> float:
    import client_io
    import direction_io

    # Playtika prepaid bank: billed = Who · hours (each MD may break hours into lengths).
    # no separate Client field.
    if client_io.is_playtika(task) and not direction_io.is_playables(task):
        people = playtika_people_hours(task)
        # Presence = real rows / explicit assigneeHours, not truthy junk like [{ }].
        if (
            people > 0
            or task.get("assigneeHours") is not None
            or length_rows_override_total(task.get("lengthHours"))
            or any(length_rows_override_total((row or {}).get("lengthHours")) for row in (task.get("help") or []))
        ):
            return people
        # Legacy cards that only stored task.hours before Who · hours.
    try:
        h = float(task.get("hours") or 0)
        if h:
            return round(h, 1)
    except (TypeError, ValueError):
        pass
    try:
        return round(float(task.get("shifts") or 0) * float(shift_hours or 9), 1)
    except (TypeError, ValueError):
        return 0.0


def hours_for_person(task: dict, person_id: str, shift_hours: float = 9) -> float:
    pid = str(person_id or "").strip()
    if not pid:
        return 0.0
    dept = str(task.get("department") or task.get("direction") or "").lower()
    if "play" in dept:
        import playables_io

        return playables_io.hours_for_person(task, pid)
    import client_io

    help_rows = help_entries(task)
    given = round(sum(row["hours"] for row in help_rows), 1)
    who = str(task.get("assigneeId") or "").strip()
    if client_io.is_playtika(task):
        # Payroll = Who · hours; length breakdown on a person rolls into that person.
        if pid == who:
            return person_hours_from_lengths(task.get("assigneeHours"), task.get("lengthHours"))
        for row in task.get("help") or []:
            if str((row or {}).get("id") or "").strip() == pid:
                return person_hours_from_lengths((row or {}).get("hours"), (row or {}).get("lengthHours"))
        return 0.0
    total = client_hours(task, shift_hours)
    remainder = max(0.0, round(total - given, 1))
    if pid == who:
        return remainder
    for row in help_rows:
        if row["id"] == pid:
            return row["hours"]
    return 0.0


def normalize_help(task: dict, people_ids: set[str] | None = None) -> list[dict]:
    who = str(task.get("assigneeId") or "").strip()
    import direction_io

    import client_io

    playable = direction_io.is_playables(task) or direction_io.of_name(str(task.get("name") or "")) == direction_io.PLAYABLES
    if playable:
        # Playables billed hours are DL-only and often 0. Cap against the AD seat
        # (owner remainder + helpers), same pool MGX uses for client hours.
        total = round(round_hours(task.get("assigneeHours")) + sum(row["hours"] for row in help_entries(task)), 1)
    elif client_io.is_playtika(task):
        # People hours are the source of truth — do not clip helpers against a Client field.
        total = None
    else:
        total = client_hours(task)
    rows = []
    used = 0.0
    for row in help_entries(task):
        pid = row["id"]
        if people_ids is not None and pid not in people_ids:
            continue
        if pid == who:
            continue
        hours = row["hours"]
        if total is not None and used + hours > total + 0.001:
            hours = round(max(0.0, total - used), 1)
        if hours <= 0:
            continue
        item = {"id": pid, "hours": hours}
        lengths = normalize_length_rows(row.get("lengthHours"))
        if lengths:
            item["lengthHours"] = lengths
            item["hours"] = length_rows_total(lengths)
        rows.append(item)
        used = round(used + item["hours"], 1)
        if total is not None and used >= total:
            break
    task["help"] = rows
    return rows


def _norm_name(name: str) -> str:
    return " ".join(str(name or "").strip().split()).lower()


def people_by_name(people: list[dict]) -> dict:
    """Map visible names and aliases (Маша → Марія) to the crew record."""
    out: dict = {}
    for person in people or []:
        keys = [person.get("name"), *(person.get("aliases") or [])]
        for key in keys:
            n = _norm_name(key)
            if n:
                out[n] = person
    return out


def _id_key(name: str) -> str:
    m = NAME_ID.match(str(name or "").strip())
    return m.group(1).upper() if m else ""


def _deadline_iso(value, ym: str) -> str:
    """Studio dates are day-first. Excel often stores 07/10 as 10 July."""
    y = m = 0
    try:
        y, m = [int(x) for x in str(ym or "").split("-")[:2]]
    except (TypeError, ValueError):
        pass
    if isinstance(value, datetime):
        dt = value
        if m and dt.month != m and dt.day == m:
            try:
                dt = dt.replace(year=y or dt.year, month=m, day=dt.month)
            except ValueError:
                pass
        return dt.strftime("%Y-%m-%d")
    text = str(value or "").strip()
    if not text:
        return ""
    for fmt in ("%Y-%m-%d", "%d/%m/%Y", "%d.%m.%Y", "%d/%m", "%d.%m"):
        try:
            dt = datetime.strptime(text, fmt)
            if fmt in {"%d/%m", "%d.%m"}:
                dt = dt.replace(year=y or datetime.utcnow().year)
            return dt.strftime("%Y-%m-%d")
        except ValueError:
            continue
    return text


def _person_id_from_cell(cell) -> str:
    note = getattr(cell.comment, "text", "") or ""
    m = LG_ID.search(note)
    return m.group(1) if m else ""


def _stamp_person_header(cell, person: dict) -> None:
    cell.value = person.get("name") or cell.value
    cell.font = CALIBRI_BOLD
    cell.alignment = CENTER
    cell.comment = Comment(f"lg-id:{person['id']}", "LG")


def _header_columns(ws) -> list[dict]:
    cols = []
    for col in range(6, 48):
        cell = ws.cell(1, col)
        raw = cell.value
        pid = _person_id_from_cell(cell)
        if (raw is None or str(raw).strip() == "") and not pid:
            if cols:
                break
            continue
        cols.append(
            {
                "col": col,
                "name": str(raw or "").strip(),
                "id": pid,
            }
        )
    return cols


def parse_workbook(path: Path, ym: str) -> dict:
    empty = {"people": [], "rows": [], "sheet": None}
    try:
        wb = load_workbook(path, data_only=False)
    except Exception as e:
        print(f"[excel] parse {path}: {e}", flush=True)
        return empty
    try:
        ws = find_sheet(wb, ym)
        if ws is None:
            return empty
        theme = theme_rgbs(wb)
        headers = _header_columns(ws)
        people = [h["name"] for h in headers if h["name"]]
        rows = []
        line = "DX"
        for r in range(2, (ws.max_row or 1) + 1):
            a = _cell_text(ws.cell(r, 1).value)
            b = _cell_text(ws.cell(r, 2).value)
            if a.lower() == "total":
                continue
            if a.upper() in LINE_MARKS and (not b or b.lower() in ROW_LABELS):
                line = a.upper()
                continue
            name = _project_name(a, b)
            if not name:
                continue
            shifts_n = _as_shift(ws.cell(r, 3).value)
            hours_n = _hours_value(ws.cell(r, 4).value, shifts_n)
            deadline = ws.cell(r, 5).value
            shares = []
            for h in headers:
                val = ws.cell(r, h["col"]).value
                if val in (None, ""):
                    continue
                hh = _hours_value(val, shifts_n)
                if hh <= 0:
                    continue
                shares.append({"id": h.get("id") or "", "name": h.get("name") or "", "hours": hh})
            assignee = ""
            assignee_id = ""
            if shares:
                primary = max(shares, key=lambda s: (s["hours"], s["name"]))
                assignee = primary.get("name") or ""
                assignee_id = primary.get("id") or ""
            deadline_s = _deadline_iso(deadline, ym)
            prefix = name.split("-", 1)[0].upper()
            excel_status = status_from_line_fill(_cell_fill_hex(ws.cell(r, 1), theme))
            rows.append(
                {
                    "name": name,
                    "line": prefix if prefix in {"DD", "DX", "DS"} else line,
                    "shifts": shifts_n,
                    "hours": hours_n,
                    "deadline": deadline_s,
                    "assigneeName": assignee,
                    "assigneeId": assignee_id,
                    "shares": shares,
                    "excelStatus": excel_status,
                }
            )
        return {"people": people, "rows": rows, "sheet": ws.title}
    finally:
        try:
            wb.close()
        except Exception:
            pass


def _resolved_shares(row: dict, people: list[dict], by_name: dict) -> list[dict]:
    ids = {p["id"] for p in people}
    out = []
    seen: set[str] = set()
    for share in row.get("shares") or row.get("help") or []:
        pid = str(share.get("id") or "").strip()
        if not pid or pid not in ids:
            person = by_name.get(_norm_name(share.get("name") or ""))
            pid = person["id"] if person else ""
        hours = round_hours(share.get("hours"))
        if not pid or pid not in ids or hours <= 0 or pid in seen:
            continue
        seen.add(pid)
        out.append({"id": pid, "hours": hours})
    return out


def _help_from_row(row: dict, people: list[dict], by_name: dict, assignee_id: str) -> list[dict]:
    return [s for s in _resolved_shares(row, people, by_name) if s["id"] != assignee_id]


def dropped_sets(db: dict) -> tuple[set[str], set[str]]:
    names = {str(n).strip() for n in (db.get("droppedNames") or []) if str(n).strip()}
    keys = {_id_key(n) for n in names if _id_key(n)}
    return names, keys


def is_dropped_name(name: str, dropped: set[str], dropped_keys: set[str]) -> bool:
    title = str(name or "").strip()
    key = _id_key(title)
    return title in dropped or bool(key and key in dropped_keys)


def absorb_task(winner: dict, loser: dict) -> None:
    for field in ("folderUrl", "docUrl", "brief", "resultUrl", "storyboardUrl", "htmlUrl"):
        if not str(winner.get(field) or "").strip() and str((loser or {}).get(field) or "").strip():
            winner[field] = loser[field]
    if len((loser or {}).get("comments") or []) > len(winner.get("comments") or []):
        winner["comments"] = loser["comments"]
    if len((loser or {}).get("videos") or []) > len(winner.get("videos") or []):
        winner["videos"] = loser["videos"]


def name_lives_in_other_month(db: dict, name: str, ym: str) -> bool:
    """True when a live card with this project name already sits in another month."""
    title = str(name or "").strip()
    key = _id_key(title)
    for task in db.get("tasks") or []:
        other = str(task.get("name") or "").strip()
        if not other:
            continue
        if other != title and (not key or _id_key(other) != key):
            continue
        if str(task.get("month") or ym) != ym:
            return True
    return False


def _task_keep_score(task: dict) -> tuple:
    return (
        str(task.get("month") or ""),
        1 if str(task.get("folderUrl") or "").strip() else 0,
        1 if str(task.get("source") or "") == "portal" else 0,
        len(task.get("comments") or []),
        len(task.get("videos") or []),
        str(task.get("id") or ""),
    )


def collapse_duplicate_tasks(db: dict) -> int:
    """One live card per project name. Keep the richest copy and fold links into it."""
    buckets: dict[str, dict] = {}
    for task in db.get("tasks") or []:
        name = str(task.get("name") or "").strip()
        if not name:
            continue
        key = _id_key(name) or name
        prev = buckets.get(key)
        if not prev:
            buckets[key] = task
            continue
        if _task_keep_score(task) >= _task_keep_score(prev):
            absorb_task(task, prev)
            buckets[key] = task
        else:
            absorb_task(prev, task)
    keep = {id(task) for task in buckets.values()}
    before = len(db.get("tasks") or [])
    db["tasks"] = [
        task
        for task in (db.get("tasks") or [])
        if id(task) in keep or not str(task.get("name") or "").strip()
    ]
    return before - len(db.get("tasks") or [])


def _next_task_id(db: dict, prefix: str = "t-xl") -> str:
    used = {str(t.get("id") or "") for t in db.get("tasks") or []}
    n = len(used) + 1
    while f"{prefix}-{n}" in used:
        n += 1
    return f"{prefix}-{n}"


def apply_to_db(db: dict, parsed: dict, ym: str) -> dict:
    """Upsert PROJECT NAME rows. Board owns status/hours/seats on existing cards;
    Excel only discovers new names and is written FROM the board on sync."""
    import direction_io

    people = designers(db)
    by_name = people_by_name(people)
    existing = {
        str(t.get("name") or "").strip(): t
        for t in db.get("tasks") or []
        if (t.get("month") or ym) == ym
        and "play" not in str(t.get("department") or t.get("direction") or "").lower()
    }
    by_key = {}
    for task in existing.values():
        key = _id_key(task.get("name") or "")
        if key and key not in by_key:
            by_key[key] = task
    worldwide = {}
    worldwide_key = {}
    for task in db.get("tasks") or []:
        title = str(task.get("name") or "").strip()
        if not title:
            continue
        worldwide[title] = task
        kid = _id_key(title)
        if kid:
            worldwide_key[kid] = task
    added = 0
    updated = 0
    dropped, dropped_keys = dropped_sets(db)
    seen_names: set[str] = set()
    seen_keys: set[str] = set()
    for row in parsed.get("rows") or []:
        name = row["name"]
        key = _id_key(name)
        if is_dropped_name(name, dropped, dropped_keys):
            continue
        if name_lives_in_other_month(db, name, ym):
            continue
        if name in seen_names or (key and key in seen_keys):
            continue
        seen_names.add(name)
        if key:
            seen_keys.add(key)
        assignee_id = ""
        if row.get("assigneeId") and row["assigneeId"] in {p["id"] for p in people}:
            assignee_id = row["assigneeId"]
        elif row.get("assigneeName"):
            person = by_name.get(_norm_name(row["assigneeName"]))
            if person:
                assignee_id = person["id"]
        shares = _resolved_shares(row, people, by_name)
        task = existing.get(name) or (by_key.get(key) if key else None)
        if not task:
            other = worldwide.get(name) or (worldwide_key.get(key) if key else None)
            if other:
                continue
        keep = (task.get("assigneeId") or "") if task else ""
        people_ids = {p["id"] for p in people}
        if keep and keep in people_ids:
            assignee_id = keep
        help_rows = [s for s in shares if s["id"] != assignee_id]
        excel_status = row.get("excelStatus") or ""
        if task:
            old_name = str(task.get("name") or "").strip()
            task["name"] = name
            task["line"] = row["line"]
            task["month"] = ym
            # Board owns status, hours, seats, deadline for every month.
            # Excel records what the board does on write_month — never the reverse.
            if old_name and old_name != name:
                existing.pop(old_name, None)
            existing[name] = task
            if key:
                by_key[key] = task
            updated += 1
        else:
            dept = direction_io.of_name(name)
            task = {
                "id": _next_task_id(db),
                "name": name,
                "line": row["line"],
                "department": direction_io.DEPT[dept],
                "game": "",
                "shifts": row["shifts"],
                "hours": row["hours"],
                "deadline": row.get("deadline") or "",
                "month": ym,
                "excelStatus": excel_status,
                "studioStatus": "closed" if excel_status == "closed" else ("wip" if excel_status == "wip" else "new"),
                "mondayStatus": "Closed" if excel_status == "closed" else ("WIP" if excel_status == "wip" else "Ready to Start"),
                "assigneeId": assignee_id,
                "help": help_rows,
                "brief": "",
                "folderUrl": "",
                "docUrl": "",
                "resultUrl": "",
                "source": "excel",
                "activity": [{"at": datetime.utcnow().strftime("%Y-%m-%dT%H:%M:%SZ"), "text": "Pulled from SP_MGX_check.xlsx"}],
            }
            db.setdefault("tasks", []).append(task)
            existing[name] = task
            if key:
                by_key[key] = task
            added += 1
    collapse_duplicate_tasks(db)
    return {
        "added": added,
        "updated": updated,
        "matched": added + updated,
        "parsed": len(parsed.get("rows") or []),
        "people": parsed.get("people") or [],
        "sheet": parsed.get("sheet"),
    }


def tasks_for_finance(db: dict, ym: str) -> list[dict]:
    """Hours and assignees for SuperPlay money. Slotomania quotes sit on their own cards."""
    import client_io

    return [
        t
        for t in db.get("tasks") or []
        if (t.get("month") or ym) == ym and client_io.is_superplay(t)
    ]


def _style_range(ws, row: int, cols: int) -> None:
    for c in range(1, cols + 1):
        cell = ws.cell(row, c)
        cell.font = CALIBRI
        cell.border = THIN
        cell.alignment = CENTER if c != 2 else Alignment(vertical="center")


def _label_section_empl(ws, col: int, label: str) -> None:
    for r in range(2, min((ws.max_row or 2) + 1, 80)):
        a = str(ws.cell(r, 1).value or "").strip().upper()
        if a in {"DX", "DD", "DS"}:
            cell = ws.cell(r, col, label)
            cell.fill = HEADER_FILL
            cell.font = CALIBRI_BOLD
            cell.alignment = CENTER
            cell.border = THIN


def _apply_mgx_seat_headers(
    ws, columns: list[tuple[int, dict | None]], people: list[dict] | None = None
) -> None:
    used: dict = {}
    labels: dict[int, str] = {}
    last = 5
    for col, person in columns:
        last = max(last, int(col))
        if person:
            labels[int(col)] = role_seat_label(person, used)
    header_rows = []
    for r in range(2, min((ws.max_row or 2) + 1, 200)):
        a = _cell_text(ws.cell(r, 1).value)
        b = _cell_text(ws.cell(r, 2).value)
        if a.upper() not in LINE_MARKS:
            continue
        if b and b.lower() not in ROW_LABELS:
            continue
        header_rows.append(r)
        c = last + 1
        while is_empl_seat(ws.cell(r, c).value):
            last = max(last, c)
            c += 1
    for r in header_rows:
        for c in range(6, last + 1):
            cell = ws.cell(r, c)
            if c in labels:
                cell.value = labels[c]
            elif is_empl_seat(cell.value):
                cell.value = None
            cell.fill = HEADER_FILL
            cell.font = CALIBRI_BOLD
            cell.alignment = CENTER
            cell.border = THIN
    bound = [p for _, p in columns if p]
    rewrite_empl_tokens_on_sheet(ws, seat_labels_for(people or bound))


def _existing_people_columns(ws, people: list[dict]) -> list[tuple[int, dict | None]]:
    by_id = {p["id"]: p for p in people}
    by_name = people_by_name(people)
    used: set[str] = set()
    columns: list[tuple[int, dict | None]] = []
    for h in _header_columns(ws):
        person = by_id.get(h["id"]) if h.get("id") else None
        if person and person["id"] in used:
            person = None
        if person is None and h.get("name"):
            candidate = by_name.get(h["name"].strip().lower())
            if candidate and candidate["id"] not in used:
                person = candidate
        if person:
            used.add(person["id"])
        columns.append((h["col"], person))
    return columns


def _bind_people_columns(ws, people: list[dict]) -> list[tuple[int, dict | None]]:
    """Bind EMPL columns to person id. The header name is only a label and can change."""
    by_id = {p["id"]: p for p in people}
    by_name = people_by_name(people)
    used = set()
    columns: list[tuple[int, dict | None]] = []
    for h in _header_columns(ws):
        col = h["col"]
        cell = ws.cell(1, col)
        person = by_id.get(h["id"]) if h.get("id") else None
        if person and person["id"] in used:
            person = None
        if person is None and h.get("name"):
            candidate = by_name.get(h["name"].strip().lower())
            if candidate and candidate["id"] not in used:
                person = candidate
        if person:
            _stamp_person_header(cell, person)
            used.add(person["id"])
            columns.append((col, person))
        else:
            columns.append((col, None))
    next_col = max((c for c, _ in columns), default=5) + 1
    n = sum(1 for _, p in columns if p) + 1
    for person in people:
        if person["id"] in used:
            continue
        _stamp_person_header(ws.cell(1, next_col), person)
        _label_section_empl(ws, next_col, role_seat_label(person, {}))
        ws.column_dimensions[get_column_letter(next_col)].width = 13
        columns.append((next_col, person))
        used.add(person["id"])
        next_col += 1
        n += 1
    return columns


def _write_task_row(ws, row: int, task: dict, columns: list[tuple[int, dict | None]]) -> None:
    shifts = task.get("shifts")
    ws.cell(row, 2, task.get("name") or "")
    ws.cell(row, 3, shifts if shifts not in (None, "") else None)
    ws.cell(row, 4, f"=C{row}*9")
    deadline = task.get("deadline") or ""
    if isinstance(deadline, datetime):
        ws.cell(row, 5, deadline)
        ws.cell(row, 5).number_format = "DD.MM"
    elif deadline:
        try:
            ws.cell(row, 5, datetime.strptime(str(deadline)[:10], "%Y-%m-%d"))
            ws.cell(row, 5).number_format = "DD.MM"
        except ValueError:
            ws.cell(row, 5, deadline)
    else:
        ws.cell(row, 5, None)
    help_rows = help_entries(task)
    last_col = 5
    for col, person in columns:
        last_col = max(last_col, col)
        cell = ws.cell(row, col)
        share = hours_for_person(task, person["id"]) if person else 0.0
        if person and share > 0:
            cell.value = share if help_rows else f"=C{row}*9"
            cell.fill = _hex_fill(person.get("color") or "92D050")
        else:
            cell.value = None
            cell.fill = PatternFill(fill_type=None)
    _style_range(ws, row, last_col)
    mark = line_fill_for_status(task.get("studioStatus") or "")
    if mark is not None:
        ws.cell(row, 1).fill = mark
    ws.cell(row, 2).alignment = Alignment(vertical="center")
    ws.cell(row, 4).alignment = CENTER


def _scan_sheet(ws) -> dict:
    headers = {}
    rows = {}
    total_row = None
    line = "DX"
    last_used = 1
    for r in range(2, (ws.max_row or 1) + 1):
        a = _cell_text(ws.cell(r, 1).value)
        b = _cell_text(ws.cell(r, 2).value)
        if a.lower() == "total":
            if total_row is None:
                total_row = r
            last_used = max(last_used, r)
            continue
        if a.upper() in LINE_MARKS and (not b or b.lower() in ROW_LABELS):
            line = a.upper()
            headers[line] = r
            last_used = r
            continue
        name = _project_name(a, b)
        if not name:
            continue
        rows[_norm_name(name)] = {"row": r, "line": line, "name": name}
        last_used = r
    return {"headers": headers, "rows": rows, "total_row": total_row, "last_used": last_used}


def _insert_in_section(ws, scan: dict, line: str) -> int:
    headers = scan["headers"]
    total_row = scan["total_row"]
    start = headers.get(line)
    later = [r for key, r in headers.items() if start and r > start]
    if later:
        bound = min(later)
    elif total_row:
        bound = total_row
    else:
        bound = (scan["last_used"] or 1) + 1
    last_data = start or 1
    for r in range((start or 1) + 1, bound):
        if _project_name(_cell_text(ws.cell(r, 1).value), _cell_text(ws.cell(r, 2).value)):
            last_data = r
    insert_at = last_data + 1
    ws.insert_rows(insert_at)
    if total_row and total_row >= insert_at:
        scan["total_row"] = total_row + 1
    for key, r in list(headers.items()):
        if r >= insert_at:
            headers[key] = r + 1
    for item in scan["rows"].values():
        if item["row"] >= insert_at:
            item["row"] += 1
    scan["last_used"] = max(scan.get("last_used") or 1, insert_at)
    return insert_at


def _delete_sheet_row(ws, scan: dict, row: int) -> None:
    ws.delete_rows(row)
    if scan.get("total_row") and scan["total_row"] > row:
        scan["total_row"] -= 1
    for key, r in list(scan["headers"].items()):
        if r > row:
            scan["headers"][key] = r - 1
    gone = [key for key, item in scan["rows"].items() if item["row"] == row]
    for item in scan["rows"].values():
        if item["row"] > row:
            item["row"] -= 1
    for key in gone:
        scan["rows"].pop(key, None)
    scan["last_used"] = max((scan.get("last_used") or 1) - 1, 1)


def _prune_moved_rows(ws, scan: dict, db: dict, ym: str) -> None:
    """Drop sheet rows whose live card now sits in another month."""
    moved = set()
    moved_keys = set()
    for task in db.get("tasks") or []:
        name = str(task.get("name") or "").strip()
        if not name:
            continue
        if str(task.get("month") or ym) == ym:
            continue
        moved.add(name)
        key = _id_key(name)
        if key:
            moved_keys.add(key)
    if not moved and not moved_keys:
        return
    victims = []
    for item in list((scan.get("rows") or {}).values()):
        name = str(item.get("name") or "").strip()
        key = _id_key(name)
        if name in moved or (key and key in moved_keys):
            victims.append(item["row"])
    for row in sorted(set(victims), reverse=True):
        _delete_sheet_row(ws, scan, row)


def _drop_dropped_rows(ws, scan: dict, db: dict) -> None:
    dropped = {str(n).strip() for n in (db.get("droppedNames") or []) if n}
    dropped_keys = {_id_key(n) for n in dropped if _id_key(n)}
    if not dropped and not dropped_keys:
        return
    victims = []
    for item in scan["rows"].values():
        name = str(item.get("name") or "").strip()
        if name in dropped or (_id_key(name) and _id_key(name) in dropped_keys):
            victims.append(item["row"])
    for row in sorted(set(victims), reverse=True):
        _delete_sheet_row(ws, scan, row)


def _refresh_total(ws, scan: dict, columns: list[tuple[int, dict | None]]) -> None:
    total_row = scan.get("total_row")
    if not total_row:
        return
    end = total_row - 1
    ws.cell(total_row, 1, "total")
    ws.cell(total_row, 3, f"=SUM(C3:C{end})")
    ws.cell(total_row, 4, f"=SUM(D3:D{end})")
    last_col = 5
    for col, _ in columns:
        last_col = max(last_col, col)
        letter = get_column_letter(col)
        ws.cell(total_row, col, f"=SUM({letter}3:{letter}{end})")
    _style_range(ws, total_row, last_col)
    for c in range(1, last_col + 1):
        ws.cell(total_row, c).fill = HEADER_FILL
        ws.cell(total_row, c).font = CALIBRI_BOLD


def rewrite_existing_name(db: dict, ym: str, old_name: str, task: dict, path: Path | None = None) -> bool:
    """Change PROJECT NAME on an existing sheet row. Does not add a new row."""
    path = Path(path or XLSX_PATH)
    if not path.exists():
        return False
    wb = load_workbook(path)
    try:
        ws = find_sheet(wb, ym)
        if ws is None:
            return False
        scan = _scan_sheet(ws)
        columns = _bind_people_columns(ws, designers(db))
        found = scan["rows"].get(_norm_name(old_name))
        if not found:
            old_key = _id_key(old_name)
            if old_key:
                found = next(
                    (item for item in scan["rows"].values() if _id_key(item.get("name") or "") == old_key),
                    None,
                )
        if not found:
            return False
        _write_task_row(ws, found["row"], task, columns)
        _atomic_save(wb, path)
        return True
    finally:
        try:
            wb.close()
        except Exception:
            pass


def write_month(db: dict, ym: str, path: Path | None = None) -> Path:
    """Update the month tab in place. Keep formulas (=C*9) and other sheets."""
    path = Path(path or XLSX_PATH)
    if not path.exists():
        raise FileNotFoundError(f"Excel workbook missing: {path}")
    wb = load_workbook(path)
    try:
        return _write_month_body(db, ym, path, wb)
    finally:
        _close_wb(wb)


def _write_month_body(db: dict, ym: str, path: Path, wb) -> Path:
    ws = find_sheet(wb, ym)
    people = designers(db)
    y = ym.split("-")[0]
    if ws is None:
        ws = wb.create_sheet(sheet_name_for(ym), 0)
        ws.cell(1, 2, f"{y} PROJECT NAME")
        for i, person in enumerate(people):
            _stamp_person_header(ws.cell(1, 6 + i), person)
        labels = ["DX", "MGX", "SHIFTS", "HOURS", "DEADLINE"] + seat_labels_for(people)
        for c, label in enumerate(labels, 1):
            cell = ws.cell(2, c, label)
            cell.fill = HEADER_FILL
            cell.font = CALIBRI_BOLD
            cell.border = THIN
            cell.alignment = CENTER
        dd_row = 6
        labels[0] = "DD"
        for c, label in enumerate(labels, 1):
            cell = ws.cell(dd_row, c, label)
            cell.fill = HEADER_FILL
            cell.font = CALIBRI_BOLD
            cell.border = THIN
            cell.alignment = CENTER
        ws.cell(10, 1, "total")
        ws.column_dimensions["A"].width = 11
        ws.column_dimensions["B"].width = 63
        for col in range(3, 6 + max(len(people), 1)):
            ws.column_dimensions[get_column_letter(col)].width = 13

    scan = _scan_sheet(ws)
    if "DX" not in scan["headers"]:
        scan["headers"]["DX"] = 2
    columns = _bind_people_columns(ws, people)
    _apply_mgx_seat_headers(ws, columns, people)
    for other in wb.worksheets:
        if other is ws:
            continue
        _apply_mgx_seat_headers(other, _existing_people_columns(other, people), people)
    _drop_dropped_rows(ws, scan, db)
    id_index = {
        _id_key(item["name"]): item for item in scan["rows"].values() if _id_key(item["name"])
    }
    import client_io

    # SuperPlay MGX tracker only — Playtika / Slotomania never land in SP_MGX_check.
    tasks = [
        t
        for t in db.get("tasks") or []
        if (t.get("month") or ym) == ym
        and client_io.is_superplay(t)
        and "play" not in str(t.get("department") or t.get("direction") or "").lower()
    ]
    for task in tasks:
        key = _norm_name(task.get("name"))
        kid = _id_key(task.get("name") or "")
        found = scan["rows"].get(key)
        if not found and kid:
            found = id_index.get(kid)
        if found and scan.get("total_row") and found["row"] > scan["total_row"]:
            _delete_sheet_row(ws, scan, found["row"])
            id_index = {
                _id_key(item["name"]): item for item in scan["rows"].values() if _id_key(item["name"])
            }
            found = None
        if found:
            _write_task_row(ws, found["row"], task, columns)
            continue
        line = (task.get("line") or "DD").upper()
        if line not in {"DX", "DD", "DS"}:
            line = "DD"
        if line not in scan["headers"]:
            line = "DD" if "DD" in scan["headers"] else next(iter(scan["headers"]), "DX")
        row = _insert_in_section(ws, scan, line)
        _write_task_row(ws, row, task, columns)
        rec = {"row": row, "line": line, "name": task.get("name")}
        scan["rows"][key] = rec
        if kid:
            id_index[kid] = rec
    _prune_moved_rows(ws, scan, db, ym)
    _refresh_total(ws, scan, columns)
    _atomic_save(wb, path)
    return path


def _atomic_save(wb, path: Path) -> None:
    """Replace the xlsx only after a full write, so a crash cannot leave a 0-byte sheet."""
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


def _close_wb(wb) -> None:
    try:
        wb.close()
    except Exception:
        pass


def _as_float(value, default: float = 0.0) -> float:
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


def client_hours_filename(ym: str, client_id: str = "", projects_only: bool = False) -> str:
    import client_io

    cid = client_io.norm(client_id) if client_id else client_io.SUPERPLAY
    if cid == client_io.SLOTOMANIA:
        prefix = "SLOTOMANIA"
    elif cid == client_io.PLAYTIKA:
        prefix = "PLAYTIKA"
    else:
        prefix = "SUPERPLAY"
    kind = "projects" if projects_only else "hours"
    return f"{prefix}_{kind}_{ym}.xlsx"


CLIENT_STATUS_LABEL = {
    "new": "Ready to Start",
    "wip": "WIP · MD",
    "revision": "Need Fixing",
    "tlcheck": "TL Check",
    "check": "Check",
    "done": "Ready to send",
    "approve": "Client",
    "preview": "Preview · Client",
    "finalize": "Finalize · MD",
    "closed": "Closed",
    "paused": "On Pause",
    "cancelled": "Cancelled",
    "clientart": "Art · Client",
    "finalart": "to DEV",
    "artready": "to DEV",
    "quote": "Ready to Start",
    "storyboard": "Check",
    "htmlready": "Send · HTML",
    "build": "to DEV",
}

# Old Excel / mondayStatus strings → board chip words (client file stays readable).
_CLIENT_STATUS_HEAL = {
    "Done": "Ready to send",
    "Senior Approval": "Client",
    "Appr.": "Client",
    "Sent · HTML": "HTML · Client",
    "Send": "HTML · Client",
    "Sent · Art": "Art · Client",
    "Client art": "Art · Client",
    "Sent": "Art · Client",
    "WIP": "WIP · MD",
    "Final art": "to DEV",
    "Art ready": "to DEV",
    "Art OK": "to DEV",
    "Build": "to DEV",
}


def client_status_label(task: dict | None) -> str:
    import client_io
    import direction_io

    task = task or {}
    raw = str(task.get("mondayStatus") or "").strip()
    if raw:
        if raw in _CLIENT_STATUS_HEAL:
            healed = _CLIENT_STATUS_HEAL[raw]
            # Playables Done / Sent · HTML mean Send · HTML / HTML · Client, not MGX words.
            if direction_io.is_playables(task):
                if raw == "Done":
                    return "Send · HTML"
                if raw in {"Senior Approval", "Appr."}:
                    return "HTML · Client"
            if (not direction_io.is_playables(task)) and client_io.is_playtika(task) and raw == "Done":
                return "Sent to LP"
            return healed
        return raw
    st = str(task.get("studioStatus") or "new")
    try:
        return direction_io.studio_monday_label(task, st)
    except Exception:
        return CLIENT_STATUS_LABEL.get(st, st)


TZ_NAME = re.compile(r"^[A-Za-z0-9_+\-/]{1,64}$")


def parse_tz(name: str) -> ZoneInfo:
    raw = str(name or "").strip()
    if not TZ_NAME.match(raw):
        return ZoneInfo("UTC")
    try:
        return ZoneInfo(raw)
    except Exception:
        return ZoneInfo("UTC")


def zone_city(tz_name: str) -> str:
    part = str(tz_name or "UTC").split("/")[-1].replace("_", " ").strip()
    return part or "UTC"


def local_stamp(now: datetime | None = None, tz_name: str = "UTC") -> str:
    zone = parse_tz(tz_name)
    dt = now or datetime.now(zone)
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc).astimezone(zone)
    else:
        dt = dt.astimezone(zone)
    city = zone_city(getattr(zone, "key", None) or tz_name)
    return f"{dt.day} {dt.strftime('%b %Y, %H:%M')} {city}"


def hours_direction(task: dict) -> str:
    """MGX vs Playable for the client hours sheet. LINE-P- names are Playable even without department."""
    import direction_io

    if direction_io.of_name(str(task.get("name") or "")) == direction_io.PLAYABLES:
        return direction_io.PLAYABLES
    raw = str(task.get("department") or task.get("direction") or "").strip()
    if raw:
        return direction_io.norm_dir(raw)
    return direction_io.MGX


HOURS_HEAD_FILL = PatternFill("solid", fgColor="EAF1F7")
HOURS_SEC_FILL = PatternFill("solid", fgColor="DCE7F1")
HOURS_SEC_SUM_FILL = PatternFill("solid", fgColor="CAD9E8")
HOURS_TOTAL_FILL = PatternFill("solid", fgColor="B5C9DC")
HOURS_TOTAL_SUM_FILL = PatternFill("solid", fgColor="9BB5CE")
HOURS_INK = Font(name="Calibri", size=11, bold=True, color="3D4F63")
HOURS_TOTAL_FONT = Font(name="Calibri", size=12, bold=True, color="1F3348")


def client_hours_bytes(
    db: dict,
    ym: str,
    *,
    generated_at: datetime | None = None,
    tz_name: str = "UTC",
    client_id: str = "",
    projects_only: bool = False,
) -> bytes:
    """Build a fresh client xlsx at download time. Studio gets hours; the client gets project names."""
    import client_io

    ym = str(ym or "").strip()
    cid = client_io.norm(client_id) if client_id else client_io.SUPERPLAY
    shift_hours = _as_float((db.get("meta") or {}).get("shiftHours"), 9) or 9
    tasks = [
        t
        for t in db.get("tasks") or []
        if (t.get("month") or ym) == ym and client_io.of_task(t) == cid
    ]
    sections = []
    if cid == client_io.SLOTOMANIA:
        dirs = (("playables", "Playable"),)
    elif cid == client_io.PLAYTIKA:
        dirs = (("mgx", "MGX"),)
    else:
        dirs = (("mgx", "MGX"), ("playables", "Playable"))
    for dept, prefix in dirs:
        bucket = [t for t in tasks if hours_direction(t) == dept]
        if cid == client_io.SLOTOMANIA:
            lines = list(client_io.lines_of(cid, "playables"))
            extra = sorted(
                {client_io.line_of(t) for t in bucket if client_io.line_of(t) not in lines}
            )
            lines.extend(extra)
        else:
            lines = ["DX", "DD"]
            extra = sorted(
                {client_io.line_of(t) for t in bucket if client_io.line_of(t) not in lines}
            )
            lines.extend(extra)
        for line in lines:
            rows = [t for t in bucket if client_io.line_of(t) == line]
            if not rows:
                continue
            sections.append((f"{prefix} {line}", line, rows))
    year = ym[:4] if len(ym) >= 4 else "2026"

    wb = Workbook()
    ws = wb.active
    ws.title = sheet_name_for(ym)[:31]
    stamp = ws.cell(1, 1, f"Generated {local_stamp(generated_at, tz_name)}")
    stamp.font = Font(name="Calibri", size=11, color="676879")
    last_col = 2 if projects_only else 3
    ws.merge_cells(start_row=1, start_column=1, end_row=1, end_column=last_col)
    headers = (f"{year} PROJECT NAME", "STATUS") if projects_only else (f"{year} PROJECT NAME", "SHIFTS", "HOURS")
    for col, title in enumerate(headers, 1):
        cell = ws.cell(2, col, title)
        cell.font = HOURS_INK
        cell.fill = HOURS_HEAD_FILL
        cell.border = THIN
        cell.alignment = CENTER

    row = 3

    def write_dir_total(label: str, hours: float, count: int) -> None:
        nonlocal row
        ws.cell(row, 1, label)
        value_col = 2 if projects_only else 3
        ws.cell(row, value_col, count if projects_only else round(hours, 1))
        for col in range(1, last_col + 1):
            cell = ws.cell(row, col)
            cell.font = HOURS_TOTAL_FONT
            cell.fill = HOURS_TOTAL_FILL
            cell.border = THIN
        ws.cell(row, value_col).fill = HOURS_TOTAL_SUM_FILL
        ws.cell(row, value_col).alignment = CENTER
        row += 1

    grouped = (("MGX", "MGX TOTAL"), ("Playable", "Playable TOTAL"))
    wrote = 0
    for prefix, total_label in grouped:
        block = [(label, line, rows) for label, line, rows in sections if str(label).startswith(prefix + " ")]
        if not block:
            continue
        if wrote:
            row += 2
        dir_hours = 0.0
        dir_count = 0
        for label, line, rows in block:
            rows = sorted(rows, key=lambda t: str(t.get("name") or "").lower())
            sec_hours = round(sum(client_hours(t, shift_hours) for t in rows), 1)
            dir_hours += sec_hours
            dir_count += len(rows)
            value_col = 2 if projects_only else 3
            ws.cell(row, 1, label)
            ws.cell(row, value_col, len(rows) if projects_only else sec_hours)
            for col in range(1, last_col + 1):
                cell = ws.cell(row, col)
                cell.fill = HOURS_SEC_FILL
                cell.font = HOURS_INK
                cell.border = THIN
            ws.cell(row, value_col).fill = HOURS_SEC_SUM_FILL
            ws.cell(row, value_col).alignment = CENTER
            row += 1
            for task in rows:
                ws.cell(row, 1, str(task.get("name") or ""))
                if projects_only:
                    ws.cell(row, 2, client_status_label(task))
                else:
                    ws.cell(row, 2, _as_float(task.get("shifts")))
                    ws.cell(row, 3, client_hours(task, shift_hours))
                for col in range(1, last_col + 1):
                    cell = ws.cell(row, col)
                    cell.font = CALIBRI
                    cell.border = THIN
                ws.cell(row, 2).alignment = CENTER
                if not projects_only:
                    ws.cell(row, 3).alignment = CENTER
                row += 1
        write_dir_total(total_label, dir_hours, dir_count)
        wrote += 1
    ws.column_dimensions["A"].width = 72
    ws.column_dimensions["B"].width = 16 if projects_only else 12
    if not projects_only:
        ws.column_dimensions["C"].width = 12
    ws.freeze_panes = "A3"
    buf = BytesIO()
    try:
        wb.save(buf)
    finally:
        _close_wb(wb)
    return buf.getvalue()
