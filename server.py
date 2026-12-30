#!/usr/bin/env python3
"""Lisenbart studio portal — local/cloud HTTP app (stdlib only)."""
from __future__ import annotations

import base64
import os
import ipaddress
import json
import re
import secrets
import shutil
import threading
import tempfile
import time
from datetime import datetime, timezone
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, quote, unquote, urlparse

import auth_io
import board_env
import constructor_io
import cursor_identity_io
import deploy_io
import drive_io
import drive_sync
import excel_io
import mirror_io
import notice_io
import owner_auth_io
import owner_finance_io
import push_io
from system import client as sys_client
from system import crew as sys_crew
from system import employees as sys_employees
from system import finance as sys_finance
from system import work as sys_work

ROOT = Path(__file__).resolve().parent
PUBLIC = board_env.public_dir()
DATA = ROOT / "data"
DB_PATH = board_env.db_path()
SEED_PATH = DATA / "seed.json"
PORT = board_env.port()
BUILD = "2026-12-25-dm-prepaid"
LOCK = threading.Lock()


def _load_dotenv(path: Path = ROOT / ".env") -> None:
    """Load KEY=VALUE lines into os.environ if unset. Never logs values."""
    import os

    if not path.is_file():
        return
    try:
        for line in path.read_text(encoding="utf-8").splitlines():
            text = line.strip()
            if not text or text.startswith("#") or "=" not in text:
                continue
            key, _, val = text.partition("=")
            key = key.strip()
            if not key or key in os.environ:
                continue
            val = val.strip().strip("'").strip('"')
            os.environ[key] = val
    except OSError:
        return


_load_dotenv()
_FILES_LOCK = threading.Lock()
_INGEST_LOCK = threading.Lock()
_REV_COND = threading.Condition()
_MEM_REV = 0
_EVENT = 0
_PRESENCE: dict[str, dict] = {}
_PRESENCE_LOCK = threading.Lock()
PRESENCE_TTL = 25.0
_FILES_SYNCED = False
_PLAYABLES_SEEDED = False
_BRIEFS_SYNCED = False
EXCEL_WATCH_SEC = 45
_EXCEL_WATCH: dict = {"at": "", "added": 0, "parsed": 0, "error": "", "fromDrive": False}

# Name has no spaces. Hours sit at the end after a space, dash, or pipe:
#   NAME 0.3 shift   /   NAME- 0.3 SHFT   /   NAME - 0.3   /   NAME | 0.3 shifts
EMAIL_LINE = re.compile(
    r"((?:DD|DX|DS|DM)-[A-Za-z0-9._-]*[A-Za-z0-9._])"
    r"(?:\s*[|-]?\s+|\s*[|]\s*)"
    r"(\d+(?:[.,]\d+)?)"
    r"\s*(?:sh[if]*ts?)?\s*$",
    re.I,
)
EMAIL_DASHES = str.maketrans(
    {
        "\u2010": "-",
        "\u2011": "-",
        "\u2012": "-",
        "\u2013": "-",
        "\u2014": "-",
        "\u2212": "-",
        "\xa0": " ",
        "\u202f": " ",
    }
)


def utc_now() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def _clone(obj):
    return json.loads(json.dumps(obj, default=str))


def _spawn(fn, *args) -> None:
    threading.Thread(target=fn, args=args, daemon=True).start()


def _link_live_briefs(db: dict) -> bool:
    """Cache only. Drive scans happen in the watch thread, never under the board lock."""
    global _BRIEFS_SYNCED
    if _BRIEFS_SYNCED:
        return False
    try:
        n = drive_sync.apply_brief_packs(db, drive_sync.load_brief_packs())
    except Exception as e:
        print(f"[drive] attach briefs: {e}", flush=True)
        return False
    _BRIEFS_SYNCED = True
    return bool(n)


def _constructor_sync_task(db: dict, task: dict | None) -> None:
    """Walk one card through constructor fields before save (mirror, or live canary)."""
    if not board_env.constructor_writes() or not isinstance(task, dict):
        return
    try:
        constructor_io.sync_task(db, task)
    except Exception as exc:
        print(f"[constructor] sync_task: {exc}", flush=True)


def _constructor_sync_tasks(db: dict, tasks) -> None:
    for task in tasks or []:
        _constructor_sync_task(db, task)


def _constructor_sync_cabinet(db: dict, cabinet_id: str) -> None:
    """Resync every order in a cabinet after lines/directions change."""
    if not board_env.constructor_writes():
        return
    try:
        constructor_io.sync_cabinet_orders(db, cabinet_id)
    except Exception as exc:
        print(f"[constructor] sync_cabinet_orders: {exc}", flush=True)


def _empty_db() -> dict:
    try:
        db = json.loads(SEED_PATH.read_text(encoding="utf-8"))
        if isinstance(db, dict):
            return db
    except (OSError, json.JSONDecodeError) as e:
        print(f"[db] seed unreadable: {e}", flush=True)
    return {"meta": {"month": "2026-10", "rev": 0}, "tasks": [], "people": [], "events": []}


def _read_db_file() -> dict:
    bak = DB_PATH.with_suffix(".json.bak")
    for candidate in (DB_PATH, bak):
        try:
            if not candidate.exists():
                continue
            db = json.loads(candidate.read_text(encoding="utf-8"))
            if isinstance(db, dict):
                if candidate == bak and candidate != DB_PATH:
                    print(f"[db] restored from {candidate.name}", flush=True)
                return db
        except (OSError, json.JSONDecodeError) as e:
            print(f"[db] corrupt {candidate}: {e}", flush=True)
            if candidate == DB_PATH:
                try:
                    shutil.copyfile(DB_PATH, DB_PATH.with_suffix(".json.bad"))
                except OSError:
                    pass
    return _empty_db()


_SLOTOMANIA_MONEY_SYNCED = False


def load_db() -> dict:
    global _FILES_SYNCED, _PLAYABLES_SEEDED, _SLOTOMANIA_MONEY_SYNCED
    DATA.mkdir(exist_ok=True)
    if not DB_PATH.exists():
        db = _empty_db()
        notice_io.ensure(db)
        drive_sync.apply_meta(db)
        drive_io.attach_cached_packs(db)
        if mirror_io.ORIGIN_XLSX.exists():
            mirror_io.restore_buffer_xlsx()
            mirror_io.sync_from_files(db)
        ym = (db.get("meta") or {}).get("month") or "2026-10"
        if sys_work.XLSX_PATH.exists():
            try:
                sys_work.apply_to_db(db, sys_work.parse_workbook(sys_work.XLSX_PATH, ym), ym)
            except Exception as e:
                print(f"[playables] ingest: {e}", flush=True)
        _link_live_briefs(db)
        save_db(db, origin=True)
        _FILES_SYNCED = True
        _PLAYABLES_SEEDED = True
        return db
    db = _read_db_file()
    # Client SoT: SPECS + meta.clientCabinets must be loaded before Work/Finance.
    sys_client.load_cabinets(db)
    dirty = notice_io.ensure(db)
    if read_rev(db) < 1:
        dirty = True
    if drive_sync.apply_meta(db):
        dirty = True
    # Employees SoT heal: portal seats + crew + bank/FOP profiles
    if sys_employees.ensure_people(db):
        dirty = True
    if sys_employees.ensure_crew(db):
        dirty = True
    if sys_employees.apply_bank_card_fixes(db):
        dirty = True
    if sys_employees.ensure_fop_profiles(db):
        dirty = True
    ym = (db.get("meta") or {}).get("month") or "2026-10"
    # Seed Playables names once at process start. Never re-ingest on every
    # /api/tasks/update — that path used to clobber LP/DL status from the sheet.
    if not _PLAYABLES_SEEDED and sys_work.XLSX_PATH.exists():
        try:
            parsed = sys_work.parse_workbook(sys_work.XLSX_PATH, ym)
            stats = sys_work.apply_to_db(db, parsed, ym)
            if stats.get("added") or stats.get("updated"):
                dirty = True
        except Exception as e:
            print(f"[playables] ingest: {e}", flush=True)
        _PLAYABLES_SEEDED = True
    if sys_work.normalize_playable_seats(db):
        dirty = True
    if sys_work.attach_studio_buffers(db):
        dirty = True
    if excel_io.collapse_duplicate_tasks(db):
        dirty = True
    if sys_work.repair_task_lines(db):
        dirty = True
    if sys_work.repair_task_departments(db):
        dirty = True
    if sys_finance.ensure_dm_prepaid(db):
        dirty = True
    meta = db.setdefault("meta", {})
    before_bank = json.dumps(meta.get("playtikaBank") or {}, sort_keys=True)
    sys_finance.playtika.ensure(meta)
    if json.dumps(meta.get("playtikaBank") or {}, sort_keys=True) != before_bank:
        dirty = True
    if dirty:
        save_db(db)
    origin = mirror_io.ORIGIN_XLSX
    buf = excel_io.XLSX_PATH
    if not _FILES_SYNCED and origin.exists():
        _FILES_SYNCED = True
        if not buf.exists():
            mirror_io.restore_buffer_xlsx()
        drive_sync.apply_meta(db)
        save_db(db, origin=True)
    if drive_io.attach_cached_packs(db):
        save_db(db)
    if _link_live_briefs(db):
        save_db(db)
    # Once per process: pull Slotomania quote/invoice folders so Quote | Invoiced
    # columns light up even when ensure_crew had nothing else dirty.
    if not _SLOTOMANIA_MONEY_SYNCED:
        money_dirty = False
        try:
            if sys_client.sync_slotomania_quotes_from_drive(db, force=True):
                money_dirty = True
            if sys_client.sync_slotomania_invoices_from_drive(db, force=True):
                money_dirty = True
        except Exception as e:
            print(f"[slotomania] money sync: {e}", flush=True)
        _SLOTOMANIA_MONEY_SYNCED = True
        if money_dirty:
            save_db(db)
    return db


def peek_db() -> dict:
    """Read the board file. No Drive attach, no extra save — safe on the hot path."""
    if not _FILES_SYNCED or not DB_PATH.exists():
        return load_db()
    return _read_db_file()


def bump_rev(db: dict) -> int:
    meta = db.setdefault("meta", {})
    try:
        n = int(meta.get("rev") or 0)
    except (TypeError, ValueError):
        n = 0
    meta["rev"] = n + 1
    publish_rev(int(meta["rev"]))
    return int(meta["rev"])


def read_rev(db: dict) -> int:
    try:
        return int((db.get("meta") or {}).get("rev") or 0)
    except (TypeError, ValueError):
        return 0


def publish_rev(n: int) -> None:
    global _MEM_REV, _EVENT
    with _REV_COND:
        _MEM_REV = int(n)
        _EVENT += 1
        _REV_COND.notify_all()


def pulse_board() -> None:
    global _EVENT
    with _REV_COND:
        _EVENT += 1
        _REV_COND.notify_all()


def wait_for_newer(seen: int, timeout: float, seen_event: int | None = None) -> int:
    deadline = time.monotonic() + max(0.0, float(timeout))
    with _REV_COND:
        while _MEM_REV == seen and (seen_event is None or _EVENT == seen_event):
            left = deadline - time.monotonic()
            if left <= 0:
                return _MEM_REV
            _REV_COND.wait(timeout=left)
        return _MEM_REV


def _prune_presence(now: float | None = None) -> bool:
    now = time.monotonic() if now is None else now
    dropped = False
    for token, row in list(_PRESENCE.items()):
        if now - float(row.get("at") or 0) > PRESENCE_TTL:
            _PRESENCE.pop(token, None)
            dropped = True
    return dropped


def touch_presence(token: str, sess: dict | None, task_id: str) -> None:
    token = str(token or "")
    task_id = str(task_id or "").strip()
    if not token:
        return
    person_id = str((sess or {}).get("personId") or "")
    role = str((sess or {}).get("role") or "")
    name = role
    if person_id and DB_PATH.exists():
        try:
            db = _read_db_file()
        except Exception:
            db = {}
        person = next((p for p in (db.get("people") or []) if str(p.get("id") or "") == person_id), None)
        name = str((person or {}).get("name") or "") or role
    changed = False
    with _PRESENCE_LOCK:
        changed = _prune_presence()
        if not task_id:
            if token in _PRESENCE:
                _PRESENCE.pop(token, None)
                changed = True
        else:
            prev = _PRESENCE.get(token) or {}
            _PRESENCE[token] = {
                "taskId": task_id,
                "personId": person_id,
                "name": name,
                "role": role,
                "at": time.monotonic(),
            }
            if prev.get("taskId") != task_id or prev.get("personId") != person_id:
                changed = True
    if changed:
        pulse_board()


def drop_presence(token: str) -> None:
    touch_presence(token, None, "")


def presence_view(self_token: str = "") -> dict:
    now = time.monotonic()
    with _PRESENCE_LOCK:
        if _prune_presence(now):
            rows = dict(_PRESENCE)
            notify = True
        else:
            rows = dict(_PRESENCE)
            notify = False
    if notify:
        pulse_board()
    by_task: dict[str, list] = {}
    for token, row in rows.items():
        tid = str(row.get("taskId") or "")
        if not tid:
            continue
        by_task.setdefault(tid, []).append(
            {
                "personId": row.get("personId") or "",
                "name": row.get("name") or "",
                "role": row.get("role") or "",
                "self": token == self_token,
            }
        )
    return by_task


def _backup_board_bg(force: bool = False, stamp: bool | None = None) -> None:
    """Push db.json to Drive BOARD folder. Never hold LOCK."""
    try:
        out = drive_sync.push_board_backup(DB_PATH, force=force, stamp=stamp)
    except Exception as e:
        print(f"[drive] board backup: {e}", flush=True)
        return
    if not out or not out.get("ok") or out.get("skipped"):
        return
    try:
        with LOCK:
            live = _read_db_file()
            meta = live.setdefault("meta", {})
            meta["driveBoardBackup"] = out.get("folder") or meta.get("driveBoardBackup") or ""
            meta["driveBoardBackupAt"] = out.get("at") or drive_sync.utc_now()
            if out.get("latest"):
                meta["driveBoardBackupFile"] = (out.get("latest") or {}).get("url") or meta.get("driveBoardBackupFile") or ""
            save_db(live, backup=False)
    except Exception as e:
        print(f"[drive] board backup meta: {e}", flush=True)


def save_db(db: dict, origin: bool = False, *, backup: bool = True) -> None:
    meta = db.setdefault("meta", {})
    if origin:
        meta["bufferDirty"] = False
    elif meta.get("mode") == "mirror":
        meta["bufferDirty"] = True
    bump_rev(db)
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    blob = json.dumps(db, ensure_ascii=False, indent=2, default=str)
    tmp = DB_PATH.with_name(DB_PATH.name + ".tmp")
    tmp.write_text(blob, encoding="utf-8")
    if DB_PATH.exists():
        try:
            shutil.copyfile(DB_PATH, DB_PATH.with_suffix(".json.bak"))
        except OSError:
            pass
    tmp.replace(DB_PATH)
    # Disaster copy on Drive BOARD — throttled inside push_board_backup.
    if backup:
        _spawn(_backup_board_bg)


def hours_from_shift(shift: float) -> float:
    return round(shift * 9, 1)


BACKUP_DIR = Path.home() / "lg-board-backups"


def latest_backup() -> dict:
    if not BACKUP_DIR.is_dir():
        return {"ok": False, "dir": str(BACKUP_DIR), "latest": ""}
    names = sorted((p.name for p in BACKUP_DIR.iterdir() if p.is_dir()), reverse=True)
    latest = names[0] if names else ""
    return {"ok": bool(latest), "dir": str(BACKUP_DIR), "latest": latest}


def combat_status() -> dict:
    pdf = sys_finance.pdf_engine()
    pack = {
        "ok": True,
        "build": BUILD,
        "drive": drive_sync.connected(),
        "pdf": pdf,
        "excel": excel_io.XLSX_PATH.exists(),
        "calculator": sys_finance.CALC_PATH.exists(),
        "playableCalculator": sys_finance.PLAY_CALC_PATH.exists(),
        # SYSTEM module map (backend). Pipeline on the front is Work UI.
        "system": {
            "modules": ["client", "employees", "work", "finance"],
            "workUi": "pipeline",
            "clientCabinets": len(sys_client.visible_ids()),
            "clientBuiltin": list(sys_client.BUILTIN_IDS),
            "workDirs": sorted({sys_work.norm_dir(d) for d in ("mgx", "playables")}),
        },
        "backup": latest_backup(),
        "boardDriveBackup": {
            "folder": drive_sync.folder_url(drive_sync.board_backup_folder_id())
            if drive_sync.board_backup_folder_id()
            else "",
            "folderId": drive_sync.board_backup_folder_id(),
        },
        "excelWatch": dict(_EXCEL_WATCH),
        "push": push_io.ready(),
    }
    if board_env.mirror_on():
        pack["mirror"] = True
    if board_env.canary_on():
        pack["canary"] = True
    if board_env.published_on():
        pack["published"] = True
    pack["pinless"] = bool(board_env.pinless_on())
    # Published private app: Cursor sign-in already gated the request; seat click
    # is allowed after identity verify (not global pinless).
    pack["cursorOpen"] = bool(board_env.published_on())
    pack["constructorWrites"] = bool(board_env.constructor_writes())
    pack["ownerAuth"] = owner_auth_io.status()
    pack["phoneBoard"] = bool(board_env.phone_board())
    return pack


def _push_notice(notice) -> None:
    _spawn(push_io.fanout, _clone(notice))


notice_io.ON_EMIT = _push_notice


def parse_money(val):
    if val is None or val == "":
        return None
    n = float(str(val).replace(",", "."))
    if n < 0:
        raise ValueError("rate must be 0 or more")
    return n


def parse_tax(val):
    """Store tax as a fraction (0.06 = 6%). 6 also means 6%."""
    n = parse_money(val)
    if n is None:
        raise ValueError("tax must be a number, 0–100%")
    if n > 1:
        n = n / 100.0
    if n > 1:
        raise ValueError("tax must be 0–100%")
    return round(n, 6)


def sync_excel(db: dict, month: str | None = None, calculator: bool = False) -> dict:
    """Board → Excel. Status, hours, and seats on the card are written out; never read back."""
    ym = month or db.get("meta", {}).get("month") or "2026-10"
    excel_io.write_month(db, ym)
    try:
        sys_work.write_playables_month(db, ym)
    except Exception as e:
        print(f"[playables] write_month: {e}", flush=True)
    if calculator:
        try:
            fx = (db.get("meta") or {}).get("nbuRate")
            sys_finance.write_month(db, ym, nbu_rate=fx)
        except Exception as e:
            print(f"[finance] write_month: {e}", flush=True)
        try:
            fx = (db.get("meta") or {}).get("nbuRate")
            sys_finance.write_playable_month(db, ym, nbu_rate=fx)
        except Exception as e:
            print(f"[finance] playable calculator: {e}", flush=True)
        try:
            fx = (db.get("meta") or {}).get("nbuRate")
            sys_finance.write_slotomania_month(db, ym, nbu_rate=fx)
        except Exception as e:
            print(f"[finance] slotomania calculator: {e}", flush=True)
    try:
        if excel_io.XLSX_PATH.exists():
            mirror_io.ORIGIN_XLSX.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(excel_io.XLSX_PATH, mirror_io.ORIGIN_XLSX)
    except OSError as e:
        print(f"[excel] origin copy failed: {e}", flush=True)
    drive = {"ok": False, "skipped": True}
    try:
        drive = drive_sync.push_workbooks(excel=True, calculator=calculator)
    except drive_sync.DriveSyncError as e:
        print(f"[drive] workbook push failed: {e}", flush=True)
        drive = {"ok": False, "error": str(e)}
    meta = db.setdefault("meta", {})
    if drive.get("ok"):
        meta["drivePushedAt"] = drive_sync.utc_now()
        meta["mirrorSource"] = "SP_MGX_check.xlsx · SP_PLBL_check.xlsx · portal writes to Drive"
    return drive


def _sync_files_bg(ym: str | None, calculator: bool = False) -> None:
    """Excel/Drive after the board already saved. Never hold LOCK during xlsx or Drive."""
    try:
        with _FILES_LOCK:
            with LOCK:
                snapshot = _clone(_read_db_file())
            drive = sync_excel(snapshot, ym, calculator=calculator)
            _backup_board_bg(force=True, stamp=True)
            if not drive.get("ok"):
                return
            with LOCK:
                live = _read_db_file()
                meta = live.setdefault("meta", {})
                snap_meta = snapshot.get("meta") or {}
                if snap_meta.get("drivePushedAt"):
                    meta["drivePushedAt"] = snap_meta["drivePushedAt"]
                if snap_meta.get("mirrorSource"):
                    meta["mirrorSource"] = snap_meta["mirrorSource"]
                save_db(live, backup=False)
    except Exception as e:
        print(f"[excel] background: {e}", flush=True)


def _trash_then_excel(tasks: list, ym: str | None) -> None:
    with LOCK:
        db = _read_db_file()
    for task in tasks or []:
        try:
            out = drive_io.trash_live_pack(task, db)
            if out.get("skipped"):
                print(f"[drive] skip trash {task.get('name')}: {out.get('skipped')}", flush=True)
        except Exception as e:
            print(f"[drive] trash {task.get('name')}: {e}", flush=True)
    _sync_files_bg(ym, calculator=True)


def _month_title(ym: str) -> str:
    try:
        y, m = [int(x) for x in str(ym).split("-")]
        return datetime(y, m, 1).strftime("%B %Y")
    except Exception:
        return str(ym or "")


def _move_month_then_excel(snapshots: list, new_ym: str) -> None:
    olds: set[str] = set()
    try:
        with LOCK:
            db = _read_db_file()
        for snap in snapshots or []:
            olds.add(str(snap.get("month") or ""))
            live = next((t for t in db.get("tasks") or [] if t.get("id") == snap.get("id")), None)
            stub = dict(live or snap)
            stub["month"] = str(snap.get("month") or "")
            pack = {}
            try:
                pack = drive_io.move_live_pack_month(db, stub, new_ym)
            except Exception as e:
                print(f"[drive] move month {snap.get('name')}: {e}", flush=True)
                pack = {}
            have_folder = bool(pack.get("folderUrl") or (live or {}).get("folderUrl"))
            have_doc = bool(pack.get("docUrl") or (live or {}).get("docUrl"))
            if live is not None and not (have_folder and have_doc):
                dest = dict(live)
                dest["month"] = new_ym
                if pack.get("folderUrl"):
                    dest["folderUrl"] = pack["folderUrl"]
                if pack.get("docUrl"):
                    dest["docUrl"] = pack["docUrl"]
                try:
                    pack = drive_io.ensure_live_pack({"meta": db.get("meta") or {}}, dest, new_ym) or pack
                except Exception as e:
                    print(f"[drive] create after move {snap.get('name')}: {e}", flush=True)
            if pack and (pack.get("folderUrl") or pack.get("docUrl")):
                with LOCK:
                    now = load_db()
                    cur = next((t for t in now.get("tasks") or [] if t.get("id") == snap.get("id")), None)
                    if cur:
                        if pack.get("folderUrl"):
                            cur["folderUrl"] = pack["folderUrl"]
                        if pack.get("docUrl"):
                            cur["docUrl"] = pack["docUrl"]
                        save_db(now)
                    db = now
        for old in olds:
            if old and old != new_ym:
                _sync_files_bg(old, True)
        _sync_files_bg(new_ym, True)
    except Exception as e:
        print(f"[drive] move month batch: {e}", flush=True)


def _create_pack_then_excel(task_id: str, name: str, ym: str, line: str) -> None:
    try:
        with LOCK:
            db = load_db()
            live = next((t for t in db.get("tasks") or [] if t.get("id") == task_id), None)
            if not live:
                # Never invent a SuperPlay snap — missing clientId used to dump packs under SP.
                print(f"[drive] create pack aborted (task gone): {name}", flush=True)
                return
            snap = dict(live)
            snap["clientId"] = sys_client.of_task(snap)
            meta = dict(db.get("meta") or {})
            meta["month"] = ym
            sys_client.ensure_meta({"meta": meta})
        pack = drive_io.create_live_pack({"meta": meta}, name, ym, line, task=snap)
        with LOCK:
            db = load_db()
            task = next((t for t in db.get("tasks") or [] if t.get("id") == task_id), None)
            if task:
                if sys_client.is_slotomania(task):
                    task["line"] = "SL"
                    root = "Slotomania"
                    shown = drive_io.month_folder_name(ym)
                elif sys_client.is_playtika(task):
                    derived = sys_client.playtika_line(task.get("line") or line or "SGH")
                    task["line"] = derived
                    root = "PLAYTIKA"
                    shown = derived
                else:
                    derived = sys_work.line_from_name(name)
                    if derived:
                        task["line"] = derived
                    shown = derived or line
                    root = "Playable" if sys_work.is_playables(task) else "Projects"
                task["folderUrl"] = pack.get("folderUrl") or task.get("folderUrl") or ""
                task["docUrl"] = pack.get("docUrl") or task.get("docUrl") or ""
                if pack.get("folderUrl"):
                    linked = not bool(pack.get("created"))
                    note = (
                        f"Linked existing Drive pack in {root}/{shown}"
                        if linked
                        else f"Drive folder + brief Doc in {root}/{shown}"
                    )
                    task.setdefault("activity", []).append({"at": utc_now(), "text": note})
                save_db(db)
    except Exception as e:
        print(f"[drive] create pack {name}: {e}", flush=True)
    _sync_files_bg(ym, calculator=True)


def _rename_then_excel(old_name: str, task: dict, ym: str | None, brief: bool, money: bool) -> None:
    live_task = task
    if old_name:
        stub = dict(task)
        stub["name"] = old_name
        stub["line"] = drive_io.line_from_name(old_name)
        try:
            with LOCK:
                db = _read_db_file()
            drive_io.rename_live_pack(db, stub, str(task.get("name") or ""))
        except Exception as e:
            print(f"[drive] rename {old_name}: {e}", flush=True)
        try:
            with LOCK:
                db = _read_db_file()
            with _FILES_LOCK:
                month = str(ym or (db.get("meta") or {}).get("month") or "2026-10")
                excel_io.rewrite_existing_name(db, month, old_name, task)
                sys_work.rewrite_existing_name(db, month, old_name, task)
        except Exception as e:
            print(f"[excel] rename {old_name}: {e}", flush=True)
    if brief:
        try:
            with LOCK:
                db = _read_db_file()
            live_task = next(
                (t for t in db.get("tasks") or [] if t.get("id") == task.get("id")),
                task,
            )
            drive_io.sync_task_brief(db, live_task)
            with LOCK:
                now = load_db()
                cur = next((t for t in now.get("tasks") or [] if t.get("id") == live_task.get("id")), None)
                if cur:
                    if live_task.get("folderUrl"):
                        cur["folderUrl"] = live_task["folderUrl"]
                    if live_task.get("docUrl"):
                        cur["docUrl"] = live_task["docUrl"]
                    save_db(now)
        except Exception as e:
            print(f"[drive] brief {task.get('name')}: {e}", flush=True)
    _sync_files_bg(ym, calculator=money)


def _month_task_sig(db: dict, ym: str) -> tuple:
    rows = []
    for task in db.get("tasks") or []:
        if (task.get("month") or ym) != ym:
            continue
        try:
            shifts = round(float(task.get("shifts") or 0), 3)
        except (TypeError, ValueError):
            shifts = 0.0
        try:
            hours = round(float(task.get("hours") or 0), 3)
        except (TypeError, ValueError):
            hours = 0.0
        rows.append(
            (
                str(task.get("name") or "").strip(),
                str(task.get("line") or ""),
                shifts,
                hours,
                str(task.get("deadline") or ""),
                str(task.get("assigneeId") or ""),
            )
        )
    return tuple(sorted(rows))


def _excel_parse_stats(ym: str) -> dict:
    parsed = excel_io.parse_workbook(excel_io.XLSX_PATH, ym) if excel_io.XLSX_PATH.exists() else {}
    rows = parsed.get("rows") or []
    return {
        "sheet": parsed.get("sheet") or "",
        "parsed": len(rows),
        "lastNames": [str(r.get("name") or "") for r in rows[-5:]],
    }


def _newest_xlsx() -> Path:
    origin = mirror_io.ORIGIN_XLSX
    buf = excel_io.XLSX_PATH
    if origin.exists() and buf.exists():
        if origin.stat().st_mtime > buf.stat().st_mtime + 0.2 or origin.stat().st_size > buf.stat().st_size:
            return origin
        return buf
    if origin.exists():
        return origin
    return buf


def _copy_newest_xlsx() -> Path:
    path = _newest_xlsx()
    if path.exists() and path != excel_io.XLSX_PATH:
        try:
            shutil.copyfile(path, excel_io.XLSX_PATH)
        except OSError as e:
            print(f"[excel] buffer copy: {e}", flush=True)
    return excel_io.XLSX_PATH if excel_io.XLSX_PATH.exists() else path


def _parse_months(path: Path, months: list[str]) -> dict[str, dict]:
    out: dict[str, dict] = {}
    exists = path.exists()
    for ym in months:
        out[ym] = excel_io.parse_workbook(path, ym) if exists else {"people": [], "rows": [], "sheet": None}
    return out


def _refresh_playables(db: dict, months: list[str] | None = None) -> dict:
    empty = {"added": 0, "updated": 0, "matched": 0}
    if not sys_work.XLSX_PATH.exists():
        return empty
    ym = str((db.get("meta") or {}).get("month") or "2026-10")
    out = dict(empty)
    for month in list(dict.fromkeys(months or [ym])):
        parsed = sys_work.parse_workbook(sys_work.XLSX_PATH, month)
        if not (parsed or {}).get("sheet"):
            continue
        stats = sys_work.apply_to_db(db, parsed, month)
        out["added"] += int(stats.get("added") or 0)
        out["updated"] += int(stats.get("updated") or 0)
        out["matched"] += int(stats.get("matched") or 0)
        if stats.get("sheet"):
            out["sheet"] = stats.get("sheet")
    return out


def _ingest_stats(db: dict, ym: str, parsed: dict, before: set[str], before_sig: tuple) -> dict:
    rows = parsed.get("rows") or []
    parsed_names = {str(r.get("name") or "").strip() for r in rows if r.get("name")}
    fresh = [t for t in (db.get("tasks") or []) if str(t.get("name") or "").strip() not in before]
    need_folders = [
        t
        for t in (db.get("tasks") or [])
        if (t.get("month") or ym) == ym
        and str(t.get("name") or "").strip()
        and not str(t.get("folderUrl") or "").strip()
    ]
    board_names = {
        str(t.get("name") or "").strip()
        for t in (db.get("tasks") or [])
        if (t.get("month") or ym) == ym and str(t.get("name") or "").strip()
    }
    missing = sorted(n for n in parsed_names if n not in board_names)
    return {
        "sheet": parsed.get("sheet") or "",
        "parsed": len(rows),
        "lastNames": [str(r.get("name") or "") for r in rows[-5:]],
        "added": len(fresh),
        "updated": len(board_names),
        "matched": len(parsed_names & board_names),
        "board": len(board_names),
        "changed": bool(fresh) or before_sig != _month_task_sig(db, ym) or bool(missing),
        "fresh": [str(t.get("name") or "") for t in fresh],
        "missing": missing,
        "needFolders": [str(t.get("name") or "") for t in need_folders],
        "needSpecs": [
            {
                "id": t.get("id"),
                "name": str(t.get("name") or "").strip(),
                "line": t.get("line") or "",
                "clientId": sys_client.of_task(t),
                "department": t.get("department") or "",
                "month": t.get("month") or ym,
            }
            for t in need_folders
        ],
    }


def apply_excel_file(db: dict, ym: str, parsed: dict | None = None) -> dict:
    """Disk SP_MGX_check.xlsx → cards. No Drive calls. Parse first, then call this under LOCK."""
    before = {str(t.get("name") or "").strip() for t in db.get("tasks") or []}
    before_sig = _month_task_sig(db, ym)
    if parsed is None:
        parsed = excel_io.parse_workbook(_copy_newest_xlsx(), ym) if _newest_xlsx().exists() or excel_io.XLSX_PATH.exists() else {}
    excel_io.apply_to_db(db, parsed, ym)
    drive_sync.apply_meta(db)
    return _ingest_stats(db, ym, parsed, before, before_sig)


def fill_missing_packs(specs: list[dict], ym: str) -> dict:
    """Create October DD/DX/DS folders outside the board lock."""
    if not specs:
        return {"ok": True, "created": 0, "errors": []}
    with LOCK:
        db = load_db()
        meta_db = {"meta": dict(db.get("meta") or {})}
        by_id = {t.get("id"): t for t in db.get("tasks") or []}
    created = 0
    errors = []
    attached = []
    for spec in specs:
        name = str(spec.get("name") or "").strip()
        if not name:
            continue
        try:
            live = by_id.get(spec.get("id"))
            if live is None:
                # Spec without a live card must still carry clientId — otherwise packs fall into SuperPlay.
                cid = sys_client.resolve_client_id(
                    spec.get("clientId") or "",
                    line=spec.get("line") or "",
                    name=name,
                )
                live = {
                    "id": spec.get("id"),
                    "name": name,
                    "line": spec.get("line") or "",
                    "month": str(spec.get("month") or ym),
                    "clientId": cid,
                    "department": spec.get("department")
                    or (
                        "Playables"
                        if cid == sys_client.SLOTOMANIA
                        else "MGX"
                        if cid == sys_client.PLAYTIKA
                        else sys_work.DEPT[sys_work.of_name(name)]
                    ),
                }
            else:
                live = dict(live)
                live["clientId"] = sys_client.of_task(live)
            pack = drive_io.create_live_pack(
                meta_db,
                name,
                str(spec.get("month") or ym),
                live.get("line") or spec.get("line") or "DD",
                task=live,
            )
            attached.append((spec.get("id"), pack))
            created += 1
        except drive_io.DriveError as e:
            errors.append({"name": name, "error": str(e)})
            print(f"[excel] folder {name}: {e}", flush=True)
    n = 0
    with LOCK:
        db = load_db()
        by_id = {t.get("id"): t for t in db.get("tasks") or []}
        for tid, pack in attached:
            task = by_id.get(tid)
            if not task or not pack:
                continue
            missing = not (task.get("folderUrl") and task.get("docUrl"))
            # Never run SuperPlay line_from_name over Playtika / Slotomania — Monday ids
            # become "DD", then playtika_line("DD") folds a JPT card into SGH.
            if sys_client.is_slotomania(task):
                task["line"] = "SL"
            elif sys_client.is_playtika(task):
                task["line"] = sys_client.playtika_line(
                    task.get("line")
                    or sys_client.playtika_line_from_name(str(task.get("name") or ""))
                    or "SGH"
                )
            else:
                derived = drive_io.line_from_name(str(task.get("name") or pack.get("name") or ""))
                if derived:
                    task["line"] = derived
            task["folderUrl"] = pack.get("folderUrl") or task.get("folderUrl") or ""
            task["docUrl"] = pack.get("docUrl") or ""
            drive_io.apply_work_folder(task)
            if missing:
                if sys_client.is_slotomania(task):
                    root = "Slotomania"
                    shown = drive_io.month_folder_name(str(task.get("month") or ym))
                elif sys_client.is_playtika(task):
                    shown = task.get("line") or "SGH"
                    root = "PLAYTIKA"
                else:
                    root = "Playable" if sys_work.is_playables(task) else "Projects"
                    shown = task.get("line") or "DD"
                task.setdefault("activity", []).append(
                    {
                        "at": utc_now(),
                        "text": f"Drive folder + brief Doc in {root}/{shown}",
                    }
                )
                notice_io.on_landed(db, task, "")
            n += 1
        if n:
            save_db(db, origin=True)
    return {"ok": not errors, "created": created, "linked": 0, "ready": n if attached else 0, "errors": errors}


def run_excel_ingest(*, download: bool = False, force: bool = False, create_packs: bool = True) -> dict:
    """Drive Excel (optional) → board cards, then folders. Drive I/O and openpyxl never hold LOCK."""
    global _EXCEL_WATCH
    if not _INGEST_LOCK.acquire(blocking=False):
        return {"busy": True, "added": 0, "changed": False, "fresh": [], "drive": {"ok": True, "created": 0, "errors": []}}
    try:
        from_drive = False
        dl_error = ""
        if download and drive_sync.connected():
            try:
                pulled = drive_sync.download_excel_if_changed(force=force)
                from_drive = bool(pulled.get("changed"))
            except Exception as e:
                dl_error = str(e)[:240]
                print(f"[excel] download: {e}", flush=True)
            try:
                play = drive_sync.download_playable_excel()
                if play.get("downloaded"):
                    from_drive = True
            except Exception as e:
                print(f"[playables] download: {e}", flush=True)
        with LOCK:
            ym = str(load_db().get("meta", {}).get("month") or "2026-10")
        use = _copy_newest_xlsx()
        months = list(dict.fromkeys([*mirror_io.MIRROR_MONTHS, ym]))
        parsed_months = _parse_months(use, months)
        readable = any((p or {}).get("sheet") for p in parsed_months.values())
        if use.exists() and not readable:
            dl_error = dl_error or "Excel unreadable"
        with LOCK:
            db = load_db()
            ym = str(db.get("meta", {}).get("month") or ym)
            before = {str(t.get("name") or "").strip() for t in db.get("tasks") or []}
            before_sig = _month_task_sig(db, ym)
            if readable:
                for month, parsed in parsed_months.items():
                    if (parsed or {}).get("sheet"):
                        excel_io.apply_to_db(db, parsed, month)
                drive_sync.apply_meta(db)
            play_stats = _refresh_playables(db, months)
            stats = _ingest_stats(db, ym, parsed_months.get(ym) or {}, before, before_sig)
            specs = list(stats.pop("needSpecs") or [])
            src = "Drive" if from_drive else "file"
            watch = {
                "at": utc_now(),
                "added": int(stats.get("added") or 0),
                "parsed": int(stats.get("parsed") or 0),
                "matched": int(stats.get("matched") or 0),
                "board": int(stats.get("board") or 0),
                "error": dl_error,
                "fromDrive": from_drive,
                "fresh": list(stats.get("fresh") or [])[:8],
                "missing": list(stats.get("missing") or [])[:8],
                "lastNames": list(stats.get("lastNames") or [])[-3:],
                "sheet": stats.get("sheet") or "",
            }
            db.setdefault("meta", {})["excelWatch"] = watch
            persist = bool(stats.get("added") or stats.get("changed") or from_drive or play_stats.get("matched"))
            if persist:
                if stats.get("added") or stats.get("changed"):
                    db.setdefault("events", []).insert(
                        0,
                        {
                            "at": utc_now(),
                            "text": f"Excel pull {ym} from {src}: {stats.get('added') or 0} new · {stats.get('parsed') or 0} rows",
                        },
                    )
                save_db(db, origin=True)
        packs = {"ok": True, "created": 0, "errors": []}
        if create_packs and specs and drive_sync.connected():
            packs = fill_missing_packs(specs, ym)
        stats["fromDrive"] = from_drive
        stats["unchanged"] = not from_drive and not stats.get("added") and not stats.get("changed")
        stats["drive"] = packs
        stats["error"] = dl_error
        folder_err = ""
        if packs.get("errors"):
            folder_err = str((packs["errors"][0] or {}).get("error") or packs["errors"][0])
        _EXCEL_WATCH = {
            "at": utc_now(),
            "added": int(stats.get("added") or 0),
            "parsed": int(stats.get("parsed") or 0),
            "matched": int(stats.get("matched") or 0),
            "board": int(stats.get("board") or 0),
            "error": dl_error or folder_err,
            "fromDrive": from_drive,
            "unchanged": bool(stats.get("unchanged")),
            "fresh": list(stats.get("fresh") or [])[:8],
            "missing": list(stats.get("missing") or [])[:8],
            "lastNames": list(stats.get("lastNames") or [])[-3:],
            "folders": int(packs.get("created") or 0),
            "sheet": stats.get("sheet") or "",
        }
        if packs.get("created") or folder_err:
            with LOCK:
                db = load_db()
                db.setdefault("meta", {})["excelWatch"] = dict(_EXCEL_WATCH)
                save_db(db, origin=True)
        if stats.get("added") or packs.get("created"):
            print(
                f"[excel] +{stats.get('added') or 0} cards · {packs.get('created') or 0} folders "
                f"{', '.join(stats.get('fresh') or stats.get('needFolders') or [])}",
                flush=True,
            )
        return stats
    except Exception as e:
        _EXCEL_WATCH = {
            "at": utc_now(),
            "added": 0,
            "parsed": 0,
            "error": str(e)[:240],
            "fromDrive": False,
        }
        print(f"[excel] ingest: {e}", flush=True)
        return {"error": str(e), "added": 0, "changed": False, "fresh": [], "drive": {"ok": False, "created": 0, "errors": [str(e)]}}
    finally:
        _INGEST_LOCK.release()


def _refresh_briefs_off_lock() -> None:
    if not drive_sync.connected():
        return
    with LOCK:
        db = load_db()
        need = drive_sync.missing_brief_keys(db)
    if not need:
        return
    n = drive_sync.attach_missing_briefs(db)
    if not n:
        return
    with LOCK:
        live = load_db()
        extra = drive_sync.apply_brief_packs(live)
        if extra:
            save_db(live)


def watch_live_excel() -> dict:
    out = run_excel_ingest(download=True, force=True, create_packs=True)
    try:
        _refresh_briefs_off_lock()
    except Exception as e:
        print(f"[excel] briefs: {e}", flush=True)
    return out


def start_excel_watch() -> None:
    print("[excel] watch off — board is the source of truth, not the xlsx", flush=True)


def next_pay_order(db: dict) -> int:
    vals = []
    for person in db.get("people") or []:
        try:
            vals.append(int(person.get("payOrder") or 0))
        except (TypeError, ValueError):
            vals.append(0)
    return max(vals, default=0) + 1


JOB_TITLES = {
    "designer": "Motion design",
    "teamlead": "Team Lead",
    "manager": "Line Producer",
    "art_director": "Art Director",
    "programmer": "Programmer",
}
CREW_JOBS = {"designer", "teamlead"}


def apply_person_job(db: dict, person: dict, job: str, *, check_last: bool = True) -> str | None:
    """MD ↔ TL only. Identity, Excel column, and $15 rate stay. Keep one Team Lead."""
    nxt = str(job or "").strip()
    if nxt not in CREW_JOBS:
        return "only Motion design and Team Lead can switch"
    if person.get("role") not in CREW_JOBS:
        return "only Motion design and Team Lead can switch"
    if person.get("role") == nxt:
        return None
    if (
        check_last
        and person.get("role") == "teamlead"
        and nxt == "designer"
    ):
        leads = sum(
            1
            for p in db.get("people") or []
            if p.get("role") == "teamlead" and p.get("id") != person.get("id")
        )
        if leads < 1:
            return "keep at least one Team Lead"
    person["role"] = nxt
    if nxt in JOB_TITLES:
        person["jobTitle"] = JOB_TITLES[nxt]
    return None

OPS_ROLES = {"manager", "finance"}


def _hours_num(raw, *, empty: float = 0.0) -> float:
    """Parse hours. Keep literal 0 — `0 or \"\"` used to become float(\"\") → 400."""
    if raw is None:
        return empty
    if isinstance(raw, (int, float)) and not isinstance(raw, bool):
        return float(raw)
    text = str(raw).strip().replace(",", ".")
    if not text:
        return empty
    return float(text)


# Work SoT status maps (MGX / Playtika / Playables) — no parallel copies on server.
MGX_OPS_STATUSES = set(sys_work.MGX_OPS_STATUSES)
PLAYTIKA_OPS_STATUSES = set(sys_work.PLAYTIKA_OPS_STATUSES)
STATUS_BY_ROLE = sys_work.MGX_STATUS_BY_ROLE


def task_link_url(task: dict | None) -> str:
    task = task or {}
    keys = ("resultUrl", "htmlUrl", "storyboardUrl") if sys_work.is_playables(task) else ("resultUrl",)
    for key in keys:
        raw = str(task.get(key) or "").strip()
        if raw:
            return raw
    return ""


def monday_reply(task: dict) -> str:
    link = task_link_url(task)
    return f"check it please\n{link}" if link else "check it please"


def dropped_names(db: dict) -> list[str]:
    names = db.setdefault("droppedNames", [])
    if not isinstance(names, list):
        names = []
        db["droppedNames"] = names
    return names


def remember_dropped(db: dict, tasks: list[dict]) -> None:
    gone = {str((task or {}).get("id") or "") for task in tasks or []}
    keep = {
        str(t.get("name") or "").strip()
        for t in db.get("tasks") or []
        if str(t.get("id") or "") not in gone and str(t.get("name") or "").strip()
    }
    keep_keys = {excel_io._id_key(n) for n in keep if excel_io._id_key(n)}
    have = {str(n).strip() for n in dropped_names(db) if n}
    names = dropped_names(db)
    for task in tasks:
        n = str((task or {}).get("name") or "").strip()
        key = excel_io._id_key(n)
        if n and n not in have and n not in keep and not (key and key in keep_keys):
            names.append(n)
            have.add(n)


def undrop_name(db: dict, name: str) -> None:
    key = str(name or "").strip()
    if not key:
        return
    names = dropped_names(db)
    db["droppedNames"] = [n for n in names if str(n).strip() != key]


COMMENT_ROLES = {"manager", "finance", "teamlead"}
# Seated crew can @-ping a seat without bouncing client-note status.
PING_ROLES = COMMENT_ROLES | {"designer", "art_director", "programmer"}


def playable_mention_ids(task: dict, raw_to, actor_id: str = "") -> list[str]:
    """One filter for @ pings on Playables: seated crew only, no self."""
    if not sys_work.is_playables(task):
        return []
    seated = set(sys_work.playable_crew_ids(task))
    actor = str(actor_id or "").strip()
    out: list[str] = []
    seen: set[str] = set()
    for raw in raw_to if isinstance(raw_to, list) else []:
        pid = str(raw or "").strip()
        if not pid or pid in seen or pid not in seated or pid == actor:
            continue
        seen.add(pid)
        out.append(pid)
    return out
COMMENT_FILES = DATA / "comments"
URL_IN_TEXT = re.compile(r"https?://[^\s<>\"')\]]+", re.I)
IMAGE_URL = re.compile(r"\.(?:png|jpe?g|gif|webp|bmp)(?:\?|$)", re.I)
COMMENT_TASK_ID = re.compile(r"^[A-Za-z0-9_-]+$")
COMMENT_FILE_NAME = re.compile(
    r"^(?:c-\d+-\d+|v-\d+|[A-Z0-9]+(?:-[A-Z0-9]+)*(?:_\d{2})?)\.(png|jpg|jpeg|gif|webp)$",
    re.I,
)
PROJECT_ROOT = re.compile(r"^([A-Z]{2}-[A-Z0-9]+-\d+(?:-\d+)?)", re.I)
IMAGE_EXT = {
    "image/png": "png",
    "image/jpeg": "jpg",
    "image/jpg": "jpg",
    "image/gif": "gif",
    "image/webp": "webp",
    "image/bmp": "bmp",
}
IMAGE_NAME_MIME = {
    ".png": "image/png",
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".gif": "image/gif",
    ".webp": "image/webp",
    ".bmp": "image/bmp",
}
MAX_SHOT_BYTES = 6 * 1024 * 1024
MAX_COMMENT_FILE_BYTES = 8 * 1024 * 1024
MAX_SHOTS = 8
MAX_VIDEO_BYTES = 500 * 1024 * 1024
MAX_CARD_VIDEOS = 8
MAX_POSTER_BYTES = 1 * 1024 * 1024
VIDEO_MIME = {
    "video/mp4": "mp4",
    "video/quicktime": "mov",
    "video/webm": "webm",
    "video/x-m4v": "m4v",
    "video/mpeg": "mpg",
}
DOC_MIME = {
    "application/pdf": "pdf",
    "application/msword": "doc",
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document": "docx",
    "application/vnd.ms-excel": "xls",
    "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet": "xlsx",
    "application/vnd.ms-powerpoint": "ppt",
    "application/vnd.openxmlformats-officedocument.presentationml.presentation": "pptx",
    "application/zip": "zip",
    "text/plain": "txt",
    "text/csv": "csv",
    "application/rtf": "rtf",
    "application/vnd.oasis.opendocument.text": "odt",
}
VIDEO_NAME_SAFE = re.compile(r"[^A-Za-z0-9._-]+")
_VIDEO_PENDING: dict[str, dict] = {}
_VIDEO_PENDING_LOCK = threading.Lock()


def comment_attachments(text: str, extra: list | None = None) -> list[dict]:
    urls: list[str] = []
    seen: set[str] = set()
    extra_urls = []
    for item in extra or []:
        if isinstance(item, str):
            extra_urls.append(item)
        elif isinstance(item, dict) and item.get("url") and not item.get("data"):
            extra_urls.append(str(item.get("url") or ""))
    for raw in list(URL_IN_TEXT.findall(text or "")) + extra_urls:
        url = raw.strip().rstrip(".,);]")
        if not url or url in seen:
            continue
        seen.add(url)
        kind = "image" if (IMAGE_URL.search(url) or url.startswith("data:image") or "/file/d/" in url or "/thumbnail?" in url) else "link"
        urls.append({"url": url, "kind": kind})
    return urls


def decode_data_blob(item: dict) -> tuple[str, str, bytes] | None:
    """Any attached file from the comment composer (image, pdf, pptx…)."""
    item = item or {}
    raw = str(item.get("data") or "").strip()
    if not raw:
        return None
    mime = str(item.get("mime") or "").split(";")[0].strip().lower()
    name = str(item.get("name") or "").strip()
    if raw.startswith("data:") and "," in raw:
        header, raw = raw.split(",", 1)
        if ":" in header and not mime:
            mime = header.split(":", 1)[1].split(";")[0].strip().lower()
    try:
        blob = base64.b64decode(raw, validate=False)
    except Exception:
        return None
    if not blob or len(blob) > MAX_COMMENT_FILE_BYTES:
        return None
    if not name:
        ext = IMAGE_EXT.get(mime) or DOC_MIME.get(mime) or VIDEO_MIME.get(mime) or "bin"
        name = f"file.{ext}"
    return name, mime or "application/octet-stream", blob


def decode_data_image(item: dict) -> tuple[str, bytes] | None:
    mime = str((item or {}).get("mime") or "").split(";")[0].strip().lower()
    raw = str((item or {}).get("data") or "").strip()
    if not raw:
        return None
    if raw.startswith("data:") and "," in raw:
        header, raw = raw.split(",", 1)
        if "image/" in header and not mime:
            mime = header.split(";")[0].replace("data:", "").strip().lower()
    if mime not in IMAGE_EXT:
        return None
    try:
        blob = base64.b64decode(raw, validate=False)
    except Exception:
        return None
    if not blob or len(blob) > MAX_SHOT_BYTES:
        return None
    return mime, blob


def project_root(task: dict | None) -> str:
    m = PROJECT_ROOT.match(str((task or {}).get("name") or "").strip())
    raw = (m.group(1) if m else str((task or {}).get("id") or "shot")).upper()
    return re.sub(r"[^A-Z0-9-]", "", raw) or "SHOT"


def is_local_shot_url(url: str) -> bool:
    u = str(url or "")
    return "/api/comment-file" in u or u.startswith("/comments/")


def comment_file_url(tid: str, name: str) -> str:
    return f"/comments/{tid}/{name}"


def is_shot_att(att: dict | None) -> bool:
    url = str((att or {}).get("url") or "")
    return (att or {}).get("kind") == "image" or url.startswith("data:image") or is_local_shot_url(url)


def count_shots(task: dict | None) -> int:
    n = 0
    for row in (task or {}).get("comments") or []:
        for att in row.get("attachments") or []:
            if is_shot_att(att):
                n += 1
    return n


def shot_filename(root: str, index: int, ext: str, total: int) -> str:
    ext = (ext or "png").lower().replace("jpeg", "jpg")
    if total <= 1:
        return f"{root}.{ext}"
    return f"{root}_{index:02d}.{ext}"


def ext_from_url(url: str) -> str:
    m = re.search(r"\.(png|jpe?g|gif|webp)(?:\?|$)", str(url or ""), re.I)
    if m:
        return m.group(1).lower().replace("jpeg", "jpg")
    return "png"


def relabel_first_shot(task: dict, root: str) -> None:
    """If the card had one unnamed/root.png shot, it becomes root_01 when a second arrives."""
    found = None
    for row in task.get("comments") or []:
        for att in row.get("attachments") or []:
            if is_shot_att(att):
                found = att
                break
        if found:
            break
    if not found:
        return
    old_name = str(found.get("name") or "")
    if re.search(r"_\d{2}\.[A-Za-z]+$", old_name):
        return
    ext = ext_from_url(old_name or found.get("url") or "")
    new_name = f"{root}_01.{ext}"
    url = str(found.get("url") or "")
    if is_local_shot_url(url) and old_name:
        tid = str(task.get("id") or "")
        src = COMMENT_FILES / tid / old_name
        dest = COMMENT_FILES / tid / new_name
        if src.is_file() and src.resolve() != dest.resolve():
            dest.write_bytes(src.read_bytes())
            try:
                src.unlink()
            except OSError:
                pass
        found["url"] = comment_file_url(tid, new_name)
    found["name"] = new_name


def store_comment_images(task: dict, items: list | None, *, start: int, total: int) -> list[dict]:
    out: list[dict] = []
    tid = str((task or {}).get("id") or "")
    if not COMMENT_TASK_ID.match(tid):
        return out
    folder = COMMENT_FILES / tid
    root = project_root(task)
    n = 0
    for item in items or []:
        if n >= MAX_SHOTS:
            break
        if not isinstance(item, dict) or not item.get("data"):
            continue
        decoded = decode_data_image(item)
        if not decoded:
            continue
        mime, blob = decoded
        folder.mkdir(parents=True, exist_ok=True)
        index = start + n + 1
        name = shot_filename(root, index, IMAGE_EXT[mime], total)
        (folder / name).write_bytes(blob)
        out.append({"url": comment_file_url(tid, name), "kind": "image", "name": name})
        n += 1
    return out


def append_comment_files(task: dict, comment: dict, extra: list | None) -> str | None:
    """Add files to a note that is already on the card. Returns an error, or None."""
    incoming = [item for item in (extra or []) if isinstance(item, dict) and item.get("data")]
    if not incoming:
        return None
    have = [att for att in (comment.get("attachments") or []) if isinstance(att, dict)]
    if len(have) + len(incoming) > MAX_SHOTS:
        return "up to 8 files on one note"
    existing = count_shots(task)
    total = existing + len(incoming)
    root = project_root(task)
    if existing == 1 and total > 1:
        relabel_first_shot(task, root)
        existing = count_shots(task)
    stored = store_comment_images(task, incoming, start=existing, total=total)
    added = list(stored)
    for item in incoming:
        if decode_data_image(item):
            continue
        blob = decode_data_blob(item)
        if not blob:
            continue
        name, mime, _data = blob
        added.append({"kind": "file", "name": name, "mime": mime, "data": item.get("data")})
    if not added:
        return "could not read those files"
    comment["attachments"] = have + added
    return None


def make_comment(
    db: dict,
    *,
    actor_id: str,
    body: str,
    source: str = "manual",
    monday_id: str = "",
    extra: list | None = None,
    task: dict | None = None,
) -> dict | str:
    text = str(body or "").strip()
    attachments = comment_attachments(text, extra)
    new_files = sum(1 for item in extra or [] if isinstance(item, dict) and item.get("data"))
    url_shots = [a for a in attachments if is_shot_att(a)]
    existing = count_shots(task)
    total = existing + len(url_shots) + min(new_files, MAX_SHOTS)
    root = project_root(task)
    if existing == 1 and total > 1 and task is not None:
        relabel_first_shot(task, root)
        existing = count_shots(task)
    for i, att in enumerate(url_shots):
        att["name"] = shot_filename(root, existing + i + 1, ext_from_url(att.get("url") or ""), total)
    seq = int((db.get("meta") or {}).get("commentSeq") or 0) + 1
    comment_id = f"c-{seq}"
    stored = store_comment_images(
        task or {},
        extra,
        start=existing + len(url_shots),
        total=total,
    )
    attachments.extend(stored)
    extra_files = 0
    for item in extra or []:
        if not isinstance(item, dict) or not item.get("data"):
            continue
        if decode_data_image(item):
            continue
        blob = decode_data_blob(item)
        if not blob:
            continue
        name, mime, data = blob
        attachments.append({"kind": "file", "name": name, "mime": mime, "data": item.get("data")})
        extra_files += 1
    if new_files and not stored and not extra_files:
        return "could not read those screenshots"
    if not text and not attachments:
        return "paste client text or a screenshot"
    src = source if source in {"manual", "monday", "ping"} else "manual"
    db.setdefault("meta", {})["commentSeq"] = seq
    person = next((p for p in db.get("people") or [] if p.get("id") == actor_id), None)
    return {
        "id": comment_id,
        "at": utc_now(),
        "authorId": actor_id or "",
        "authorName": (person or {}).get("name") or "",
        "body": text,
        "attachments": attachments,
        "source": src,
        "mondayId": str(monday_id or ""),
    }


def next_comment_index(task: dict | None) -> int:
    rows = [row for row in ((task or {}).get("comments") or []) if isinstance(row, dict)]
    numbered = []
    for row in rows:
        try:
            numbered.append(int(row.get("driveIndex") or 0))
        except (TypeError, ValueError):
            numbered.append(0)
    return max([0, *numbered, len(rows)]) + 1


def comment_index_label(index: int) -> str:
    return f"{int(index):02d}"


def _blob_from_attachment(task: dict, att: dict) -> tuple[str, str, bytes] | None:
    if not isinstance(att, dict):
        return None
    if att.get("data"):
        got = decode_data_blob(att)
        if got:
            return got
        img = decode_data_image(att)
        if img:
            mime, blob = img
            ext = IMAGE_EXT.get(mime, "png")
            return str(att.get("name") or f"shot.{ext}"), mime, blob
    url = str(att.get("url") or "")
    name = str(att.get("name") or "")
    if is_local_shot_url(url) and name:
        tid = str((task or {}).get("id") or "")
        path = COMMENT_FILES / tid / name
        if path.is_file():
            mime = IMAGE_NAME_MIME.get(path.suffix.lower(), "image/png")
            return name, mime, path.read_bytes()
    return None


def push_comment_to_drive(task: dict, comment: dict) -> str | None:
    """Write Comments/01/01.txt and 01_01.png so the note lives on disk too."""
    try:
        if not drive_io.drive_token():
            return "Drive is not connected"
        try:
            idx = int(comment.get("driveIndex") or 0) or next_comment_index(task)
            loop = sys_work.comment_loop_key(comment.get("loop"), task)
            slot = drive_io.ensure_comment_slot(task, idx, loop)
        except drive_io.DriveError as e:
            return str(e)
        comment["driveIndex"] = idx
        comment["folderUrl"] = slot["url"]
        comment["folderId"] = slot["id"]
        label = comment_index_label(idx)
        body = str(comment.get("body") or "").strip()
        note = body if body else f"Client note {label}"
        uploaded = drive_io.upload_bytes(slot["id"], f"{label}.txt", note.encode("utf-8"), "text/plain")
        comment["noteUrl"] = uploaded.get("url")
        n = 0
        for att in comment.get("attachments") or []:
            got = _blob_from_attachment(task, att)
            if not got:
                continue
            name, mime, blob = got
            n += 1
            ext = Path(name).suffix.lstrip(".") or IMAGE_EXT.get(mime) or "bin"
            drive_name = f"{label}_{n:02d}.{ext.lower()}"
            up = drive_io.upload_bytes(slot["id"], drive_name, blob, mime)
            att["name"] = drive_name
            att["driveId"] = up.get("id")
            att["driveUrl"] = up.get("url")
            att["url"] = up.get("url") or att.get("url")
            att["kind"] = "image" if mime.startswith("image/") else "file"
        return None
    except drive_io.DriveError as e:
        return str(e)
    finally:
        for att in comment.get("attachments") or []:
            if isinstance(att, dict):
                att.pop("data", None)


def is_sendable(task: dict) -> bool:
    status = sys_work.playable_norm_status(task.get("studioStatus")) if sys_work.is_playables(task) else task.get("studioStatus")
    if sys_work.is_playables(task):
        story = str(task.get("storyboardUrl") or "").strip()
        result = str(task.get("resultUrl") or "").strip()
        html = str(task.get("htmlUrl") or "").strip()
        if status == "check":
            if sys_work.playable_in_html(task):
                # Legacy Add SFX → Check (before SFX in) — still client-sendable for LP.
                if sys_work._status_before(task, status) == "sfx":
                    link = result if result and result != story else html
                    return bool(link and link != story)
                # MD→DEV lands on Check before DEV finishes — not client-sendable yet.
                if sys_work.playable_md_pending(task):
                    return False
                if str(task.get("programmerId") or "").strip() and not sys_work.playable_dev_delivered(task):
                    return False
                link = result if result and result != story else html
                return bool(link and link != story)
            return bool(result or story)
        link = result if result and result != story else html
        return status == "done" and bool(link and link != story)
    return status == "done" and bool(str(task.get("resultUrl") or "").strip())


def task_month(data: dict, db: dict) -> str:
    return data.get("month") or db.get("meta", {}).get("month") or "2026-10"


def line_from_name(name: str) -> str:
    return sys_work.line_from_name(name)


def parse_email(text: str) -> list[dict]:
    found: list[dict] = []
    by_name: dict[str, dict] = {}
    for raw in str(text or "").replace("\r", "").splitlines():
        line = " ".join(raw.replace("\\_", "_").translate(EMAIL_DASHES).split())
        if not line:
            continue
        m = EMAIL_LINE.search(line)
        if not m:
            continue
        name = m.group(1).strip().rstrip("-|")
        if not name:
            continue
        try:
            shift = float(m.group(2).replace(",", "."))
        except (TypeError, ValueError):
            continue
        if shift < 0:
            continue
        playable = sys_work.of_name(name) == sys_work.PLAYABLES
        row = {
            "name": name,
            "line": line_from_name(name),
            "shifts": 0 if playable else shift,
            "hours": shift if playable else hours_from_shift(shift),
        }
        if name in by_name:
            by_name[name].update(row)
            continue
        by_name[name] = row
        found.append(row)
    return found


VIDEO_NAME_MIME = {
    ".mp4": "video/mp4",
    ".mov": "video/quicktime",
    ".webm": "video/webm",
    ".m4v": "video/x-m4v",
    ".mpg": "video/mpeg",
    ".mpeg": "video/mpeg",
}
DOC_NAME_MIME = {
    ".pdf": "application/pdf",
    ".doc": "application/msword",
    ".docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    ".xls": "application/vnd.ms-excel",
    ".xlsx": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    ".ppt": "application/vnd.ms-powerpoint",
    ".pptx": "application/vnd.openxmlformats-officedocument.presentationml.presentation",
    ".zip": "application/zip",
    ".txt": "text/plain",
    ".csv": "text/csv",
    ".rtf": "application/rtf",
    ".odt": "application/vnd.oasis.opendocument.text",
}


class LimitedReader:
    def __init__(self, rfile, total: int):
        self._r = rfile
        self._left = max(0, int(total))

    def read(self, n: int = -1) -> bytes:
        if self._left <= 0:
            return b""
        want = self._left if n < 0 else min(int(n), self._left)
        blob = self._r.read(want)
        self._left -= len(blob)
        return blob


def video_drive_name(task: dict | None, original: str, mime: str) -> str:
    root = project_root(task)
    raw_mime = str(mime or "").split(";")[0].strip().lower()
    ext = VIDEO_MIME.get(raw_mime) or DOC_MIME.get(raw_mime) or IMAGE_EXT.get(raw_mime, "")
    if not ext:
        ext = Path(str(original or "")).suffix.lstrip(".").lower()
    allowed = set(VIDEO_MIME.values()) | set(DOC_MIME.values()) | set(IMAGE_EXT.values())
    if ext not in allowed:
        if raw_mime in VIDEO_MIME:
            ext = "mp4"
        elif raw_mime in IMAGE_EXT or str(raw_mime).startswith("image/"):
            ext = "jpg"
        else:
            ext = "pdf"
    stem = Path(str(original or "file")).stem
    stem = VIDEO_NAME_SAFE.sub("_", stem).strip("._")[:80] or "file"
    return f"{root}_{stem}.{ext}"


def guess_video_mime(name: str, mime: str) -> str:
    kind, raw = guess_card_file(name, mime)
    return raw if kind == "video" else ""


def guess_card_file(name: str, mime: str) -> tuple[str, str]:
    raw = str(mime or "").split(";")[0].strip().lower()
    suffix = Path(str(name or "")).suffix.lower()
    if raw in IMAGE_EXT or IMAGE_NAME_MIME.get(suffix, "") in IMAGE_EXT:
        return "image", raw if raw in IMAGE_EXT else IMAGE_NAME_MIME[suffix]
    if raw in VIDEO_MIME or VIDEO_NAME_MIME.get(suffix, "") in VIDEO_MIME:
        return "video", raw if raw in VIDEO_MIME else VIDEO_NAME_MIME[suffix]
    if raw in DOC_MIME or DOC_NAME_MIME.get(suffix, "") in DOC_MIME:
        return "file", raw if raw in DOC_MIME else DOC_NAME_MIME[suffix]
    return "", ""


def decode_video_poster(item: dict | None) -> tuple[str, bytes] | None:
    if not isinstance(item, dict) or not item.get("data"):
        return None
    got = decode_data_image(item)
    if not got:
        return None
    mime, blob = got
    if not blob or len(blob) > MAX_POSTER_BYTES:
        return None
    return mime, blob


def store_video_poster(task_id: str, video_id: str, blob: bytes, mime: str = "image/jpeg") -> str:
    tid = str(task_id or "")
    vid = str(video_id or "")
    if not blob or not COMMENT_TASK_ID.match(tid) or not re.match(r"^v-\d+$", vid):
        return ""
    ext = IMAGE_EXT.get(mime, "jpg")
    folder = COMMENT_FILES / tid
    folder.mkdir(parents=True, exist_ok=True)
    name = f"{vid}.{ext}"
    (folder / name).write_bytes(blob)
    return comment_file_url(tid, name)


def delete_video_poster(task_id: str, video_id: str) -> None:
    tid = str(task_id or "")
    vid = str(video_id or "")
    if not COMMENT_TASK_ID.match(tid) or not vid:
        return
    for ext in ("jpg", "jpeg", "png", "webp", "gif"):
        path = COMMENT_FILES / tid / f"{vid}.{ext}"
        if path.is_file():
            try:
                path.unlink()
            except OSError:
                pass


def attach_card_video(
    db: dict,
    task: dict,
    *,
    uploaded: dict,
    mime: str,
    size: int,
    actor_id: str,
    poster_blob: bytes | None = None,
    poster_mime: str = "image/jpeg",
    kind: str = "video",
) -> dict:
    seq = int((db.get("meta") or {}).get("videoSeq") or 0) + 1
    db.setdefault("meta", {})["videoSeq"] = seq
    vid = f"v-{seq}"
    drive_id = str((uploaded or {}).get("id") or "")
    if kind == "file":
        file_kind = "file"
    elif kind == "image":
        file_kind = "image"
    else:
        file_kind = "video"
    row = {
        "id": vid,
        "kind": file_kind,
        "name": str((uploaded or {}).get("name") or "clip.mp4"),
        "driveId": drive_id,
        "driveUrl": str((uploaded or {}).get("url") or "") or drive_io.file_url(drive_id),
        "folderUrl": str(task.get("folderUrl") or ""),
        "posterUrl": store_video_poster(str(task.get("id") or ""), vid, poster_blob or b"", poster_mime)
        if file_kind == "video"
        else "",
        "mime": mime,
        "size": int(size or 0),
        "at": utc_now(),
        "authorId": actor_id or "",
    }
    task.setdefault("videos", []).append(row)
    return row


def remove_card_video(task: dict, video_id: str) -> dict | None:
    vid = str(video_id or "").strip()
    rows = list(task.get("videos") or [])
    found = next((row for row in rows if str(row.get("id") or "") == vid), None)
    if not found:
        return None
    task["videos"] = [row for row in rows if str(row.get("id") or "") != vid]
    delete_video_poster(str(task.get("id") or ""), str(found.get("id") or ""))
    return found


def purge_video_pending(now: float | None = None) -> None:
    stamp = time.time() if now is None else now
    with _VIDEO_PENDING_LOCK:
        dead = [key for key, row in _VIDEO_PENDING.items() if stamp - float(row.get("at") or 0) > 20 * 60]
        for key in dead:
            _VIDEO_PENDING.pop(key, None)


def put_video_pending(row: dict) -> str:
    purge_video_pending()
    upload_id = f"u-{secrets.token_hex(8)}"
    with _VIDEO_PENDING_LOCK:
        _VIDEO_PENDING[upload_id] = row
    return upload_id


def take_video_pending(upload_id: str) -> dict | None:
    purge_video_pending()
    with _VIDEO_PENDING_LOCK:
        return _VIDEO_PENDING.pop(str(upload_id or ""), None)


def begin_video_pending(upload_id: str) -> dict | None:
    purge_video_pending()
    key = str(upload_id or "")
    with _VIDEO_PENDING_LOCK:
        row = _VIDEO_PENDING.get(key)
        if not row or row.get("status") == "uploading":
            return None
        row["status"] = "uploading"
        row["sent"] = 0
        row["at"] = time.time()
        return dict(row)


def set_video_sent(upload_id: str, sent: int) -> None:
    with _VIDEO_PENDING_LOCK:
        row = _VIDEO_PENDING.get(str(upload_id or ""))
        if not row:
            return
        row["sent"] = max(0, int(sent or 0))
        row["at"] = time.time()


def drop_video_pending(upload_id: str) -> None:
    with _VIDEO_PENDING_LOCK:
        _VIDEO_PENDING.pop(str(upload_id or ""), None)


def video_pending_progress(upload_id: str) -> dict | None:
    with _VIDEO_PENDING_LOCK:
        row = _VIDEO_PENDING.get(str(upload_id or ""))
        if not row:
            return None
        return {
            "sent": int(row.get("sent") or 0),
            "size": int(row.get("size") or 0),
            "status": str(row.get("status") or ""),
        }


class _HeadBodySink:
    """Pass HEAD response headers through, then swallow the body."""

    def __init__(self, raw):
        self._raw = raw
        self.discard = False

    def write(self, data):
        if self.discard:
            return len(data) if data else 0
        return self._raw.write(data)

    def flush(self):
        return self._raw.flush()

    def close(self):
        return None


class Handler(SimpleHTTPRequestHandler):
    timeout = 45
    extensions_map = {
        **SimpleHTTPRequestHandler.extensions_map,
        ".ico": "image/x-icon",
        ".png": "image/png",
        ".svg": "image/svg+xml",
        ".webp": "image/webp",
        ".webmanifest": "application/manifest+json",
    }
    _ICON_PATHS = {
        "/favicon.ico",
        "/favicon.png",
        "/favicon-16.png",
        "/favicon-32.png",
        "/favicon-48.png",
        "/favicon.svg",
        "/apple-touch-icon.png",
        "/icon-192.png",
        "/icon-512.png",
    }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(PUBLIC), **kwargs)

    def setup(self) -> None:
        super().setup()
        try:
            self.connection.settimeout(45)
        except Exception:
            pass

    def log_message(self, fmt: str, *args) -> None:
        print(f"[{self.log_date_time_string()}] {fmt % args}")

    def end_headers(self) -> None:
        path = urlparse(self.path).path.lower()
        # Safari will not show a tab icon served as no-store.
        if path in self._ICON_PATHS:
            self.send_header("Cache-Control", "public, max-age=86400")
        else:
            self.send_header("Cache-Control", "no-store")
        if path == "/sw.js":
            self.send_header("Service-Worker-Allowed", "/")
        super().end_headers()
        # Headers are on the wire; HEAD must not send the HTML/JSON body.
        if self.command == "HEAD" and isinstance(self.wfile, _HeadBodySink):
            self.wfile.discard = True

    def _json(self, code: int, payload, cookie: str | None = None) -> None:
        body = json.dumps(payload, ensure_ascii=False, default=str).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(body)))
        if cookie:
            self.send_header("Set-Cookie", cookie)
        self.end_headers()
        try:
            self.wfile.write(body)
        except (BrokenPipeError, ConnectionResetError, TimeoutError):
            return

    def _redirect(self, location: str, cookie: str | None = None) -> None:
        self.send_response(302)
        self.send_header("Location", location)
        self.send_header("Cache-Control", "no-store")
        if cookie:
            self.send_header("Set-Cookie", cookie)
        self.end_headers()

    def _serve_desk_html(self) -> None:
        """Serve index.html with canary pinless boot flags inlined (no race on /api/version)."""
        html_path = PUBLIC / "index.html"
        try:
            text = html_path.read_text(encoding="utf-8")
        except OSError:
            self.send_error(404, "index missing")
            return
        published = self._published_request()
        if board_env.canary_on() or board_env.pinless_on() or published:
            boot_obj = {
                "canary": bool(board_env.canary_on() or published),
                "pinless": bool(board_env.pinless_on()) and not published,
                "published": published,
                "cursorOpen": published,
                "build": BUILD,
            }
            boot = (
                "<script>"
                f"window.__LG={json.dumps(boot_obj, separators=(',', ':'))};"
                "document.documentElement.classList.add('studio-host');"
                "</script>"
            )
            if "</head>" in text:
                text = text.replace("</head>", boot + "\n</head>", 1)
            else:
                text = boot + text
            # Skip Google Fonts on canary — external fetch was stalling first paint.
            text = text.replace(
                '<link rel="preconnect" href="https://fonts.googleapis.com" />',
                "",
            )
            text = text.replace(
                '<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin />',
                "",
            )
            text = text.replace(
                '<link href="https://fonts.googleapis.com/css2?family=Figtree:wght@300;400;500;600&display=swap" rel="stylesheet" />',
                "",
            )
        data = text.encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        try:
            self.wfile.write(data)
        except (BrokenPipeError, ConnectionResetError, TimeoutError):
            return

    def _public_origin(self) -> str:
        proto = (self.headers.get("X-Forwarded-Proto") or "").split(",")[0].strip().lower()
        if proto not in {"http", "https"}:
            proto = "https" if self._cookie_secure() else "http"
        host = (self.headers.get("X-Forwarded-Host") or self.headers.get("Host") or "127.0.0.1:43141")
        return f"{proto}://{host.split(',')[0].strip()}"

    def _published_request(self) -> bool:
        """Published Apps host, including a process started without the start script."""
        if board_env.published_on():
            return True
        if cursor_identity_io.token_from_headers(self.headers):
            return True
        host = (
            self.headers.get("X-Forwarded-Host") or self.headers.get("Host") or ""
        )
        host = host.split(",")[0].strip().split(":")[0].lower()
        return host.endswith(".apps.grok.bot") or host.endswith(".grok.bot")

    def _cookie_secure(self) -> bool:
        proto = (self.headers.get("X-Forwarded-Proto") or "").split(",")[0].strip().lower()
        return proto == "https"

    def _token(self) -> str:
        return auth_io.token_from_header(self.headers.get("Cookie") or "")

    def _session(self) -> dict | None:
        return auth_io.session_of(self._token())

    def _session_public(self, sess: dict | None) -> dict | None:
        """Session payload for the desk — never leak owner Finance to non-owners."""
        if not isinstance(sess, dict):
            return sess
        out = dict(sess)
        out["ownerFinance"] = bool(owner_finance_io.session_is_owner(sess))
        return out

    def _cross_site_write_blocked(self) -> bool:
        """Refuse cross-site state-changing requests when Sec-Fetch-Site is present."""
        site = str(self.headers.get("Sec-Fetch-Site") or "").strip().lower()
        if not site:
            return False
        return site not in {"same-origin", "none"}

    def _require_owner_finance(self) -> dict | None:
        """Owner-only gate for Фінанси page/API. Returns session or writes 401/403."""
        sess = self._session()
        if not sess:
            self._json(401, {"error": "sign in"})
            return None
        if not owner_finance_io.session_is_owner(sess):
            self._json(403, {"error": "owner only"})
            return None
        return sess

    def _peer_ip(self) -> str:
        """IP for login lockout.

        Always start from the TCP peer. Proxy headers are only read when that
        peer is loopback (nginx on the same host), where X-Real-IP is set to
        $remote_addr and the real client is also the last X-Forwarded-For hop.
        Direct callers cannot reset lockout by spoofing X-Real-IP / XFF.
        """

        def ok(raw: str) -> str:
            text = str(raw or "").strip()
            if not text or len(text) > 45 or " " in text or "/" in text:
                return ""
            try:
                return str(ipaddress.ip_address(text.split("%", 1)[0]))
            except ValueError:
                return ""

        sock = ok((self.client_address or ("",))[0] or "") or "unknown"
        try:
            peer = ipaddress.ip_address(sock) if sock != "unknown" else None
        except ValueError:
            peer = None
        if not (peer and peer.is_loopback):
            return sock
        real = ok(self.headers.get("X-Real-IP") or "")
        if real:
            return real
        # Never trust the first X-Forwarded-For hop — only the last (nginx append).
        parts = [p.strip() for p in str(self.headers.get("X-Forwarded-For") or "").split(",") if p.strip()]
        for cand in reversed(parts):
            hit = ok(cand)
            if hit:
                return hit
        return sock

    def _bind_actor(self, data: dict, sess: dict) -> dict:
        """Overwrite body identity with the signed-in session. Body role is ignored."""
        data = dict(data or {})
        data["role"] = str(sess.get("role") or "")
        data["actorId"] = str(sess.get("personId") or sess.get("seatId") or "")
        return data

    def _read_json(self) -> dict:
        try:
            length = int(self.headers.get("Content-Length") or 0)
        except (TypeError, ValueError):
            length = 0
        if length <= 0:
            return {}
        if length > 25_000_000:
            raise ValueError("screenshots are too large together (max 25 MB)")
        raw = self.rfile.read(length)
        try:
            text = raw.decode("utf-8")
        except UnicodeDecodeError as e:
            raise ValueError("payload is not utf-8") from e
        if not text.strip():
            return {}
        data = json.loads(text)
        if not isinstance(data, dict):
            raise ValueError("payload must be an object")
        return data

    def _guard(self, fn) -> None:
        try:
            fn()
        except json.JSONDecodeError:
            self._json(400, {"error": "not json"})
        except ValueError as e:
            self._json(400, {"error": str(e)[:200]})
        except (BrokenPipeError, ConnectionResetError):
            return
        except Exception as e:
            print(f"[http] {self.command} {self.path}: {e}", flush=True)
            try:
                self._json(500, {"error": "desk error"})
            except Exception:
                pass

    def _bytes(self, data: bytes, content_type: str, filename: str) -> None:
        self.send_response(200)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Disposition", f'attachment; filename="{filename}"')
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def _comment_file(self, task_id: str, name: str) -> None:
        task_id = unquote(str(task_id or ""))
        name = unquote(str(name or ""))
        if not COMMENT_TASK_ID.match(task_id) or not COMMENT_FILE_NAME.match(name):
            self.send_error(404, "note file missing")
            return
        fpath = (COMMENT_FILES / task_id / name).resolve()
        root = COMMENT_FILES.resolve()
        if root not in fpath.parents or not fpath.is_file():
            self.send_error(404, "note file missing")
            return
        ctype = {
            ".png": "image/png",
            ".jpg": "image/jpeg",
            ".jpeg": "image/jpeg",
            ".gif": "image/gif",
            ".webp": "image/webp",
        }.get(fpath.suffix.lower(), "application/octet-stream")
        data = fpath.read_bytes()
        self.send_response(200)
        self.send_header("Content-Type", ctype)
        self.send_header(
            "Content-Disposition",
            f'inline; filename="{name}"; filename*=UTF-8\'\'{quote(name)}',
        )
        self.send_header("Cache-Control", "private, max-age=86400")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self) -> None:
        self._guard(self._handle_get)

    def do_HEAD(self) -> None:
        # Desk routes (/superplay etc.) are virtual — default SimpleHTTP HEAD
        # looks for a file and 404s. Safari / probes that HEAD the page then
        # fail even though GET serves the desk HTML.
        orig = self.wfile
        self.wfile = _HeadBodySink(orig)
        try:
            self.do_GET()
        finally:
            self.wfile = orig

    def _handle_get(self) -> None:
        path = urlparse(self.path).path
        if path in {"/hours", "/hours/"}:
            self._redirect("/superplay")
            return
        if path in {"/playtica", "/playtica/"}:
            self._redirect("/playtika")
            return
        if path in {"/constructor", "/constructor/"}:
            self.path = "/constructor/index.html"
            return SimpleHTTPRequestHandler.do_GET(self)
        if path in {"/superplay", "/superplay/", "/playtika", "/playtika/", "/slotomania", "/slotomania/"}:
            return self._serve_desk_html()
        if path == "/health":
            self._json(200, {"ok": True, "build": BUILD})
            return
        if path == "/api/version":
            pack = combat_status()
            if not self._session():
                pack.pop("boardDriveBackup", None)
                backup = pack.get("backup") if isinstance(pack.get("backup"), dict) else {}
                pack["backup"] = {"ok": bool(backup.get("ok"))}
            if self._published_request():
                pack["published"] = True
                pack["cursorOpen"] = True
                pack["pinless"] = False
            self._json(200, pack)
            return
        if path == "/api/tasks/video/progress":
            sess = self._session()
            if not sess:
                self._json(401, {"error": "sign in"})
                return
            if auth_io.is_client_session(sess) or str(sess.get("role") or "") not in COMMENT_ROLES:
                self._json(403, {"error": "only LP, DL or TL can add a file"})
                return
            qs = parse_qs(urlparse(self.path).query)
            pack = video_pending_progress(str((qs.get("uploadId") or [""])[0] or ""))
            if not pack:
                self._json(200, {"ok": True, "sent": 0, "size": 0, "status": ""})
                return
            self._json(200, {"ok": True, **pack})
            return
        if path == "/api/roster":
            if not self._session():
                self._json(401, {"error": "sign in"})
                return
            self._json(200, sys_employees.studio_roster([]))
            return
        if path == "/api/drive/oauth/callback":
            qs = parse_qs(urlparse(self.path).query)
            if (qs.get("error") or [""])[0]:
                self._redirect("/?drive=denied")
                return
            try:
                drive_sync.finish_oauth((qs.get("code") or [""])[0], (qs.get("state") or [""])[0])
            except Exception as e:
                self._json(400, {"error": str(e)})
                return
            self._redirect("/?drive=connected")
            return
        if path == "/api/owner/google/start":
            if not owner_auth_io.google_login_ready():
                self._json(
                    409,
                    {
                        "error": "Google DL login needs google_client.json and an allowlisted email",
                        "ownerAuth": owner_auth_io.status(),
                    },
                )
                return
            redirect = self._public_origin() + "/api/owner/google/callback"
            try:
                self._redirect(owner_auth_io.begin_google_oauth(redirect))
            except Exception as e:
                self._json(409, {"error": str(e)})
            return
        if path == "/api/owner/google/callback":
            qs = parse_qs(urlparse(self.path).query)
            if (qs.get("error") or [""])[0]:
                self._redirect("/?door=studio&owner=denied")
                return
            got = owner_auth_io.finish_google_oauth(
                (qs.get("code") or [""])[0],
                (qs.get("state") or [""])[0],
            )
            if got.get("error"):
                self._redirect("/?door=studio&owner=error")
                return
            with LOCK:
                db = peek_db()
                people = db.get("people") or []
                matches = sys_employees.people_for_roles(people, ("finance",))
                if not matches:
                    self._redirect("/?door=studio&owner=noseat")
                    return
                person = matches[0]
                email = str(got.get("email") or sys_employees.email_for_person(person))
                seat = {
                    "id": person.get("id"),
                    "name": person.get("name") or "",
                    "role": "finance",
                }
                token = auth_io.create_session(email, seat, owner_auth=True)
            cookie = auth_io.cookie_header(token, secure=self._cookie_secure())
            self._redirect("/", cookie=cookie)
            return
        if path == "/api/me":
            sess = self._session()
            if not sess:
                self._json(401, {"error": "sign in"})
                return
            with LOCK:
                db = peek_db()
            self._json(
                200,
                {"session": self._session_public(sess), "state": sys_employees.view_state(db, sess)},
            )
            return
        if path == "/api/push/key":
            sess = self._session()
            if not sess:
                self._json(401, {"error": "sign in"})
                return
            if auth_io.is_client_session(sess):
                self._json(403, {"error": "studio only"})
                return
            self._json(200, {"ok": True, "ready": push_io.ready(), "publicKey": push_io.public_key()})
            return
        if path == "/api/push/status":
            sess = self._session()
            if not sess:
                self._json(401, {"error": "sign in"})
                return
            if auth_io.is_client_session(sess):
                self._json(403, {"error": "studio only"})
                return
            pid = str(sess.get("seatId") or sess.get("personId") or "")
            self._json(
                200,
                {
                    "ok": True,
                    "ready": push_io.ready(),
                    "subscribed": push_io.count_for(pid) > 0,
                    "phones": push_io.count_for(pid),
                },
            )
            return
        if path == "/api/state":
            sess = self._session()
            if not sess:
                self._json(401, {"error": "sign in"})
                return
            with LOCK:
                db = peek_db()
            self._json(200, sys_employees.view_state(db, sess))
            return
        if path == "/api/sync":
            sess = self._session()
            if not sess:
                self._json(401, {"error": "sign in"})
                return
            qs = parse_qs(urlparse(self.path).query)
            try:
                client_rev = int((qs.get("rev") or ["0"])[0] or 0)
            except (TypeError, ValueError):
                client_rev = 0
            try:
                wait_s = int((qs.get("wait") or ["0"])[0] or 0)
            except (TypeError, ValueError):
                wait_s = 0
            wait_s = min(25, max(0, wait_s))
            with LOCK:
                db = peek_db()
                rev = read_rev(db)
            if _MEM_REV != rev:
                publish_rev(rev)
            with _REV_COND:
                seen_event = _EVENT
            if client_rev and client_rev == rev and wait_s:
                wait_for_newer(client_rev, wait_s, seen_event)
                with LOCK:
                    db = peek_db()
                    rev = read_rev(db)
            token = self._token()
            watchers = presence_view(token)
            if client_rev and client_rev == rev:
                self._json(200, {"unchanged": True, "rev": rev, "presence": watchers})
                return
            self._json(
                200,
                {
                    "unchanged": False,
                    "rev": rev,
                    "state": sys_employees.view_state(db, sess),
                    "presence": watchers,
                },
            )
            return
        sess = self._session()
        studio = bool(sess) and not auth_io.is_client_session(sess)
        finance = bool(sess) and sess.get("role") == "finance"
        if path == "/api/hours/file":
            if not sess:
                self._json(401, {"error": "sign in"})
                return
            qs = parse_qs(urlparse(self.path).query)
            month = str((qs.get("month") or [""])[0] or "").strip()
            tz_name = str((qs.get("tz") or [""])[0] or "").strip()
            if not re.fullmatch(r"\d{4}-\d{2}", month):
                with LOCK:
                    month = str((peek_db().get("meta") or {}).get("month") or "2026-10")
            with LOCK:
                db = peek_db()
                cid = auth_io.client_id_of_session(sess) if auth_io.is_client_session(sess) else sys_client.SUPERPLAY
                if not auth_io.is_client_session(sess):
                    asked = str((qs.get("client") or [""])[0] or "").strip()
                    if asked:
                        cid = sys_client.norm(asked)
                projects_only = auth_io.is_client_session(sess)
                snap = {
                    "meta": {"shiftHours": (db.get("meta") or {}).get("shiftHours") or 9},
                    "tasks": [
                        {
                            "name": t.get("name"),
                            "line": t.get("line"),
                            "month": t.get("month"),
                            "department": t.get("department"),
                            "direction": t.get("direction"),
                            "clientId": sys_client.of_task(t),
                            "studioStatus": t.get("studioStatus"),
                            "mondayStatus": t.get("mondayStatus"),
                            **(
                                {}
                                if projects_only
                                else {
                                    "shifts": t.get("shifts"),
                                    "hours": t.get("hours"),
                                }
                            ),
                        }
                        for t in db.get("tasks") or []
                    ],
                }
            data = excel_io.client_hours_bytes(
                snap, month, tz_name=tz_name, client_id=cid, projects_only=projects_only
            )
            self._bytes(
                data,
                "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                excel_io.client_hours_filename(month, cid, projects_only=projects_only),
            )
            return
        if path == "/api/drive/status":
            if not sess:
                self._json(401, {"error": "sign in"})
                return
            pack = drive_sync.status()
            if not finance:
                pack = {
                    "connected": pack.get("connected"),
                    "pulledAt": pack.get("pulledAt"),
                    "source": pack.get("source"),
                    "excel": pack.get("excel"),
                    "october": pack.get("october"),
                    "octoberDDId": pack.get("octoberDDId"),
                    "octoberDXId": pack.get("octoberDXId"),
                    "clientId": pack.get("clientId"),
                }
            self._json(200, pack)
            return
        if path == "/api/drive/oauth/start":
            if not finance:
                self._json(401, {"error": "sign in as DL"})
                return
            if not drive_sync.has_client():
                self._json(
                    409,
                    {
                        "error": "Put Google OAuth client JSON in data/secrets/google_client.json",
                    },
                )
                return
            redirect = self._public_origin() + "/api/drive/oauth/callback"
            try:
                self._redirect(drive_sync.begin_oauth(redirect))
            except drive_sync.DriveSyncError as e:
                self._json(409, {"error": str(e)})
            return
        if path == "/api/comment-file":
            if not studio:
                self._json(401, {"error": "sign in"})
                return
            qs = parse_qs(urlparse(self.path).query)
            self._comment_file((qs.get("task") or [""])[0], (qs.get("name") or [""])[0])
            return
        parts = [p for p in path.split("/") if p]
        if len(parts) == 3 and parts[0] == "comments":
            if not studio:
                self._json(401, {"error": "sign in"})
                return
            self._comment_file(parts[1], parts[2])
            return
        if path == "/api/owner/finance/summary":
            if not self._require_owner_finance():
                return
            qs = parse_qs(urlparse(self.path).query)
            with LOCK:
                db = peek_db()
                month = (qs.get("month") or [""])[0] or (db.get("meta") or {}).get("month") or "2026-10"
                nbu = None
                try:
                    nbu = float(((db.get("meta") or {}).get("nbuRate")) or 0) or None
                except (TypeError, ValueError):
                    nbu = None
            try:
                pack = owner_finance_io.summary(db, month, nbu_fallback=nbu)
            except Exception as e:
                self._json(409, {"error": str(e)[:200]})
                return
            self._json(200, pack)
            return
        if path == "/api/finance/snapshot":
            if not finance:
                self._json(401, {"error": "sign in"})
                return
            qs = parse_qs(urlparse(self.path).query)
            month = (qs.get("month") or [""])[0] or peek_db().get("meta", {}).get("month") or "2026-10"
            with LOCK:
                db = peek_db()
            try:
                # Finance calculator picture (reads Client + Employees + Work SoT)
                snap = sys_finance.picture(db, month)
            except FileNotFoundError as e:
                self._json(409, {"error": str(e)})
                return
            self._json(200, snap)
            return
        if path == "/api/clients/cabinets":
            # Client cabinet is DL Finance only — nobody else may see or edit conditions.
            if not finance:
                self._json(403, {"error": "only DL Finance can open Client cabinets"})
                return
            with LOCK:
                db = peek_db()
                rows = sys_client.registry(db, include_archived=True)
            self._json(
                200,
                {
                    "ok": True,
                    "cabinets": sys_client.cabinet_list(),
                    "registry": rows,
                    "moneyKinds": list(sys_client.MONEY_KINDS),
                },
            )
            return
        if path == "/api/system/registry":
            # Backend SYSTEM SoT snapshot for the desk (and future front). Studio only.
            if not studio:
                self._json(401, {"error": "sign in"})
                return
            qs = parse_qs(urlparse(self.path).query)
            month = str((qs.get("month") or [""])[0] or "").strip()
            with LOCK:
                db = peek_db()
                clients = sys_client.registry(db, include_archived=False)
                people = sys_employees.roster(db, heal=True)
                ym = month or str((db.get("meta") or {}).get("month") or "")
                tasks = [sys_work.task_card(t) for t in sys_work.month_tasks(db, ym)]
                contract = sys_work.work_contract()
            self._json(
                200,
                {
                    "ok": True,
                    "modules": ["client", "employees", "work", "finance"],
                    "workUi": "pipeline",
                    "month": ym,
                    "clients": clients,
                    "boards": sys_client.boards(),
                    "employees": people,
                    "work": {"tasks": tasks, "count": len(tasks), "contract": contract},
                },
            )
            return
        if path == "/api/constructor/sample":
            # Seed sample still carries designer names. Desk session only.
            if not self._session():
                self._json(401, {"error": "sign in"})
                return
            self._json(200, constructor_io.sample_pack())
            return
        if path == "/api/constructor":
            # Read model only. Does not save the board.
            if not sess:
                self._json(401, {"error": "sign in"})
                return
            if not studio:
                self._json(403, {"error": "studio only"})
                return
            qs = parse_qs(urlparse(self.path).query)
            cabinet = str((qs.get("cabinet") or [""])[0] or "").strip()
            month = str((qs.get("month") or [""])[0] or "").strip()
            if month and not re.fullmatch(r"\d{4}-\d{2}", month):
                self._json(400, {"error": "month is YYYY-MM"})
                return
            with LOCK:
                db = peek_db()
            shown = constructor_io.view(db, cabinet, month)
            self._json(200 if shown.get("ok") else 404, shown)
            return
        if path == "/api/nbu":
            if not finance:
                self._json(401, {"error": "sign in"})
                return
            qs = parse_qs(urlparse(self.path).query)
            force = (qs.get("refresh") or [""])[0] in {"1", "true", "yes"}
            self._json(200, sys_finance.fetch_nbu(force=force))
            return
        if path == "/api/playtika/bank":
            sess = self._session()
            if not sess:
                self._json(401, {"error": "sign in"})
                return
            role = str(sess.get("role") or "")
            cid = auth_io.client_id_of_session(sess)
            if role == "client" and cid != sys_client.PLAYTIKA:
                self._json(403, {"error": "Playtika bank only"})
                return
            if role not in {"client", "finance", "manager", "teamlead", "designer", "art_director", "programmer"}:
                self._json(403, {"error": "sign in"})
                return
            qs = parse_qs(urlparse(self.path).query)
            month = (qs.get("month") or [""])[0] or peek_db().get("meta", {}).get("month") or ""
            with LOCK:
                db = peek_db()
                snap = sys_finance.playtika.snapshot(db, month)
            if role != "finance":
                snap = sys_finance.playtika.hours_public(snap)
            self._json(200, snap)
            return
        if path == "/api/finance/invoices":
            if not finance:
                self._json(401, {"error": "sign in"})
                return
            qs = parse_qs(urlparse(self.path).query)
            month = (qs.get("month") or [""])[0] or peek_db().get("meta", {}).get("month") or "2026-10"
            self._json(200, sys_finance.list_invoices(month))
            return
        if path == "/api/finance/invoice/file":
            if not finance:
                self._json(401, {"error": "sign in"})
                return
            qs = parse_qs(urlparse(self.path).query)
            month = (qs.get("month") or [""])[0] or "2026-10"
            name = (qs.get("name") or [""])[0]
            try:
                fpath = sys_finance.resolve_invoice_file(month, name)
            except ValueError:
                self._json(400, {"error": "bad invoice file name"})
                return
            except FileNotFoundError:
                self.send_error(404, "invoice file missing")
                return
            ctype = (
                "application/pdf"
                if fpath.suffix == ".pdf"
                else "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
            )
            self._bytes(fpath.read_bytes(), ctype, fpath.name)
            return
        if path == "/api/fop/act/file":
            if not finance:
                self._json(401, {"error": "sign in"})
                return
            qs = parse_qs(urlparse(self.path).query)
            act_id = str((qs.get("id") or qs.get("actId") or [""])[0] or "").strip()
            kind = str((qs.get("kind") or qs.get("format") or ["docx"])[0] or "docx").strip().lower()
            inline = str((qs.get("inline") or [""])[0] or "").strip().lower() in {"1", "true", "yes", "print"}
            with LOCK:
                db = peek_db()
                act = next((a for a in sys_finance.acts_list(db) if str(a.get("id") or "") == act_id), None)
            if not act:
                self.send_error(404, "act missing")
                return
            try:
                fpath = sys_finance.resolve_act_file(act, kind)
            except FileNotFoundError as e:
                self._json(404, {"error": str(e)})
                return
            if kind == "pdf":
                ctype = "application/pdf"
                download_name = str(act.get("pdfName") or fpath.name)
            else:
                ctype = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
                download_name = str(act.get("filename") or fpath.name)
            data = fpath.read_bytes()
            self.send_response(200)
            self.send_header("Content-Type", ctype)
            disp = "inline" if inline or kind == "pdf" else "attachment"
            self.send_header("Content-Disposition", f'{disp}; filename="{download_name}"')
            self.send_header("Cache-Control", "no-store")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)
            return
        if path == "/api/finance/calculator":
            if not finance:
                self._json(401, {"error": "sign in"})
                return
            xlsx = sys_finance.CALC_PATH
            if not xlsx.exists():
                self.send_error(404, "Calculator workbook missing")
                return
            self._bytes(
                xlsx.read_bytes(),
                "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                "SUPERPLAY_MGX_Calculator.xlsx",
            )
            return
        if path == "/api/excel/file":
            if not studio:
                self._json(401, {"error": "sign in"})
                return
            xlsx = excel_io.XLSX_PATH
            if not xlsx.exists():
                self.send_error(404, "Excel workbook missing")
                return
            data = xlsx.read_bytes()
            self.send_response(200)
            self.send_header(
                "Content-Type",
                "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            )
            self.send_header("Content-Disposition", 'attachment; filename="SP_MGX_check.xlsx"')
            self.send_header("Cache-Control", "no-store")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)
            return
        if path in {"/assets/preview-state.json", "/constructor/sample.json"}:
            # Baked board dump: names and Drive folder ids. Desk session only.
            if not self._session():
                self._json(401, {"error": "sign in"})
                return
        if path in {"/", "/index.html"}:
            return self._serve_desk_html()
        return SimpleHTTPRequestHandler.do_GET(self)

    def do_POST(self) -> None:
        path = urlparse(self.path).path
        if path == "/api/hooks/deploy":
            self._guard(self._handle_deploy_hook)
            return
        if path == "/api/hooks/monobank":
            self._guard(self._handle_monobank_hook)
            return
        if path == "/api/tasks/video/bytes":
            self._guard(self._handle_video_bytes)
            return
        self._guard(self._handle_post)

    def _read_raw(self, max_bytes: int = 2_000_000) -> bytes:
        try:
            length = int(self.headers.get("Content-Length") or 0)
        except (TypeError, ValueError):
            length = 0
        if length <= 0:
            return b""
        if length > max_bytes:
            raise ValueError("payload too large")
        return self.rfile.read(length)

    def _handle_deploy_hook(self) -> None:
        """GitHub push webhook → run deploy/update.sh immediately (studio only)."""
        secret = deploy_io.load_secret()
        if not secret:
            self._json(503, {"error": "deploy hook secret is not configured"})
            return
        raw = self._read_raw()
        sig = self.headers.get("X-Hub-Signature-256") or ""
        token = self.headers.get("X-Board-Deploy-Token") or self.headers.get("Authorization") or ""
        ok = deploy_io.verify_github_signature(secret, raw, sig) or deploy_io.verify_bearer_token(
            secret, token
        )
        if not ok:
            self._json(401, {"error": "bad deploy signature"})
            return
        payload: dict = {}
        if raw.strip():
            try:
                data = json.loads(raw.decode("utf-8"))
            except (UnicodeDecodeError, json.JSONDecodeError):
                self._json(400, {"error": "not json"})
                return
            if not isinstance(data, dict):
                self._json(400, {"error": "payload must be an object"})
                return
            payload = data
        go, reason = deploy_io.should_deploy_payload(payload)
        if not go:
            self._json(200, {"ok": True, "skipped": reason, "build": BUILD})
            return
        queued = deploy_io.schedule_update()
        self._json(202, {"ok": True, "accepted": True, "queued": queued, "build": BUILD})

    def _handle_monobank_hook(self) -> None:
        """Monobank StatementItem webhook — ingest only, no payments."""
        raw = self._read_raw(max_bytes=200_000)
        payload: dict = {}
        if raw.strip():
            try:
                data = json.loads(raw.decode("utf-8"))
            except (UnicodeDecodeError, json.JSONDecodeError):
                self._json(400, {"error": "not json"})
                return
            if not isinstance(data, dict):
                self._json(400, {"error": "payload must be an object"})
                return
            payload = data
        try:
            out = owner_finance_io.ingest_webhook(payload)
        except Exception as e:
            self._json(500, {"error": str(e)[:200]})
            return
        self._json(200, out)

    def _handle_video_bytes(self) -> None:
        sess = self._session()
        if not sess:
            self._json(401, {"error": "sign in"})
            return
        if auth_io.is_client_session(sess) or str(sess.get("role") or "") not in COMMENT_ROLES:
            self._json(403, {"error": "only LP, DL or TL can add a file"})
            return
        qs = parse_qs(urlparse(self.path).query)
        upload_id = str((qs.get("uploadId") or [""])[0] or "")
        pending = begin_video_pending(upload_id)
        if not pending:
            self._json(404, {"error": "upload expired — add the video again"})
            return
        try:
            length = int(self.headers.get("Content-Length") or 0)
        except (TypeError, ValueError):
            length = 0
        size = int(pending.get("size") or 0)
        if length != size or size <= 0:
            drop_video_pending(upload_id)
            self._json(400, {"error": "video size does not match"})
            return
        try:
            self.connection.settimeout(600)
        except Exception:
            pass
        poster = pending.get("poster")
        poster_blob = poster[1] if isinstance(poster, tuple) and len(poster) == 2 else None
        poster_mime = poster[0] if isinstance(poster, tuple) and len(poster) == 2 else "image/jpeg"
        try:
            uploaded = drive_io.upload_card_video(
                str(pending.get("folderId") or ""),
                str(pending.get("name") or "clip.mp4"),
                str(pending.get("mime") or "video/mp4"),
                size,
                LimitedReader(self.rfile, size),
                on_progress=lambda sent, _total: set_video_sent(upload_id, sent),
            )
        except drive_io.DriveError as e:
            print(f"[drive] video upload failed: {e}", flush=True)
            drop_video_pending(upload_id)
            self._json(409, {"error": str(e)})
            return
        drop_video_pending(upload_id)
        with LOCK:
            db = load_db()
            task = next((t for t in db.get("tasks") or [] if t.get("id") == pending.get("taskId")), None)
            if not task:
                try:
                    drive_io.trash_card_video(str(uploaded.get("id") or ""))
                except drive_io.DriveError:
                    pass
                self._json(404, {"error": "not found"})
                return
            if len(task.get("videos") or []) >= MAX_CARD_VIDEOS:
                try:
                    drive_io.trash_card_video(str(uploaded.get("id") or ""))
                except drive_io.DriveError:
                    pass
                self._json(400, {"error": "up to 8 files on one card"})
                return
            row = attach_card_video(
                db,
                task,
                uploaded=uploaded,
                mime=str(pending.get("mime") or "video/mp4"),
                size=size,
                actor_id=str(pending.get("actorId") or sess.get("personId") or ""),
                poster_blob=poster_blob,
                poster_mime=poster_mime,
                kind=str(pending.get("kind") or "video"),
            )
            save_db(db)
        self._json(200, {"ok": True, "video": row, "task": task, "state": db})

    def _handle_post(self) -> None:
        path = urlparse(self.path).path
        data = self._read_json()
        if path == "/api/login":
            pin = str(data.get("pin") or "")
            door = str(data.get("door") or "")
            peer = self._peer_ip()
            blocked = auth_io.login_blocked(peer)
            if blocked:
                self._json(429, {"error": blocked})
                return
            owner_ok = False
            published = self._published_request()
            pinless = bool(board_env.pinless_on()) and not published
            # Published private/team app: Cursor gate already signed the viewer in.
            # Verify identity JWT, then allow seat pick without board PIN (not pinless).
            cursor_person = None
            if published:
                cursor_person = cursor_identity_io.person_from_headers(self.headers)
            cursor_open = bool(cursor_person)
            open_seat = bool(pinless or cursor_open)
            # Local canary pinless / published Cursor open: ignore typed board PIN.
            if open_seat:
                pin = ""
            # Mirror desk: track-branch UI check only. Still requires a studio PIN —
            # never a PIN-less door, even when LG_BOARD_MIRROR=1 — unless canary pinless.
            if door == "mirror":
                if not board_env.mirror_on():
                    self._json(403, {"error": "mirror login only on the mirror desk"})
                    return
                if not open_seat and not auth_io.pin_unlocks(pin):
                    auth_io.note_login_fail(peer)
                    self._json(403, {"error": "wrong login or PIN"})
                    return
            elif door == "client":
                if published and not cursor_open:
                    auth_io.note_login_fail(peer)
                    self._json(403, {"error": "sign in with Cursor first"})
                    return
                got = auth_io.resolve_client_login(
                    str(data.get("email") or ""), pin, pinless=open_seat
                )
                if got.get("error"):
                    auth_io.note_login_fail(peer)
                    self._json(403, {"error": got["error"]})
                    return
            elif door == "studio":
                role = str(data.get("role") or "").strip()
                if role and role not in sys_employees.STUDIO_ROLE_IDS:
                    auth_io.note_login_fail(peer)
                    self._json(403, {"error": "wrong login or PIN"})
                    return
                if published and not cursor_open:
                    auth_io.note_login_fail(peer)
                    self._json(403, {"error": "sign in with Cursor first"})
                    return
                # DL / finance: when owner gate is on, password (or Google callback)
                # opens the seat — crew PIN alone must not unlock accounting.
                # Local pinless / Cursor-verified published open skips the gate.
                if role == "finance" and owner_auth_io.owner_gate_on() and not open_seat:
                    password = str(data.get("password") or "")
                    if password and owner_auth_io.password_unlocks(password):
                        owner_ok = True
                    else:
                        auth_io.note_login_fail(peer)
                        if owner_auth_io.password_configured():
                            self._json(403, {"error": "wrong password"})
                        else:
                            self._json(
                                403,
                                {"error": "use Continue with Google for DL, or set a DL password"},
                            )
                        return
                elif not open_seat and not auth_io.pin_unlocks(pin):
                    auth_io.note_login_fail(peer)
                    self._json(403, {"error": "wrong login or PIN"})
                    return
                elif open_seat and role == "finance":
                    # Local pinless canary: owner of the VM. Published: only the
                    # Cursor owner email may open DL. Other signed-in viewers may
                    # pick LP / crew seats.
                    if pinless or cursor_identity_io.is_owner(cursor_person):
                        owner_ok = True
                    else:
                        auth_io.note_login_fail(peer)
                        self._json(403, {"error": "DL is the owner seat"})
                        return
                if published and cursor_identity_io.is_owner(cursor_person):
                    # Owner may start on LP / crew and hop back to DL.
                    owner_ok = True
            else:
                auth_io.note_login_fail(peer)
                self._json(403, {"error": "wrong login or PIN"})
                return
            with LOCK:
                db = peek_db()
                # Login must see healed portal seats even when peek_db skipped load_db.
                if sys_employees.ensure_people(db):
                    save_db(db)
                people = db.get("people") or []
                email = auth_io.resolve_email(data.get("email") or "")
                seat = None
                if door == "mirror":
                    person = next((p for p in people if p.get("role") == "manager"), None)
                    if not person:
                        person = next((p for p in people if p.get("role") in sys_employees.STUDIO_ROLE_IDS), None)
                    if not person:
                        self._json(400, {"error": "no seat for this login"})
                        return
                    email = sys_employees.email_for_person(person)
                    seat = {
                        "id": person.get("id"),
                        "name": person.get("name") or "Mirror",
                        "role": person.get("role") or "manager",
                    }
                elif door == "client":
                    cid = got.get("clientId") or sys_client.SUPERPLAY
                    email = sys_client.email_of(cid)
                    person = next(
                        (
                            p
                            for p in people
                            if p.get("role") == "client"
                            and sys_client.of_email(p.get("email") or "") == cid
                        ),
                        None,
                    )
                    if not person:
                        self._json(400, {"error": "no seat for this login"})
                        return
                    seat = {
                        "id": person.get("id"),
                        "name": person.get("name") or sys_client.label(cid),
                        "role": "client",
                    }
                elif door == "studio":
                    role = str(data.get("role") or "").strip()
                    if owner_ok and role == "finance" and not open_seat:
                        matches = sys_employees.people_for_roles(people, ("finance",))
                        if not matches:
                            self._json(400, {"error": "no seat for this login"})
                            return
                        person = matches[0]
                    else:
                        got = sys_employees.resolve_studio_login(
                            people, pin, role, data.get("seatId"), pinless=open_seat
                        )
                        if got.get("error"):
                            auth_io.note_login_fail(peer)
                            code = 403 if "PIN" in str(got.get("error") or "") else 400
                            self._json(code, {"error": got["error"]})
                            return
                        if got.get("needSeat"):
                            auth_io.clear_login_fails(peer)
                            self._json(
                                200,
                                {"ok": True, "needSeat": True, "seats": got.get("seats") or []},
                            )
                            return
                        person = got.get("person") or {}
                    if not person.get("id"):
                        self._json(400, {"error": "no seat for this login"})
                        return
                    # Belt: never land a finance seat via crew PIN when owner gate is on.
                    if str(person.get("role") or "") == "finance" and not owner_ok:
                        if published or (
                            owner_auth_io.owner_gate_on() and not open_seat
                        ):
                            auth_io.note_login_fail(peer)
                            self._json(403, {"error": "DL is the owner seat"})
                            return
                    email = sys_employees.email_for_person(person)
                    seat = {
                        "id": person.get("id"),
                        "name": person.get("name") or "",
                        "role": person.get("role") or "",
                    }
                else:
                    auth_io.note_login_fail(peer)
                    self._json(403, {"error": "wrong login or PIN"})
                    return
                if seat is None:
                    self._json(400, {"error": "no seat for this login"})
                    return
                token = auth_io.create_session(email, seat, owner_auth=bool(owner_ok))
                sess = auth_io.session_of(token)
                if str(seat.get("role") or "") == "client":
                    auth_io.record_client_visit(
                        login=str(data.get("email") or ""),
                        ip=self._peer_ip(),
                        ua=self.headers.get("User-Agent") or "",
                        client_id=auth_io.client_id_of_session(sess) or sys_client.parse_login(data.get("email") or ""),
                    )
                cookie = auth_io.cookie_header(token, secure=self._cookie_secure())
                payload = {
                    "ok": True,
                    "session": self._session_public(sess),
                    "state": sys_employees.view_state(db, sess),
                }
            auth_io.clear_login_fails(peer)
            self._json(200, payload, cookie=cookie)
            return
        if path == "/api/logout":
            drop_presence(self._token())
            auth_io.drop_session(self._token())
            self._json(200, {"ok": True}, cookie=auth_io.cookie_header("", clear=True, secure=self._cookie_secure()))
            return
        if path == "/api/owner/password":
            # Set / rotate DL password. First set: finance PIN session is enough.
            # After the gate is on, only an owner-auth session may rotate it.
            sess = self._session()
            is_dl = bool(sess) and (
                str(sess.get("role") or "") == "finance"
                or str(sess.get("homeRole") or "") == "finance"
            )
            if not is_dl:
                self._json(403, {"error": "sign in as DL first"})
                return
            if owner_auth_io.owner_gate_on() and not sess.get("ownerAuth"):
                self._json(403, {"error": "open DL with password or Google before changing it"})
                return
            err = owner_auth_io.set_password(str(data.get("password") or ""))
            if err:
                self._json(400, {"error": err})
                return
            self._json(200, {"ok": True, "ownerAuth": owner_auth_io.status()})
            return
        sess = self._session()
        if not sess:
            self._json(401, {"error": "sign in"})
            return
        if path == "/api/seat":
            # Live: DL desk-hop only. Canary pinless: any studio seat can hop roles.
            if not auth_io.studio_can_hop(sess):
                self._json(403, {"error": "sign out and pick your name again"})
                return
            seat_id = str(data.get("seatId") or "")
            with LOCK:
                db = peek_db()
                people = db.get("people") or []
                nxt, err = auth_io.hop_seat(self._token(), people, seat_id)
                if err or not nxt:
                    self._json(403, {"error": err or "cannot switch seat"})
                    return
                payload = {
                    "ok": True,
                    "session": self._session_public(nxt),
                    "state": sys_employees.view_state(db, nxt),
                }
            self._json(200, payload)
            return
        if path.startswith("/api/owner/finance/"):
            if self._cross_site_write_blocked():
                self._json(403, {"error": "cross-site write blocked"})
                return
            if not owner_finance_io.session_is_owner(sess):
                self._json(403, {"error": "owner only"})
                return
            if path == "/api/owner/finance/sync":
                with LOCK:
                    db = peek_db()
                    month = str(data.get("month") or (db.get("meta") or {}).get("month") or "2026-10")
                try:
                    out = owner_finance_io.sync_all(db, month, public_base=self._public_origin())
                except Exception as e:
                    self._json(409, {"error": str(e)[:200]})
                    return
                self._json(200, out)
                return
            if path == "/api/owner/finance/match":
                try:
                    out = owner_finance_io.manual_match(
                        str(data.get("txnId") or ""),
                        str(data.get("invoiceId") or ""),
                    )
                except ValueError as e:
                    self._json(400, {"error": str(e)})
                    return
                with LOCK:
                    db = peek_db()
                    month = str(data.get("month") or (db.get("meta") or {}).get("month") or "2026-10")
                    nbu = None
                    try:
                        nbu = float(((db.get("meta") or {}).get("nbuRate")) or 0) or None
                    except (TypeError, ValueError):
                        nbu = None
                    summary = owner_finance_io.summary(db, month, nbu_fallback=nbu)
                self._json(200, {**out, "summary": summary})
                return
            if path == "/api/owner/finance/settings":
                try:
                    pct = float(data.get("taxReservePct"))
                except (TypeError, ValueError):
                    self._json(400, {"error": "taxReservePct must be a number"})
                    return
                out = owner_finance_io.set_tax_reserve_pct(pct)
                with LOCK:
                    db = peek_db()
                    month = str(data.get("month") or (db.get("meta") or {}).get("month") or "2026-10")
                    nbu = None
                    try:
                        nbu = float(((db.get("meta") or {}).get("nbuRate")) or 0) or None
                    except (TypeError, ValueError):
                        nbu = None
                    summary = owner_finance_io.summary(db, month, nbu_fallback=nbu)
                self._json(200, {**out, "summary": summary})
                return
            if path == "/api/owner/finance/webhook":
                try:
                    out = owner_finance_io.register_webhook(self._public_origin())
                except Exception as e:
                    self._json(409, {"error": str(e)[:200]})
                    return
                self._json(200, out)
                return
            self._json(404, {"error": "unknown owner finance route"})
            return
        if auth_io.is_client_session(sess):
            self._json(403, {"error": "client cannot edit"})
            return
        data = self._bind_actor(data, sess)
        if path == "/api/presence":
            touch_presence(self._token(), sess, str(data.get("id") or ""))
            self._json(200, {"ok": True, "presence": presence_view(self._token())})
            return
        if path == "/api/push/subscribe":
            person_id = str(sess.get("seatId") or sess.get("personId") or "")
            data["userAgent"] = (self.headers.get("User-Agent") or "")[:180]
            sub = push_io.save_subscription(person_id, data)
            if not sub:
                self._json(400, {"error": "bad subscription"})
                return
            self._json(200, {"ok": True})
            return
        if path == "/api/push/unsubscribe":
            person_id = str(sess.get("seatId") or sess.get("personId") or "")
            n = push_io.drop_subscription(person_id, str(data.get("endpoint") or ""))
            self._json(200, {"ok": True, "dropped": n})
            return
        if path == "/api/push/test":
            person_id = str(sess.get("seatId") or sess.get("personId") or "")
            out = push_io.ping_person(person_id)
            self._json(
                200,
                {
                    "ok": True,
                    "sent": int(out.get("sent") or 0),
                    "subscribed": push_io.count_for(person_id) > 0,
                    "detail": str(out.get("detail") or ""),
                },
            )
            return
        if path == "/api/excel/pull":
            with LOCK:
                db = load_db()
            self._json(
                200,
                {
                    "ok": True,
                    "skipped": True,
                    "added": 0,
                    "parsed": 0,
                    "matched": 0,
                    "state": db,
                },
            )
            return
        if path == "/api/drive/pull":
            if sess.get("role") != "finance":
                self._json(403, {"error": "only DL can read Drive"})
                return
            try:
                files_out = drive_sync.pull(None, hydrate=False)
            except drive_sync.DriveSyncError as e:
                self._json(
                    409,
                    {
                        "error": str(e),
                        "connected": drive_sync.connected(),
                        "hasClient": drive_sync.has_client(),
                    },
                )
                return
            with LOCK:
                db = load_db()
                before = {str(t.get("name") or "").strip() for t in db.get("tasks") or []}
                if mirror_io.ORIGIN_XLSX.exists():
                    mirror_io.restore_buffer_xlsx()
                    mirror_io.sync_from_files(db)
                drive_sync.apply_meta(db, {"drivePulledAt": files_out.get("pulledAt") or utc_now()})
                fresh = [t for t in (db.get("tasks") or []) if str(t.get("name") or "").strip() not in before]
                month = data.get("month") or db.get("meta", {}).get("month")
                specs = [
                    {
                        "id": t.get("id"),
                        "name": str(t.get("name") or "").strip(),
                        "line": t.get("line") or "",
                        "clientId": sys_client.of_task(t),
                        "department": t.get("department") or "",
                        "month": t.get("month") or month,
                    }
                    for t in (db.get("tasks") or [])
                    if (t.get("month") or month) == month
                    and str(t.get("name") or "").strip()
                    and not str(t.get("folderUrl") or "").strip()
                ]
                save_db(db, origin=True)
            packs = fill_missing_packs(specs, month) if specs else {"ok": True, "created": 0, "errors": []}
            sgh_fix = {}
            home_fix = {}
            try:
                with LOCK:
                    db = load_db()
                    sgh_fix = drive_io.repair_playtika_sgh_packs(db)
                    home_fix = drive_io.repair_client_pack_homes(db)
                    if (sgh_fix.get("ok") and (sgh_fix.get("moved") or sgh_fix.get("skipped"))) or (
                        home_fix.get("ok") and (home_fix.get("moved") or home_fix.get("skipped"))
                    ):
                        save_db(db)
            except Exception as e:
                sgh_fix = sgh_fix or {"ok": False, "error": str(e)}
                home_fix = home_fix or {"ok": False, "error": str(e)}
                print(f"[drive] repair client packs: {e}", flush=True)
            with LOCK:
                db = load_db()
            self._json(
                200,
                {
                    **files_out,
                    "added": len(fresh),
                    "fresh": [str(t.get("name") or "") for t in fresh],
                    "packs": packs,
                    "playtikaSgh": sgh_fix,
                    "clientHomes": home_fix,
                    "state": db,
                    "drive": drive_sync.status(),
                },
            )
            return
        if path == "/api/drive/ensure":
            if sess.get("role") not in OPS_ROLES:
                self._json(403, {"error": "only DL or LP can create Drive folders"})
                return
            with LOCK:
                db = peek_db()
                task = next((t for t in db["tasks"] if t["id"] == data.get("id")), None)
                if not task:
                    self._json(404, {"error": "not found"})
                    return
                if task.get("folderUrl") and task.get("docUrl"):
                    self._json(200, {"ok": True, "created": False, "task": task, "state": db})
                    return
                snap = _clone(task)
                ym = data.get("month") or task.get("month") or db.get("meta", {}).get("month") or "2026-10"
            try:
                out = drive_io.ensure_live_pack({"meta": {"month": ym}}, snap, ym)
            except drive_io.DriveError as e:
                print(f"[drive] ensure failed for {snap.get('name')}: {e}", flush=True)
                self._json(409, {"ok": False, "error": str(e)})
                return
            with LOCK:
                db = load_db()
                task = next((t for t in db.get("tasks") or [] if t.get("id") == data.get("id")), None)
                if task:
                    task["folderUrl"] = out.get("folderUrl") or snap.get("folderUrl") or task.get("folderUrl") or ""
                    task["docUrl"] = out.get("docUrl") or snap.get("docUrl") or task.get("docUrl") or ""
                    save_db(db)
            self._json(200, {**out, "state": db, "task": task})
            return
        if path == "/api/drive/repair-playtika-sgh":
            if sess.get("role") not in OPS_ROLES:
                self._json(403, {"error": "only DL or LP can repair Drive folders"})
                return
            with LOCK:
                db = load_db()
                out = drive_io.repair_playtika_sgh_packs(db)
                if out.get("ok"):
                    save_db(db)
            self._json(200 if out.get("ok") else 409, {**out, "state": peek_db()})
            return
        if path == "/api/drive/repair-client-homes":
            if sess.get("role") not in OPS_ROLES:
                self._json(403, {"error": "only DL or LP can repair Drive folders"})
                return
            with LOCK:
                db = load_db()
                out = drive_io.repair_client_pack_homes(db)
                if out.get("ok"):
                    save_db(db)
            self._json(200 if out.get("ok") else 409, {**out, "state": peek_db()})
            return
        if path == "/api/tasks/video/start":
            if sess.get("role") not in COMMENT_ROLES:
                self._json(403, {"error": "only LP, DL or TL can add a file"})
                return
            kind, mime = guess_card_file(str(data.get("name") or ""), str(data.get("mime") or ""))
            if not mime:
                self._json(400, {"error": "use an image, video, or a document"})
                return
            try:
                size = int(data.get("size") or 0)
            except (TypeError, ValueError):
                size = 0
            if size <= 0:
                self._json(400, {"error": "video is empty"})
                return
            if size > MAX_VIDEO_BYTES:
                self._json(400, {"error": "file is over 500 MB"})
                return
            poster = (
                decode_video_poster(data.get("poster") if isinstance(data.get("poster"), dict) else None)
                if kind == "video"
                else None
            )
            with LOCK:
                db = peek_db()
                task = next((t for t in db["tasks"] if t["id"] == data.get("id")), None)
                if not task:
                    self._json(404, {"error": "not found"})
                    return
                if len(task.get("videos") or []) >= MAX_CARD_VIDEOS:
                    self._json(400, {"error": "up to 8 files on one card"})
                    return
                snap = _clone(task)
                ym = data.get("month") or task.get("month") or db.get("meta", {}).get("month") or "2026-10"
            if not drive_io.folder_id_from_url(str(snap.get("folderUrl") or "")):
                try:
                    out = drive_io.ensure_live_pack({"meta": {"month": ym}}, snap, ym)
                except drive_io.DriveError as e:
                    print(f"[drive] video folder failed for {snap.get('name')}: {e}", flush=True)
                    self._json(409, {"ok": False, "error": str(e)})
                    return
                with LOCK:
                    db = load_db()
                    task = next((t for t in db.get("tasks") or [] if t.get("id") == data.get("id")), None)
                    if not task:
                        self._json(404, {"error": "not found"})
                        return
                    task["folderUrl"] = out.get("folderUrl") or snap.get("folderUrl") or task.get("folderUrl") or ""
                    task["docUrl"] = out.get("docUrl") or snap.get("docUrl") or task.get("docUrl") or ""
                    save_db(db)
                    snap = _clone(task)
            folder_id = drive_io.folder_id_from_url(str(snap.get("folderUrl") or ""))
            if not folder_id:
                self._json(409, {"error": "task has no Drive folder"})
                return
            original_name = str(data.get("name") or "clip.mp4")
            drive_name = video_drive_name(snap, original_name, mime)
            existing = drive_io.find_reusable_card_file(folder_id, original_name, drive_name, size)
            if existing and existing.get("id"):
                upload_id = put_video_pending(
                    {
                        "taskId": snap.get("id"),
                        "name": existing.get("name") or drive_name,
                        "mime": mime,
                        "kind": kind,
                        "size": size,
                        "folderId": folder_id,
                        "folderUrl": snap.get("folderUrl") or "",
                        "actorId": str(data.get("actorId") or ""),
                        "poster": poster,
                        "at": time.time(),
                        "existing": True,
                    }
                )
                self._json(
                    200,
                    {
                        "ok": True,
                        "existing": True,
                        "uploadId": upload_id,
                        "driveId": existing.get("id") or "",
                        "sessionUrl": "",
                        "name": existing.get("name") or drive_name,
                        "folderUrl": snap.get("folderUrl") or "",
                    },
                )
                return
            try:
                session = drive_io.start_card_session(folder_id, drive_name, mime, size)
            except drive_io.DriveError as e:
                print(f"[drive] video session failed for {snap.get('name')}: {e}", flush=True)
                self._json(409, {"ok": False, "error": str(e)})
                return
            upload_id = put_video_pending(
                {
                    "taskId": snap.get("id"),
                    "name": session.get("name") or drive_name,
                    "mime": mime,
                    "kind": kind,
                    "size": size,
                    "folderId": folder_id,
                    "folderUrl": snap.get("folderUrl") or "",
                    "actorId": str(data.get("actorId") or ""),
                    "poster": poster,
                    "at": time.time(),
                }
            )
            self._json(
                200,
                {
                    "ok": True,
                    "uploadId": upload_id,
                    "sessionUrl": session.get("sessionUrl") or "",
                    "name": session.get("name") or drive_name,
                    "folderUrl": snap.get("folderUrl") or "",
                },
            )
            return
        if path == "/api/tasks/video/finish":
            if sess.get("role") not in COMMENT_ROLES:
                self._json(403, {"error": "only LP, DL or TL can add a file"})
                return
            pending = take_video_pending(str(data.get("uploadId") or ""))
            if not pending:
                self._json(404, {"error": "upload expired — add the video again"})
                return
            drive_id = str(data.get("driveId") or "").strip()
            if not drive_id:
                self._json(400, {"error": "Drive file missing"})
                return
            try:
                meta = drive_io.card_file_meta(drive_id)
            except drive_io.DriveError as e:
                print(f"[drive] video finish failed: {e}", flush=True)
                self._json(409, {"error": str(e)})
                return
            parents = [str(p or "") for p in (meta.get("parents") or [])]
            if str(pending.get("folderId") or "") not in parents:
                try:
                    drive_io.trash_card_video(drive_id)
                except drive_io.DriveError:
                    pass
                self._json(403, {"error": "file is not in the task folder"})
                return
            poster = pending.get("poster")
            poster_blob = poster[1] if isinstance(poster, tuple) and len(poster) == 2 else None
            poster_mime = poster[0] if isinstance(poster, tuple) and len(poster) == 2 else "image/jpeg"
            uploaded = {
                "id": str(meta.get("id") or drive_id),
                "name": str(meta.get("name") or pending.get("name") or "file"),
                "url": str(meta.get("webViewLink") or "") or drive_io.file_url(drive_id),
            }
            with LOCK:
                db = load_db()
                task = next((t for t in db.get("tasks") or [] if t.get("id") == pending.get("taskId")), None)
                if not task:
                    try:
                        drive_io.trash_card_video(drive_id)
                    except drive_io.DriveError:
                        pass
                    self._json(404, {"error": "not found"})
                    return
                if len(task.get("videos") or []) >= MAX_CARD_VIDEOS:
                    try:
                        drive_io.trash_card_video(drive_id)
                    except drive_io.DriveError:
                        pass
                    self._json(400, {"error": "up to 8 files on one card"})
                    return
                row = attach_card_video(
                    db,
                    task,
                    uploaded=uploaded,
                    mime=str(pending.get("mime") or "video/mp4"),
                    size=int(pending.get("size") or 0),
                    actor_id=str(pending.get("actorId") or ""),
                    poster_blob=poster_blob,
                    poster_mime=poster_mime,
                    kind=str(pending.get("kind") or "video"),
                )
                save_db(db)
            self._json(200, {"ok": True, "video": row, "task": task, "state": db})
            return
        if path == "/api/tasks/video/delete":
            if sess.get("role") not in COMMENT_ROLES:
                self._json(403, {"error": "only LP, DL or TL can remove a file"})
                return
            drive_id = ""
            with LOCK:
                db = load_db()
                task = next((t for t in db["tasks"] if t["id"] == data.get("id")), None)
                if not task:
                    self._json(404, {"error": "not found"})
                    return
                found = remove_card_video(task, str(data.get("videoId") or ""))
                if not found:
                    self._json(404, {"error": "video not found"})
                    return
                drive_id = str(found.get("driveId") or "")
                save_db(db)
            try:
                drive_io.trash_card_video(drive_id)
            except drive_io.DriveError as e:
                print(f"[drive] trash video {drive_id}: {e}", flush=True)
            self._json(200, {"ok": True, "task": task, "state": db})
            return
        if path == "/api/excel/import":
            month = data.get("month") or peek_db().get("meta", {}).get("month") or "2026-10"
            raw = data.get("content") or ""
            try:
                blob = base64.b64decode(raw)
            except Exception:
                self._json(400, {"error": "not a valid Excel file"})
                return
            with tempfile.NamedTemporaryFile(suffix=".xlsx", delete=False) as tmp:
                tmp.write(blob)
                tmp_path = Path(tmp.name)
            try:
                parsed = excel_io.parse_workbook(tmp_path, month)
            finally:
                tmp_path.unlink(missing_ok=True)
            with _FILES_LOCK:
                excel_io.XLSX_PATH.write_bytes(blob)
            with LOCK:
                db = load_db()
                stats = excel_io.apply_to_db(db, parsed, month)
                db.setdefault("events", []).insert(
                    0,
                    {
                        "at": utc_now(),
                        "text": f"Excel import {month}: {stats['updated']} updated, {stats['added']} new",
                    },
                )
                month_tasks = [
                    t
                    for t in (db.get("tasks") or [])
                    if isinstance(t, dict) and str(t.get("month") or "") == str(month)
                ]
                _constructor_sync_tasks(db, month_tasks)
                save_db(db)
            self._json(200, {**stats, "state": db})
            return
        if path == "/api/excel/save":
            with LOCK:
                db = peek_db()
                month = data.get("month") or db.get("meta", {}).get("month") or "2026-10"
            _spawn(_sync_files_bg, month, True)
            self._json(
                200,
                {
                    "ok": True,
                    "file": str(excel_io.XLSX_PATH),
                    "drive": (db.get("meta") or {}).get("driveLiveExcel") or "",
                    "excel": {"queued": True},
                    "message": "Excel write queued. The board stays instant.",
                    "state": db,
                },
            )
            return
        if path == "/api/finance/crew-paid":
            if sess.get("role") != "finance":
                self._json(403, {"error": "only finance can stamp crew pay"})
                return
            ids = list(data.get("ids") or [])
            extra = str(data.get("id") or "").strip()
            if extra:
                ids = [extra, *ids]
            raw_paid = data.get("paid")
            paid = True if raw_paid in (None, "") else raw_paid not in (False, 0, "0", "false", "no")
            person_id = str(data.get("personId") or data.get("person") or "").strip()
            task_id = str(data.get("taskId") or "").strip()
            with LOCK:
                db = peek_db()
                if person_id and (task_id or len(ids) == 1):
                    # One person on one Slotomania playable → all people Paid turns pack green.
                    tid = task_id or ids[0]
                    n = sys_finance.set_person_crew_paid(db, tid, person_id, paid, utc_now())
                else:
                    n = sys_finance.set_crew_paid(db, ids, paid, utc_now())
                if n:
                    save_db(db)
                month = data.get("month") or db.get("meta", {}).get("month") or "2026-10"
                try:
                    snap = sys_finance.snapshot(db, month)
                except FileNotFoundError as e:
                    self._json(409, {"error": str(e)})
                    return
            self._json(200, {"ok": True, "updated": n, "paid": paid, "state": db, "snapshot": snap})
            return
        if path == "/api/finance/employee-paid":
            if sess.get("role") != "finance":
                self._json(403, {"error": "only finance can stamp employee pay"})
                return
            person_id = str(data.get("personId") or data.get("person") or data.get("id") or "").strip()
            if not person_id:
                self._json(400, {"error": "person required"})
                return
            raw_paid = data.get("paid")
            paid = True if raw_paid in (None, "") else raw_paid not in (False, 0, "0", "false", "no")
            with LOCK:
                db = peek_db()
                month = data.get("month") or db.get("meta", {}).get("month") or "2026-10"
                cid = str(data.get("clientId") or sys_client.SUPERPLAY).strip() or sys_client.SUPERPLAY
                direction = str(data.get("direction") or data.get("dir") or "").strip()
                mode = str(data.get("mode") or data.get("billing") or data.get("payMode") or "hourly").strip()
                n = sys_finance.set_employee_paid(
                    db, cid, month, person_id, paid, direction, utc_now(), mode=mode
                )
                if n:
                    save_db(db)
                try:
                    snap = sys_finance.snapshot(db, month)
                except FileNotFoundError as e:
                    self._json(409, {"error": str(e)})
                    return
            self._json(200, {"ok": True, "updated": n, "paid": paid, "state": db, "snapshot": snap})
            return
        if path == "/api/fop/person":
            if sess.get("role") != "finance":
                self._json(403, {"error": "only finance manages FOP acts"})
                return
            person_id = str(data.get("personId") or data.get("id") or "").strip()
            if not person_id:
                self._json(400, {"error": "personId required"})
                return
            with LOCK:
                db = peek_db()
                sys_employees.ensure_fop_profiles(db)
                summary = sys_finance.person_act_summary(db, person_id)
            self._json(200, {"ok": True, **summary})
            return
        if path == "/api/fop/act/draft":
            if sess.get("role") != "finance":
                self._json(403, {"error": "only finance can draft FOP acts"})
                return
            person_id = str(data.get("personId") or data.get("id") or "").strip()
            task_ids = data.get("taskIds") or data.get("packs") or []
            if isinstance(task_ids, str):
                task_ids = [task_ids]
            act_date = str(data.get("actDate") or data.get("date") or "").strip()
            nbu_rate = data.get("nbuRate")
            try:
                nbu_rate = float(nbu_rate) if nbu_rate not in (None, "") else None
            except (TypeError, ValueError):
                self._json(400, {"error": "NBU rate must be a number"})
                return
            with LOCK:
                db = peek_db()
                try:
                    act = sys_finance.build_act(
                        db,
                        person_id=person_id,
                        task_ids=list(task_ids),
                        act_date=act_date,
                        nbu_rate=nbu_rate,
                    )
                except ValueError as e:
                    self._json(400, {"error": str(e)})
                    return
                except FileNotFoundError as e:
                    self._json(409, {"error": str(e)})
                    return
                # Drive ACTs folder (PDF when LibreOffice is available). Soft-fail.
                sys_finance.push_act_to_drive(act)
                save_db(db)
            self._json(
                200,
                {
                    "ok": True,
                    "act": act,
                    "state": db,
                    "summary": sys_finance.person_act_summary(db, person_id),
                },
            )
            return
        if path == "/api/fop/act/status":
            if sess.get("role") != "finance":
                self._json(403, {"error": "only finance can update FOP act status"})
                return
            act_id = str(data.get("actId") or data.get("id") or "").strip()
            status = str(data.get("status") or "").strip()
            with LOCK:
                db = peek_db()
                try:
                    act = sys_finance.set_act_status(db, act_id, status)
                except ValueError as e:
                    self._json(400, {"error": str(e)})
                    return
                save_db(db)
            self._json(
                200,
                {
                    "ok": True,
                    "act": act,
                    "state": db,
                    "summary": sys_finance.person_act_summary(db, str(act.get("personId") or "")),
                },
            )
            return
        if path == "/api/fop/act/delete":
            if sess.get("role") != "finance":
                self._json(403, {"error": "only finance can delete FOP acts"})
                return
            act_id = str(data.get("actId") or data.get("id") or "").strip()
            if not act_id:
                self._json(400, {"error": "actId required"})
                return
            with LOCK:
                db = peek_db()
                try:
                    removed = sys_finance.delete_act(db, act_id)
                except ValueError as e:
                    self._json(400, {"error": str(e)})
                    return
                save_db(db)
            person_id = str(removed.get("personId") or "")
            self._json(
                200,
                {
                    "ok": True,
                    "removed": removed.get("removed"),
                    "unlockedTaskIds": removed.get("unlockedTaskIds") or [],
                    "driveTrashedIds": removed.get("driveTrashedIds") or [],
                    "driveTrashErrors": removed.get("driveTrashErrors") or [],
                    "state": db,
                    "summary": sys_finance.person_act_summary(db, person_id) if person_id else {},
                },
            )
            return
        if path == "/api/finance/save":
            if sess.get("role") != "finance":
                self._json(403, {"error": "only finance can write the calculator"})
                return
            with LOCK:
                db = peek_db()
                month = data.get("month") or db.get("meta", {}).get("month") or "2026-10"
            nbu = data.get("nbuRate")
            try:
                if nbu not in (None, ""):
                    float(nbu)
            except (TypeError, ValueError):
                self._json(400, {"error": "NBU rate must be a number"})
                return
            _spawn(_sync_files_bg, month, True)
            self._json(
                200,
                {
                    "ok": True,
                    "file": str(sys_finance.CALC_PATH),
                    "drive": (db.get("meta") or {}).get("driveCalculator") or "",
                    "message": "Calculator write queued.",
                    "state": db,
                },
            )
            return
        if path == "/api/clients/cabinets/save":
            if sess.get("role") != "finance":
                self._json(403, {"error": "only DL Finance can edit Client cabinets"})
                return
            with LOCK:
                db = peek_db()
                try:
                    row = constructor_io.save_cabinet(db, data)
                except Exception as e:
                    self._json(400, {"error": str(e)})
                    return
                _constructor_sync_cabinet(db, str(row.get("id") or ""))
                save_db(db)
            self._json(200, {"ok": True, "cabinet": row, "cabinets": sys_client.cabinet_list(), "state": db})
            return
        if path == "/api/clients/cabinets/archive":
            if sess.get("role") != "finance":
                self._json(403, {"error": "only DL Finance can archive Client cabinets"})
                return
            cid = str(data.get("id") or "").strip().lower()
            if not cid:
                self._json(400, {"error": "client id required"})
                return
            archived = data.get("archived") not in (False, 0, "0", "false", "no")
            with LOCK:
                db = peek_db()
                try:
                    row = constructor_io.archive_cabinet(db, cid, archived)
                except Exception as e:
                    self._json(400, {"error": str(e)})
                    return
                _constructor_sync_cabinet(db, cid)
                save_db(db)
            self._json(200, {"ok": True, "cabinet": row, "cabinets": sys_client.cabinet_list(), "state": db})
            return
        if path == "/api/finance/invoice/reveal":
            if sess.get("role") != "finance":
                self._json(403, {"error": "only finance can open the invoice folder"})
                return
            month = data.get("month") or peek_db().get("meta", {}).get("month") or "2026-10"
            direction = str(data.get("direction") or "mgx")
            try:
                drive = drive_io.ensure_invoice_month_folder(month, direction)
                play = drive_io.ensure_invoice_month_folder(month, "playables")
            except drive_io.DriveError as e:
                self._json(409, {"ok": False, "error": str(e)})
                return
            self._json(
                200,
                {
                    "ok": True,
                    "opened": False,
                    "folderUrl": drive.get("folderUrl") or "",
                    "playableFolderUrl": play.get("folderUrl") or "",
                    "folder": drive.get("folder") or "",
                    "folderPath": drive.get("path") or "",
                    "playableFolderPath": play.get("path") or "",
                },
            )
            return
        if path == "/api/finance/invoice":
            if sess.get("role") != "finance":
                self._json(403, {"error": "only finance can make invoices"})
                return
            line = str(data.get("line") or "BOTH").upper().replace(" ", "")
            nbu = None
            if data.get("nbuRate"):
                try:
                    nbu = {"rate": float(data["nbuRate"]), "date": "", "source": "manual"}
                except (TypeError, ValueError):
                    nbu = None
            with LOCK:
                db = peek_db()
                month = data.get("month") or db.get("meta", {}).get("month") or "2026-10"
                try:
                    snap = sys_finance.snapshot(db, month, nbu)
                except FileNotFoundError as e:
                    self._json(409, {"error": str(e)})
                    return
            if line in {"BOTH", "ALL", "MGX", "DD/DX", "DDDX", "SUPERPLAY"}:
                rows = [r for r in snap["byLine"] if r.get("hours")]
            elif line in {"DD", "DX", "DS"}:
                rows = [r for r in snap["byLine"] if r["line"] == line and r.get("hours")]
            else:
                self._json(400, {"error": "invoice line must be DD, DX or both"})
                return
            if not rows:
                self._json(400, {"error": "no hours this month to invoice"})
                return
            packs = [
                sys_finance.issue_invoice(
                    r["line"],
                    r["hours"],
                    r["bill"],
                    month,
                    direction=r.get("direction") or "mgx",
                    rate=r.get("rate")
                    or (
                        snap["playableClientRate"]
                        if (r.get("direction") or "mgx") == sys_work.PLAYABLES
                        else snap["clientRate"]
                    ),
                )
                for r in rows
            ]
            for pack in packs:
                try:
                    owner_finance_io.record_issued_superplay(pack, month)
                except Exception:
                    pass
            names = []
            files = []
            blobs: list[tuple[str, bytes]] = []
            pdf_error = ""
            for item in packs:
                names.append(item["docxName"])
                if item.get("pdfName"):
                    names.append(item["pdfName"])
                files.extend(item.get("files") or [])
                pdf_error = pdf_error or item.get("pdfError") or ""
                dest = Path(item.get("folderPath") or "")
                for name in (item.get("docxName"), item.get("pdfName")):
                    if not name or not dest:
                        continue
                    fpath = dest / name
                    if fpath.exists() and fpath.stat().st_size > 200:
                        blobs.append((name, fpath.read_bytes()))
            first = packs[0]
            folder_path = first.get("folderPath") or ""
            drive = {"ok": True, "count": 0, "uploaded": [], "folders": []}
            try:
                by_dir: dict[str, list[tuple[str, bytes]]] = {}
                for item in packs:
                    dest = Path(item.get("folderPath") or "")
                    direction = item.get("direction") or "mgx"
                    for name in (item.get("docxName"), item.get("pdfName")):
                        if not name or not dest:
                            continue
                        fpath = dest / name
                        if fpath.exists() and fpath.stat().st_size > 200:
                            by_dir.setdefault(direction, []).append((name, fpath.read_bytes()))
                for direction, group in by_dir.items():
                    out = drive_io.publish_invoices(month, group, direction)
                    drive["uploaded"].extend(out.get("uploaded") or [])
                    drive["count"] = int(drive.get("count") or 0) + int(out.get("count") or 0)
                    drive["folders"].append(out)
                    drive["folderUrl"] = out.get("folderUrl") or drive.get("folderUrl")
                    drive["path"] = out.get("path") or drive.get("path")
            except drive_io.DriveError as e:
                print(f"[drive] invoice upload failed: {e}", flush=True)
                self._json(
                    409,
                    {
                        "ok": False,
                        "error": str(e),
                        "folder": first["folder"],
                        "folderPath": folder_path,
                        "files": files,
                        "pdfReady": all(bool(p.get("pdfReady")) for p in packs),
                        "pdfError": pdf_error,
                    },
                )
                return
            self._json(
                200,
                {
                    "ok": True,
                    "folder": first["folder"],
                    "folderPath": folder_path,
                    "folderUrl": drive.get("folderUrl") or "",
                    "playableFolderUrl": next((f.get("folderUrl") for f in drive.get("folders") or [] if f.get("direction") == "playables"), ""),
                    "drive": drive,
                    "files": files,
                    "docxName": first["docxName"],
                    "pdfName": first.get("pdfName") or "",
                    "pdfReady": all(bool(p.get("pdfReady")) for p in packs),
                    "pdfError": pdf_error,
                    "message": f"Wrote {drive.get('count') or 0} files to {drive.get('path') or folder_path}",
                },
            )
            return
        with LOCK:
            db = load_db()
            if path == "/api/drive/client":
                if sess.get("role") != "finance":
                    self._json(403, {"error": "only DL can save the Google OAuth client"})
                    return
                try:
                    drive_sync.save_client(str(data.get("json") or data.get("client") or ""))
                except drive_sync.DriveSyncError as e:
                    self._json(400, {"error": str(e)})
                    return
                self._json(200, {"ok": True, "drive": drive_sync.status()})
                return
            if path == "/api/drive/token":
                if sess.get("role") != "finance":
                    self._json(403, {"error": "only DL can save a Drive token"})
                    return
                try:
                    drive_sync.save_access_token(str(data.get("token") or ""))
                except drive_sync.DriveSyncError as e:
                    self._json(400, {"error": str(e)})
                    return
                self._json(200, {"ok": True, "drive": drive_sync.status()})
                return
            if path == "/api/tasks/create":
                if sess.get("role") not in OPS_ROLES:
                    self._json(403, {"error": "only DL or LP can create a task"})
                    return
                name = " ".join(str(data.get("name") or "").split())
                if not name:
                    self._json(400, {"error": "paste the full project name"})
                    return
                if any(str(t.get("name") or "").strip() == name for t in db.get("tasks") or []):
                    self._json(409, {"error": "this project is already on the board"})
                    return
                undrop_name(db, name)
                ym = str(data.get("month") or db.get("meta", {}).get("month") or "2026-10")
                # Infer client from line/name when the payload forgot clientId — never dump SL/SGH into SuperPlay.
                client_id = sys_client.resolve_client_id(
                    data.get("clientId") or "",
                    line=data.get("line") or "",
                    name=name,
                    default=sys_client.SUPERPLAY,
                )
                line = drive_io.line_from_name(name)
                direction = sys_work.norm_dir(
                    data.get("direction") or data.get("department") or sys_work.of_name(name)
                )
                # LINE-P- names are Playables even if LP created while MGX was selected.
                if sys_work.of_name(name) == sys_work.PLAYABLES:
                    direction = sys_work.PLAYABLES
                if client_id == sys_client.SLOTOMANIA:
                    line = "SL"
                    direction = sys_work.PLAYABLES
                elif client_id == sys_client.PLAYTIKA:
                    direction = sys_work.MGX
                    # Playtika lines are SGH / JPT (not SuperPlay DD/DX).
                    line = sys_client.playtika_line(
                        data.get("line") or sys_client.playtika_line_from_name(name) or "SGH"
                    )
                used = {str(t.get("id") or "") for t in db.get("tasks") or []}
                n = 1
                while f"t-new-{n}" in used:
                    n += 1
                game = "SettAI" if "SettAI" in name else ""
                task = {
                    "id": f"t-new-{n}",
                    "name": name,
                    "line": line,
                    "department": sys_work.DEPT[direction],
                    "clientId": client_id,
                    "game": game,
                    "shifts": 0,
                    "hours": 0,
                    "deadline": "",
                    "urgent": False,
                    "month": ym,
                    "studioStatus": "new",
                    "mondayStatus": "Ready to Start",
                    "assigneeId": "",
                    "assigneeHours": 0,
                    "programmerId": "",
                    "programmerHours": 0,
                    "programmerHelp": [],
                    "help": [],
                    "studioBuffer": 0,
                    "brief": "",
                    "folderUrl": "",
                    "docUrl": "",
                    "resultUrl": "",
                    "source": "portal",
                    "activity": [{"at": utc_now(), "text": "Created on the portal"}],
                }
                given_folder = str(data.get("folderUrl") or "").strip()
                given_doc = str(data.get("docUrl") or "").strip()
                # Slotomania packs land under slotomaniaProjects (never SuperPlay Playable).
                need_pack = True
                if given_folder and given_doc:
                    pack = {
                        "folderUrl": given_folder,
                        "docUrl": given_doc,
                        "folderId": str(data.get("folderId") or ""),
                        "docId": str(data.get("docId") or ""),
                    }
                    if pack["folderId"] and pack["docId"]:
                        drive_io.remember(name, pack["folderId"], pack["docId"])
                    drive_io.remember_live_folder(name, given_folder)
                    task["folderUrl"] = pack.get("folderUrl") or ""
                    task["docUrl"] = pack.get("docUrl") or ""
                    task["activity"].append(
                        {"at": utc_now(), "text": f"Drive folder + brief Doc in {line}"}
                    )
                    need_pack = False
                db.setdefault("tasks", []).insert(0, task)
                sys_finance.ensure_dm_prepaid(db)
                notice_io.on_landed(db, task, str(data.get("actorId") or ""))
                db.setdefault("events", []).insert(
                    0, {"at": utc_now(), "text": f"Created task {name}"}
                )
                _constructor_sync_task(db, task)
                save_db(db)
                self._json(
                    200,
                    {
                        "ok": True,
                        "task": task,
                        "drive": {"ok": True, "queued": need_pack, "created": not need_pack},
                        "state": db,
                    },
                )
                if need_pack:
                    _spawn(_create_pack_then_excel, task["id"], name, ym, line)
                else:
                    _spawn(_sync_files_bg, ym, True)
                return
            if path in {"/api/tasks/delete", "/api/tasks/delete-many"}:
                if sess.get("role") not in OPS_ROLES:
                    self._json(403, {"error": "only DL or LP can delete a task"})
                    return
                if path == "/api/tasks/delete-many":
                    ids = [str(x) for x in (data.get("ids") or []) if x]
                    tasks = [t for t in (db.get("tasks") or []) if str(t.get("id") or "") in set(ids)]
                else:
                    task = next((t for t in db.get("tasks") or [] if t.get("id") == data.get("id")), None)
                    tasks = [task] if task else []
                if not tasks:
                    self._json(404, {"error": "not found"})
                    return
                gone = {str(t.get("id") or "") for t in tasks}
                snapshot = _clone(tasks)
                remember_dropped(db, tasks)
                db["tasks"] = [t for t in (db.get("tasks") or []) if str(t.get("id") or "") not in gone]
                sys_finance.ensure_dm_prepaid(db)
                names = ", ".join(str(t.get("name") or "") for t in tasks)
                db.setdefault("events", []).insert(
                    0, {"at": utc_now(), "text": f"Deleted {names}"}
                )
                ym = data.get("month") or tasks[0].get("month")
                save_db(db)
                self._json(
                    200,
                    {
                        "ok": True,
                        "drive": {"ok": True, "queued": True, "trashed": 0},
                        "excel": {"queued": True},
                        "state": db,
                    },
                )
                _spawn(_trash_then_excel, snapshot, ym)
                return
            if path == "/api/tasks/move-month":
                if sess.get("role") not in OPS_ROLES:
                    self._json(403, {"error": "only DL or LP can move a task to another month"})
                    return
                new_ym = str(data.get("month") or "").strip()
                if not re.fullmatch(r"\d{4}-\d{2}", new_ym):
                    self._json(400, {"error": "month must be YYYY-MM"})
                    return
                ids = [str(x) for x in (data.get("ids") or []) if x]
                if data.get("id"):
                    ids.append(str(data.get("id")))
                ids = list(dict.fromkeys(ids))
                tasks = [t for t in (db.get("tasks") or []) if str(t.get("id") or "") in set(ids)]
                if not tasks:
                    self._json(404, {"error": "not found"})
                    return
                snapshots = []
                moved = []
                for task in tasks:
                    old_ym = str(task.get("month") or "")
                    if old_ym == new_ym:
                        continue
                    snapshots.append(_clone(task))
                    key = excel_io._id_key(task.get("name") or "") or str(task.get("name") or "").strip()
                    siblings = [
                        row
                        for row in db.get("tasks") or []
                        if row is not task
                        and (excel_io._id_key(row.get("name") or "") or str(row.get("name") or "").strip()) == key
                    ]
                    for sib in siblings:
                        excel_io.absorb_task(task, sib)
                    if siblings:
                        gone = {str(sib.get("id") or "") for sib in siblings}
                        db["tasks"] = [row for row in db.get("tasks") or [] if str(row.get("id") or "") not in gone]
                    task["month"] = new_ym
                    task.setdefault("activity", []).append(
                        {
                            "at": utc_now(),
                            "text": f"Moved from {_month_title(old_ym)} to {_month_title(new_ym)}",
                        }
                    )
                    moved.append(task)
                excel_io.collapse_duplicate_tasks(db)
                if not moved:
                    self._json(200, {"ok": True, "moved": 0, "state": db})
                    return
                _constructor_sync_tasks(db, moved)
                save_db(db)
                self._json(
                    200,
                    {
                        "ok": True,
                        "moved": len(moved),
                        "month": new_ym,
                        "drive": {"ok": True, "queued": True},
                        "state": db,
                    },
                )
                _spawn(_move_month_then_excel, snapshots, new_ym)
                return
            if path == "/api/parse-email":
                if sess.get("role") not in OPS_ROLES:
                    self._json(403, {"error": "only Line Producer can parse shift email"})
                    return
                rows = parse_email(data.get("text") or "")
                if not rows:
                    self._json(
                        400,
                        {
                            "error": "no project lines. Example: DX-NAME_EN_30s 0.3 shift",
                            "added": 0,
                            "updated": 0,
                            "parsed": [],
                        },
                    )
                    return
                added, updated = 0, 0
                fresh = []
                packs = []
                ym = task_month(data, db)
                used = {str(t.get("id") or "") for t in db.get("tasks") or []}
                n = 1
                while f"t-new-{n}" in used:
                    n += 1
                for row in reversed(rows):
                    existing = next(
                        (t for t in db["tasks"] if str(t.get("name") or "").strip() == row["name"]),
                        None,
                    )
                    if existing:
                        existing["shifts"] = row["shifts"]
                        existing["hours"] = row["hours"]
                        existing["line"] = row["line"]
                        existing["month"] = existing.get("month") or ym
                        existing.setdefault("activity", []).append(
                            {
                                "at": utc_now(),
                                "text": (
                                    f"From hours list: {row['hours']} h"
                                    if sys_work.is_playables(existing) or sys_work.of_name(row["name"]) == sys_work.PLAYABLES
                                    else f"From shift list: {row['shifts']} shifts → {row['hours']} h"
                                ),
                            }
                        )
                        updated += 1
                        packs.append(existing)
                        continue
                    undrop_name(db, row["name"])
                    while f"t-new-{n}" in used:
                        n += 1
                    tid = f"t-new-{n}"
                    used.add(tid)
                    n += 1
                    game = "SettAI" if "SettAI" in row["name"] else ""
                    dept = sys_work.of_name(row["name"])
                    task = {
                        "id": tid,
                        "name": row["name"],
                        "line": row["line"],
                        "department": sys_work.DEPT[dept],
                        "game": game,
                        "shifts": row["shifts"],
                        "hours": row["hours"],
                        "deadline": "",
                        "urgent": False,
                        "month": ym,
                        "studioStatus": "new",
                        "mondayStatus": "Ready to Start",
                        "assigneeId": "",
                        "assigneeHours": 0,
                        "programmerId": "",
                        "programmerHours": 0,
                        "programmerHelp": [],
                        "help": [],
                        "brief": "",
                        "folderUrl": "",
                        "docUrl": "",
                        "resultUrl": "",
                        "source": "portal",
                        "activity": [
                            {
                                "at": utc_now(),
                                "text": (
                                    f"From hours list: {row['hours']} h"
                                    if dept == sys_work.PLAYABLES
                                    else f"From shift list: {row['shifts']} shifts"
                                ),
                            }
                        ],
                    }
                    db.setdefault("tasks", []).insert(0, task)
                    added += 1
                    fresh.append(task)
                    packs.append(task)
                actor_id = data.get("actorId") or ""
                for task in fresh:
                    notice_io.on_landed(db, task, actor_id)
                db.setdefault("events", []).insert(
                    0,
                    {
                        "at": utc_now(),
                        "text": f"Shift list: {added} new, {updated} hours updated",
                    },
                )
                _constructor_sync_tasks(db, packs)
                sys_finance.ensure_dm_prepaid(db)
                save_db(db)
                specs = [
                    {
                        "id": t.get("id"),
                        "name": str(t.get("name") or "").strip(),
                        "line": t.get("line") or "",
                    }
                    for t in packs
                    if str(t.get("name") or "").strip() and not str(t.get("folderUrl") or "").strip()
                ]
                self._json(
                    200,
                    {
                        "ok": True,
                        "added": added,
                        "updated": updated,
                        "parsed": rows,
                        "drive": {"ok": True, "queued": True},
                        "state": db,
                    },
                )
                def _email_files():
                    if specs:
                        fill_missing_packs(specs, ym)
                    _sync_files_bg(data.get("month") or ym, True)
                _spawn(_email_files)
                return
            if path == "/api/export-monday":
                if sess.get("role") not in OPS_ROLES:
                    self._json(403, {"error": "only Line Producer can send to the client"})
                    return
                ids = set(data.get("ids") or [])
                exported = []
                sent_tasks = []
                actor_id = data.get("actorId") or ""
                for task in db["tasks"]:
                    if task["id"] not in ids or not is_sendable(task):
                        continue
                    before = {"studioStatus": task.get("studioStatus"), "assigneeId": task.get("assigneeId")}
                    as_preview = bool(data.get("preview") or data.get("asPreview"))
                    if sys_work.is_playables(task):
                        st = sys_work.playable_norm_status(task.get("studioStatus"))
                        # Check + art → Art · Client. Check + HTML (or Send · HTML) → HTML · Client.
                        if st == "check" and not sys_work.playable_in_html(task):
                            task["studioStatus"] = "clientart"
                            task["mondayStatus"] = sys_work.studio_monday_label(task, "clientart")
                        else:
                            task["studioStatus"] = "approve"
                            task["mondayStatus"] = sys_work.studio_monday_label(task, "approve")
                            task["playableHtml"] = True
                        sys_work.touch_playable_html(task, prev=st)
                        sent_as = task["mondayStatus"]
                    elif sys_client.is_playtika(task) and as_preview:
                        task["studioStatus"] = "preview"
                        task["mondayStatus"] = sys_work.studio_monday_label(task, "preview")
                        sent_as = task["mondayStatus"]
                    else:
                        task["studioStatus"] = "approve"
                        task["mondayStatus"] = sys_work.studio_monday_label(task, "approve")
                        sent_as = task["mondayStatus"]
                    task.setdefault("activity", []).append(
                        {
                            "at": utc_now(),
                            "text": (
                                f"Sent preview: check it please + link → {sent_as}"
                                if as_preview and sys_client.is_playtika(task)
                                else f"Sent to client: check it please + link → {sent_as}"
                            ),
                        }
                    )
                    notice_io.on_task_change(db, task, before, actor_id)
                    sent_tasks.append(task)
                    exported.append(
                        {
                            "name": task["name"],
                            "reply": monday_reply(task),
                            "mondayStatus": task.get("mondayStatus") or "Client",
                        }
                    )
                if not exported:
                    self._json(
                        400,
                        {
                            "error": "Send only works on Check / Done projects",
                            "exported": [],
                            "state": db,
                        },
                    )
                    return
                db.setdefault("events", []).insert(
                    0,
                    {
                        "at": utc_now(),
                        "text": f"Sent {len(exported)} tasks to client",
                    },
                )
                _constructor_sync_tasks(db, sent_tasks)
                save_db(db)
                self._json(200, {"exported": exported, "state": db})
                return
            if path == "/api/tasks/update":
                task_id = data.get("id")
                task = next((t for t in db["tasks"] if t["id"] == task_id), None)
                if not task:
                    self._json(404, {"error": "not found"})
                    return
                before = {
                    "studioStatus": task.get("studioStatus"),
                    "assigneeId": task.get("assigneeId"),
                    "programmerId": task.get("programmerId"),
                    "motionId": task.get("motionId"),
                    "playableHtml": task.get("playableHtml"),
                    "resultUrl": task.get("resultUrl"),
                    "htmlUrl": task.get("htmlUrl"),
                    "storyboardUrl": task.get("storyboardUrl"),
                    "sequenceUrl": task.get("sequenceUrl"),
                    "sequenceReady": task.get("sequenceReady"),
                }
                nxt = data.get("studioStatus")
                role = str(sess.get("role") or "")
                actor = str(data.get("actorId") or "")
                playable = sys_work.is_playables(task)
                # Reject stale status writes before mutating — a slow Close / old tab
                # must not clobber a fresher status (Playables Art/HTML or MGX).
                if "fromStatus" in data and data.get("studioStatus") is not None:
                    if playable:
                        expected = sys_work.playable_norm_status(data.get("fromStatus"))
                        current = sys_work.playable_norm_status(before.get("studioStatus"))
                    else:
                        expected = str(data.get("fromStatus") or "new")
                        current = str(before.get("studioStatus") or "new")
                    if expected != current:
                        sess = self._session()
                        self._json(
                            409,
                            {
                                "error": "status changed on the desk — refresh and try again",
                                "task": _clone(task),
                                "acceptedStatus": task.get("studioStatus"),
                                "state": sys_employees.view_state(db, sess) if sess else db,
                            },
                        )
                        return
                allowed = sys_work.PLAY_STATUS_BY_ROLE if playable else STATUS_BY_ROLE
                if role not in allowed:
                    self._json(403, {"error": "unknown role"})
                    return
                if role == "client":
                    self._json(403, {"error": "client cannot edit tasks"})
                    return
                if role in {"designer", "art_director", "programmer"}:
                    mine = (
                        sys_work.on_playable_seat(task, actor)
                        if playable
                        else actor
                        in {
                            str(task.get("assigneeId") or ""),
                            str(task.get("motionId") or ""),
                        }
                        or any(str((row or {}).get("id") or "") == actor for row in (task.get("help") or []))
                    )
                    if not mine:
                        self._json(403, {"error": "you can only edit your own tasks"})
                        return
                    for locked in ("brief", "folderUrl", "docUrl", "assigneeId", "name", "programmerId"):
                        data.pop(locked, None)
                if playable:
                    for field in ("assigneeId", "programmerId", "motionId"):
                        if field in data and str(data.get(field) or "") != str(task.get(field) or ""):
                            if role not in {"manager", "finance"}:
                                self._json(403, {"error": "only LP can assign Playables AD / DEV / MD"})
                                return
                elif "assigneeId" in data and str(data.get("assigneeId") or "") != str(task.get("assigneeId") or ""):
                    # Playtika has no TL seat — LP/DL only. SuperPlay MGX: TL + LP/DL.
                    assign_ok = role in {"manager", "finance"} or (
                        role == "teamlead" and not sys_client.is_playtika(task)
                    )
                    if not assign_ok:
                        self._json(
                            403,
                            {
                                "error": (
                                    "only LP can assign on Playtika"
                                    if sys_client.is_playtika(task)
                                    else "only TL or LP can assign"
                                )
                            },
                        )
                        return
                for field in ("assigneeId", "programmerId", "motionId"):
                    if field not in data:
                        continue
                    wanted = str(data.get(field) or "").strip()
                    prev = str(task.get(field) or "").strip()
                    if wanted == prev:
                        continue
                    crew_err = sys_crew.allow_person(db, task, wanted, previous=prev)
                    if crew_err:
                        self._json(400, {"error": crew_err})
                        return
                if playable and "programmerId" in data:
                    wanted = str(data.get("programmerId") or "")
                    trial = dict(task)
                    if "assigneeId" in data:
                        trial["assigneeId"] = data.get("assigneeId")
                    if "studioStatus" in data:
                        trial["studioStatus"] = data.get("studioStatus")
                    if wanted and wanted != str(task.get("programmerId") or "") and not sys_work.playable_may_assign_dev(trial, role):
                        self._json(403, {"error": "Assign DEV after Art ready"})
                        return
                if playable and str(nxt or "") == sys_work.HANDOFF_NOTIFY:
                    data.pop("studioStatus", None)
                    nxt = None
                if playable and nxt and nxt != task.get("studioStatus"):
                    trial = dict(task)
                    if "sequenceUrl" in data:
                        trial["sequenceUrl"] = data.get("sequenceUrl")
                    ok, err = sys_work.playable_can_set(role, trial, nxt, actor_id=actor)
                    if not ok:
                        self._json(403, {"error": err})
                        return
                elif nxt == "approve" and nxt != task.get("studioStatus") and role not in OPS_ROLES:
                    self._json(403, {"error": "Client is set only when you Send to client"})
                    return
                if (
                    playable
                    and nxt == "approve"
                    and nxt != task.get("studioStatus")
                    and role in OPS_ROLES
                ):
                    trial = dict(task)
                    if "htmlUrl" in data:
                        trial["htmlUrl"] = data.get("htmlUrl")
                    if "resultUrl" in data:
                        trial["resultUrl"] = data.get("resultUrl")
                    if not sys_work.playable_html_url(trial):
                        self._json(400, {"error": "Paste the HTML link before HTML · Client"})
                        return
                playtika_mgx = (not playable) and sys_client.is_playtika(task)
                def _status_err(code: int, error: str):
                    # Always return state so an optimistic Preview · Client chip cannot
                    # linger on the board until the next long-poll snaps it back to WIP.
                    sess = self._session()
                    self._json(
                        code,
                        {
                            "error": error,
                            "task": _clone(task),
                            "acceptedStatus": task.get("studioStatus"),
                            "state": sys_employees.view_state(db, sess) if sess else db,
                        },
                    )

                if (
                    not playable
                    and nxt
                    and nxt != task.get("studioStatus")
                    and role not in OPS_ROLES
                ):
                    cur_st = str(task.get("studioStatus") or "new")
                    # Only LP/DL leave parked / closed / client. Playtika Preview · Client
                    # is also LP territory (MD waits for Finalize · MD).
                    locked_leave = {"paused", "cancelled", "closed", "approve"}
                    if playtika_mgx:
                        locked_leave = locked_leave | {"preview"}
                    if cur_st in locked_leave:
                        _status_err(403, f"only LP can leave {cur_st}")
                        return
                if playtika_mgx and role == "teamlead" and nxt and nxt != task.get("studioStatus"):
                    _status_err(403, "Playtika has no Team Lead seat")
                    return
                # After Finalize · MD the only MD move is WIP · MD (UI already limits chips).
                if (
                    playtika_mgx
                    and role == "designer"
                    and nxt
                    and nxt != task.get("studioStatus")
                    and str(task.get("studioStatus") or "") == "finalize"
                    and nxt != "wip"
                ):
                    _status_err(403, "from Finalize · MD set WIP · MD first")
                    return
                if nxt == "preview" and nxt != task.get("studioStatus") and role not in OPS_ROLES:
                    # Playtika MD may set Preview · Client himself (result link required below).
                    if not (playtika_mgx and role == "designer"):
                        _status_err(403, "Preview · Client is for Playtika MD or LP Send preview")
                        return
                # Playtika has no Team Lead — designer handoff is Done straight to LP.
                if playtika_mgx and role == "designer" and nxt == "tlcheck":
                    nxt = "done"
                    data["studioStatus"] = "done"
                role_statuses = (
                    PLAYTIKA_OPS_STATUSES
                    if playtika_mgx and role in OPS_ROLES
                    else (allowed.get(role) or set())
                )
                if (
                    nxt
                    and nxt != task.get("studioStatus")
                    and role in allowed
                    and nxt not in role_statuses
                    and not (playtika_mgx and role == "designer" and nxt in {"done", "preview"})
                ):
                    _status_err(403, f"{role} cannot set {nxt}")
                    return
                status_after = data["studioStatus"] if "studioStatus" in data else task.get("studioStatus")
                result_after = data["resultUrl"] if "resultUrl" in data else task.get("resultUrl")
                sequence_after = data["sequenceUrl"] if "sequenceUrl" in data else task.get("sequenceUrl")
                md_send = (
                    playable
                    and role == "designer"
                    and sys_work.playable_motion_id(task) == str(actor or "")
                    and str(nxt or "") == "check"
                    and nxt != task.get("studioStatus")
                )
                if not playable:
                    # LP/DL may set any MGX status anytime, including past months without a link.
                    if role not in OPS_ROLES:
                        if (
                            status_after == "tlcheck"
                            and not playtika_mgx
                            and not str(result_after or "").strip()
                        ):
                            _status_err(400, "paste the result link before TL Check")
                            return
                        if status_after == "done" and not str(result_after or "").strip():
                            _status_err(
                                400,
                                (
                                    "paste the result link, then Send to LP"
                                    if playtika_mgx
                                    else "paste the result link before Done"
                                ),
                            )
                            return
                        if status_after == "preview" and not str(result_after or "").strip():
                            _status_err(400, "paste the result link before Preview · Client")
                            return
                    if (
                        nxt == "done"
                        and nxt != task.get("studioStatus")
                        and task.get("studioStatus") != "tlcheck"
                        and role not in OPS_ROLES
                        and not playtika_mgx
                    ):
                        self._json(403, {"error": "Done is after TL Check"})
                        return
                elif md_send and not str(sequence_after or "").strip():
                    self._json(400, {"error": "paste the sequence link before Send to DEV"})
                    return
                elif (
                    playable
                    and status_after == "check"
                    and not md_send
                    and role not in OPS_ROLES
                ):
                    html_after = data["htmlUrl"] if "htmlUrl" in data else task.get("htmlUrl")
                    story_after = task.get("storyboardUrl")
                    # HTML loop: need html/result (storyboard alone is art, not a build).
                    # Art loop: storyboard or result. Shared Drive pack may equal storyboard.
                    html_loop = sys_work.playable_in_html(task) or sys_work.playable_norm_status(
                        task.get("studioStatus")
                    ) in {"artready", "done", "approve"}
                    if html_loop:
                        have_link = bool(str(result_after or "").strip() or str(html_after or "").strip())
                    else:
                        have_link = bool(
                            str(result_after or "").strip() or str(story_after or "").strip()
                        )
                    if not have_link:
                        self._json(
                            400,
                            {
                                "error": (
                                    "paste the HTML link, then Send to LP"
                                    if html_loop
                                    else "paste the storyboard link before Check"
                                )
                            },
                        )
                        return
                elif playable and status_after == "done" and role not in OPS_ROLES and not str(result_after or "").strip():
                    self._json(400, {"error": "paste the HTML link before Done"})
                    return
                if "hours" in data and playable:
                    if role not in {"manager", "finance"}:
                        self._json(403, {"error": "only manager or finance can edit time"})
                        return
                    try:
                        hours = float(str(data["hours"]).replace(",", "."))
                    except (TypeError, ValueError):
                        self._json(400, {"error": "hours must be a number"})
                        return
                    if hours < 0:
                        self._json(400, {"error": "hours must be 0 or more"})
                        return
                    task["hours"] = round(hours, 1)
                    task["shifts"] = 0
                    data.pop("hours", None)
                if sys_client.is_playtika(task) and not playable:
                    # Playtika bank hours come from people on the card, not a Client field.
                    data.pop("hours", None)
                if "shifts" in data:
                    if role not in {"manager", "finance"}:
                        self._json(403, {"error": "only manager or finance can edit time"})
                        return
                    if sys_client.is_playtika(task) and not playable:
                        self._json(400, {"error": "Playtika uses hours, not shifts"})
                        return
                    try:
                        shift = float(str(data["shifts"]).replace(",", "."))
                    except (TypeError, ValueError):
                        self._json(400, {"error": "shifts must be a number"})
                        return
                    if shift < 0:
                        self._json(400, {"error": "shifts must be 0 or more"})
                        return
                    task["shifts"] = shift
                    task["hours"] = hours_from_shift(shift)
                if "deadline" in data:
                    if role not in {"manager", "finance"}:
                        self._json(403, {"error": "only manager or finance can edit deadline"})
                        return
                    raw = str(data.get("deadline") or "").strip()
                    if raw and not re.match(r"^\d{4}-\d{2}-\d{2}$", raw[:10]):
                        self._json(400, {"error": "deadline must be a date"})
                        return
                    task["deadline"] = raw[:10] if raw else ""
                if "urgent" in data:
                    if role not in {"manager", "finance", "teamlead"}:
                        self._json(403, {"error": "only LP, DL or TL can mark urgent"})
                        return
                    raw_flag = data.get("urgent")
                    if isinstance(raw_flag, bool):
                        flagged = raw_flag
                    else:
                        flagged = str(raw_flag or "").strip().lower() in {"1", "true", "yes", "on"}
                    task["urgent"] = bool(flagged)
                data.pop("comments", None)
                pending_rename = ""
                if "name" in data:
                    if role not in OPS_ROLES:
                        self._json(403, {"error": "only DL or LP can rename a project"})
                        return
                    new_name = " ".join(str(data.get("name") or "").split())
                    old_name = str(task.get("name") or "").strip()
                    if not new_name:
                        self._json(400, {"error": "paste the full project name"})
                        return
                    if new_name != old_name:
                        clash = next(
                            (
                                t
                                for t in db.get("tasks") or []
                                if t.get("id") != task.get("id")
                                and str(t.get("name") or "").strip() == new_name
                            ),
                            None,
                        )
                        if clash:
                            self._json(409, {"error": "this project is already on the board"})
                            return
                        pending_rename = old_name
                        task["name"] = new_name
                        if sys_client.is_slotomania(task):
                            task["line"] = "SL"
                        elif sys_client.is_playtika(task):
                            task["line"] = sys_client.playtika_line(
                                data.get("line")
                                or sys_client.playtika_line_from_name(new_name)
                                or task.get("line")
                                or "SGH"
                            )
                        else:
                            task["line"] = drive_io.line_from_name(new_name)
                        task.setdefault("activity", []).append(
                            {"at": utc_now(), "text": f"Renamed {old_name} → {new_name}"}
                        )
                if playable:
                    data.pop("hours", None)
                    data.pop("playableHtml", None)
                    data.pop("storyboardUrl", None)
                    data.pop("sequenceReady", None)
                    seated_dev = role == "programmer" and str(task.get("programmerId") or "") == str(actor or "")
                    seated_md = role == "designer" and sys_work.playable_motion_id(task) == str(actor or "")
                    if "htmlUrl" in data and role not in OPS_ROLES and not seated_dev:
                        data.pop("htmlUrl", None)
                    if "sequenceUrl" in data and role not in OPS_ROLES and not seated_md:
                        data.pop("sequenceUrl", None)
                    if role == "programmer" and not sys_work.playable_in_html(task):
                        data.pop("resultUrl", None)
                    if role not in {"finance", "manager", "teamlead"}:
                        for key in ("assigneeHours", "programmerHours", "motionHours", "producerHours"):
                            data.pop(key, None)
                        data.pop("help", None)
                        data.pop("programmerHelp", None)
                        data.pop("motionId", None)
                    elif role != "finance":
                        data.pop("producerHours", None)
                        data.pop("studioBuffer", None)
                # Quotes, PO, hour approval, invoices — DL only. LP may see status, not write it.
                if role != "finance":
                    data.pop("poNumber", None)
                    data.pop("quoteStatus", None)
                    data.pop("quoteHours", None)
                    data.pop("quoteAmount", None)
                    data.pop("hoursApproved", None)
                if "quoteHours" in data:
                    try:
                        data["quoteHours"] = round(float(data.get("quoteHours") or 0), 1)
                    except (TypeError, ValueError):
                        self._json(400, {"error": "quote hours must be a number"})
                        return
                    if data["quoteHours"] < 0:
                        self._json(400, {"error": "quote hours must be 0 or more"})
                        return
                if "quoteAmount" in data:
                    try:
                        data["quoteAmount"] = round(float(data.get("quoteAmount") or 0), 2)
                    except (TypeError, ValueError):
                        self._json(400, {"error": "quote amount must be a number"})
                        return
                if "hoursApproved" in data:
                    data["hoursApproved"] = data.get("hoursApproved") in (True, 1, "1", "true", "yes")
                if role != "finance":
                    data.pop("crewPaid", None)
                    data.pop("crewPaidAt", None)
                if "poNumber" in data:
                    data["poNumber"] = str(data.get("poNumber") or "").strip()
                if "assigneeHours" in data and sys_client.is_playtika(task) and not playable:
                    if role not in {"manager", "finance", "teamlead"}:
                        self._json(403, {"error": "only LP can set person hours"})
                        return
                    try:
                        owned = _hours_num(data.get("assigneeHours"))
                    except (TypeError, ValueError):
                        self._json(400, {"error": "hours must be a number"})
                        return
                    if owned < 0:
                        self._json(400, {"error": "hours must be 0 or more"})
                        return
                    task["assigneeHours"] = round(owned, 1)
                    data.pop("assigneeHours", None)
                length_hours_touched = False
                pending_length_rows = None
                if "lengthHours" in data and sys_client.is_playtika(task) and not playable:
                    if role not in {"manager", "finance"}:
                        self._json(403, {"error": "only LP can set length hours"})
                        return
                    pending_length_rows = excel_io.normalize_length_rows(data.get("lengthHours") or [])
                    task["lengthHours"] = pending_length_rows
                    data.pop("lengthHours", None)
                    length_hours_touched = True
                brief_before = task.get("brief")
                for key in (
                    "studioStatus",
                    "assigneeId",
                    "assigneeHours",
                    "programmerId",
                    "programmerHours",
                    "motionId",
                    "motionHours",
                    "resultUrl",
                    "htmlUrl",
                    "sequenceUrl",
                    "brief",
                    "folderUrl",
                    "docUrl",
                    "poNumber",
                    "quoteStatus",
                    "quoteHours",
                    "quoteAmount",
                    "hoursApproved",
                ):
                    if key in data:
                        task[key] = data[key]
                # Lengths + first assign often land in one save — roll lead hours AFTER assigneeId.
                # Empty lengthHours: [] means "no breakdown, keep typed total" — never sum([]) → 0.
                if (
                    not playable
                    and sys_client.is_playtika(task)
                    and excel_io.apply_length_roll_to_lead(task, pending_length_rows)
                ):
                    data.pop("assigneeHours", None)
                elif (
                    not playable
                    and sys_client.is_playtika(task)
                    and pending_length_rows is None
                    and "assigneeId" in data
                    and excel_io.length_rows_override_total(task.get("lengthHours") or [])
                    and str(task.get("assigneeId") or "").strip()
                ):
                    # Assignee changed while lengths already on the card — keep lead = sum(lengths).
                    task["assigneeHours"] = excel_io.length_rows_total(
                        excel_io.normalize_length_rows(task.get("lengthHours") or [])
                    )
                if playable:
                    task["assigneeId"] = sys_work.ad_id(task, db.get("people") or [])
                brief_changed = "brief" in data and str(task.get("brief") or "") != str(brief_before or "")
                pending_brief = bool(
                    brief_changed
                    and (str(task.get("source") or "") == "portal" or task.get("docUrl"))
                )
                if "help" in data:
                    if role not in {"manager", "finance", "teamlead"}:
                        self._json(403, {"error": "only TL or LP can split hours"})
                        return
                    help_rows = []
                    for row in data.get("help") or []:
                        pid = str((row or {}).get("id") or "").strip()
                        lengths = excel_io.normalize_length_rows((row or {}).get("lengthHours") or [])
                        try:
                            hours = _hours_num((row or {}).get("hours"))
                        except (TypeError, ValueError):
                            self._json(400, {"error": "help hours must be a number"})
                            return
                        if lengths:
                            hours = excel_io.length_rows_total(lengths)
                        if not pid or hours <= 0:
                            continue
                        item = {"id": pid, "hours": round(hours, 1)}
                        if lengths:
                            item["lengthHours"] = lengths
                            length_hours_touched = True
                        help_rows.append(item)
                    who = str(task.get("assigneeId") or "")
                    given = sum(row["hours"] for row in help_rows if row["id"] != who)
                    if not playable and sys_client.is_playtika(task):
                        # Playtika helpers are not capped against a Client field.
                        pass
                    elif not playable:
                        total = excel_io.client_hours(task)
                        if given > total + 0.001:
                            self._json(400, {"error": "help hours cannot exceed the client hours"})
                            return
                    prev_help = {
                        str((row or {}).get("id") or "").strip()
                        for row in (task.get("help") or [])
                        if isinstance(row, dict)
                    }
                    for row in help_rows:
                        prev = row["id"] if row["id"] in prev_help else ""
                        crew_err = sys_crew.allow_person(db, task, row["id"], previous=prev)
                        if crew_err:
                            self._json(400, {"error": crew_err})
                            return
                    task["help"] = help_rows
                if "programmerHelp" in data:
                    if role not in {"manager", "finance", "teamlead"}:
                        self._json(403, {"error": "only TL or LP can split hours"})
                        return
                    prog_rows = []
                    seen = set()
                    who_dev = str(task.get("programmerId") or "")
                    for row in data.get("programmerHelp") or []:
                        pid = str((row or {}).get("id") or "").strip()
                        try:
                            hours = _hours_num((row or {}).get("hours"))
                        except (TypeError, ValueError):
                            self._json(400, {"error": "help hours must be a number"})
                            return
                        if not pid or pid == who_dev or hours <= 0 or pid in seen:
                            continue
                        seen.add(pid)
                        prog_rows.append({"id": pid, "hours": round(hours, 1)})
                    prev_prog = {
                        str((row or {}).get("id") or "").strip()
                        for row in (task.get("programmerHelp") or [])
                        if isinstance(row, dict)
                    }
                    for row in prog_rows:
                        prev = row["id"] if row["id"] in prev_prog else ""
                        crew_err = sys_crew.allow_person(db, task, row["id"], previous=prev)
                        if crew_err:
                            self._json(400, {"error": crew_err})
                            return
                    task["programmerHelp"] = prog_rows
                crew_ids = {p["id"] for p in excel_io.designers(db)}
                if playable:
                    crew_ids |= {
                        p["id"]
                        for p in db.get("people") or []
                        if p.get("role") in sys_work.PLAY_CREW
                    }
                excel_io.normalize_help(task, crew_ids)
                if not playable and sys_client.is_playtika(task):
                    # Bank Used = sum of every MD (lengths roll into that MD).
                    task["hours"] = excel_io.client_hours(task)
                    task["shifts"] = 0
                if playable:
                    if role == "finance" and "studioBuffer" in data:
                        try:
                            buf = float(str(data.get("studioBuffer") or "0").replace(",", "."))
                        except (TypeError, ValueError):
                            self._json(400, {"error": "studio buffer must be a number"})
                            return
                        if buf < 0:
                            self._json(400, {"error": "studio buffer must be 0 or more"})
                            return
                        task["studioBuffer"] = round(buf, 1)
                    sys_work.attach_studio_buffer(task)
                if playable:
                    st = sys_work.playable_norm_status(task.get("studioStatus"))
                    task["studioStatus"] = st
                    if st in sys_work.PLAY_STATUS:
                        task["mondayStatus"] = sys_work.studio_monday_label(task, st)
                    art_bounce = bool(data.get("artBounce")) and role in {"manager", "finance"}
                    md_wip = bool(data.get("mdWip")) and role in {"manager", "finance"}
                    html_wip = bool(data.get("htmlWip")) and role in {"manager", "finance"}
                    both_fix = bool(data.get("bothFix")) and role in {"manager", "finance"}
                    if md_wip and st == "wip" and not sys_work.playable_motion_id(task):
                        self._json(400, {"error": "assign MD in Who · hours first"})
                        return
                    status_changed = sys_work.playable_norm_status(
                        before.get("studioStatus")
                    ) != st
                    # Who/hours/urgent saves must not re-derive Art↔HTML from a stale
                    # statusLog (LP often has the card open — that used to wipe HTML).
                    if art_bounce or html_wip or md_wip or both_fix or status_changed:
                        sys_work.touch_playable_html(
                            task,
                            prev=before.get("studioStatus"),
                            force_art=art_bounce and not both_fix,
                            # Lead MD hours = sum of that MD's length rows when lengths exist.
                            force_html=bool(html_wip or md_wip or both_fix),
                        )
                    if both_fix and st == "revision":
                        task["playableHtml"] = True
                        task["playableBothFix"] = True
                        if sys_work.playable_motion_id(task):
                            sys_work.mark_playable_sequence_ready(task)
                        task["mondayStatus"] = "Need Fixing · Art/HTML"
                    elif md_wip and st == "wip":
                        task["playableHtml"] = True
                        sys_work.clear_playable_sequence_ready(task)
                        # Fresh sequence required — stale URL must not unlock Send to DEV.
                        task["sequenceUrl"] = ""
                    elif html_wip and st in {"wip", "check", "revision"}:
                        task["playableHtml"] = True
                        if st == "wip":
                            sys_work.mark_playable_sequence_ready(task)
                    if st == "revision" and (art_bounce or html_wip) and not both_fix:
                        sys_work.clear_playable_both_fix(task)
                        task["mondayStatus"] = sys_work.studio_monday_label(task, st)
                elif nxt or task.get("studioStatus"):
                    # MGX / Playtika — same chip words as the board (no bare Done / Senior Approval).
                    mon = sys_work.studio_monday_label(task, task.get("studioStatus"))
                    if mon:
                        task["mondayStatus"] = mon
                sys_work.touch_link_stamps(
                    task,
                    before,
                    handed=bool(data.get("handed")),
                    now=utc_now(),
                )
                if str(task.get("studioStatus") or "") in {"closed", "cancelled"}:
                    task["urgent"] = False
                note = data.get("note")
                if note:
                    task.setdefault("activity", []).append({"at": utc_now(), "text": note})
                notice_io.on_task_change(
                    db,
                    task,
                    before,
                    data.get("actorId") or "",
                    handed=bool(data.get("handed")),
                )
                money = length_hours_touched or any(
                    key in data
                    for key in (
                        "assigneeId",
                        "shifts",
                        "hours",
                        "help",
                        "assigneeHours",
                        "programmerId",
                        "programmerHours",
                        "programmerHelp",
                        "motionId",
                        "motionHours",
                        "studioBuffer",
                    )
                )
                _constructor_sync_task(db, task)
                sys_finance.ensure_dm_prepaid(db)
                save_db(db)
                sess = self._session()
                self._json(
                    200,
                    {
                        "task": _clone(task),
                        "acceptedStatus": task.get("studioStatus"),
                        "state": sys_employees.view_state(db, sess) if sess else db,
                        "drive": {"ok": True, "queued": bool(pending_rename or pending_brief)},
                    },
                )
                if pending_rename or pending_brief:
                    _spawn(
                        _rename_then_excel,
                        pending_rename,
                        _clone(task),
                        task.get("month"),
                        pending_brief,
                        money,
                    )
                else:
                    _spawn(_sync_files_bg, task.get("month"), money)
                return
            if path == "/api/tasks/comment":
                role = str(sess.get("role") or "")
                if role not in COMMENT_ROLES:
                    self._json(403, {"error": "only LP or TL can add client notes"})
                    return
                data.pop("brief", None)
                data.pop("comments", None)
                task = next((t for t in db["tasks"] if t["id"] == data.get("id")), None)
                if not task:
                    self._json(404, {"error": "not found"})
                    return
                brief_before = task.get("brief")
                delete_id = str(data.get("deleteId") or "").strip()
                if delete_id:
                    rows = list(task.get("comments") or [])
                    found = next((row for row in rows if row.get("id") == delete_id), None)
                    if not found:
                        self._json(404, {"error": "note not found"})
                        return
                    if found.get("source") == "monday":
                        self._json(400, {"error": "Monday notes stay until the Monday sync"})
                        return
                    task["comments"] = [row for row in rows if row.get("id") != delete_id]
                    drive_err = drive_io.drop_comment_from_drive(task, found)
                    if drive_err:
                        print(f"[drive] comment delete {found.get('id')}: {drive_err}", flush=True)
                    before = {
                        "studioStatus": task.get("studioStatus"),
                        "assigneeId": task.get("assigneeId"),
                        "programmerId": task.get("programmerId"),
                        "motionId": task.get("motionId"),
                        "playableHtml": task.get("playableHtml"),
                        "sequenceUrl": task.get("sequenceUrl"),
                        "sequenceReady": task.get("sequenceReady"),
                    }
                    if sys_work.undo_client_note_bounce(task):
                        notice_io.on_task_change(
                            db, task, before, str(data.get("actorId") or "")
                        )
                    _constructor_sync_task(db, task)
                    save_db(db)
                    out = {"task": task, "state": db}
                    if drive_err:
                        out["drive"] = {"ok": False, "error": drive_err}
                    self._json(200, out)
                    return
                edit_id = str(data.get("editId") or "").strip()
                if edit_id:
                    rows = list(task.get("comments") or [])
                    found = next((row for row in rows if row.get("id") == edit_id), None)
                    if not found:
                        self._json(404, {"error": "note not found"})
                        return
                    if found.get("source") == "monday":
                        self._json(400, {"error": "Monday notes stay until the Monday sync"})
                        return
                    text = str(data.get("body") or "").strip()
                    extra = data.get("attachments") or []
                    incoming = [
                        item
                        for item in extra
                        if isinstance(item, dict) and item.get("data")
                    ]
                    if not text and not (found.get("attachments") or []) and not incoming:
                        self._json(400, {"error": "paste client text"})
                        return
                    file_err = append_comment_files(task, found, extra)
                    if file_err:
                        self._json(400, {"error": file_err})
                        return
                    actor_id = str(data.get("actorId") or "").strip()
                    prev_mentions = {
                        str(x).strip()
                        for x in (found.get("notifyIds") or [])
                        if str(x or "").strip()
                    }
                    mention_ids = playable_mention_ids(task, data.get("toIds"), actor_id)
                    found["body"] = text
                    found["editedAt"] = utc_now()
                    if mention_ids:
                        found["notifyIds"] = mention_ids
                    elif "notifyIds" in found:
                        found.pop("notifyIds", None)
                    drive_err = push_comment_to_drive(task, found)
                    if drive_err:
                        print(f"[drive] comment edit {found.get('id')}: {drive_err}", flush=True)
                    _constructor_sync_task(db, task)
                    fresh_mentions = [pid for pid in mention_ids if pid not in prev_mentions]
                    if fresh_mentions:
                        preview = " ".join(text.split())[:140]
                        notice_io.emit(
                            db,
                            "task.mention",
                            actor_id=actor_id,
                            task=task,
                            payload={
                                "preview": preview,
                                "actionLabel": "@ Ping",
                            },
                            audience_ids=fresh_mentions,
                        )
                    save_db(db)
                    out = {"comment": found, "task": task, "state": db}
                    if drive_err:
                        out["drive"] = {"ok": False, "error": drive_err}
                    self._json(200, out)
                    return
                comment = make_comment(
                    db,
                    actor_id=str(data.get("actorId") or ""),
                    body=data.get("body") or "",
                    source=str(data.get("source") or "manual"),
                    monday_id=str(data.get("mondayId") or ""),
                    extra=data.get("attachments") or [],
                    task=task,
                )
                if isinstance(comment, str):
                    self._json(400, {"error": comment})
                    return
                comment["driveIndex"] = next_comment_index(task)
                if sys_work.is_playables(task):
                    comment["loop"] = sys_work.comment_loop_key(data.get("loop"), task)
                actor_id = str(data.get("actorId") or "").strip()
                mention_ids = playable_mention_ids(task, data.get("toIds"), actor_id)
                if mention_ids:
                    comment["notifyIds"] = mention_ids
                task.setdefault("comments", []).append(comment)
                if task.get("brief") != brief_before:
                    task["brief"] = brief_before
                if str(comment.get("source") or "manual") != "monday":
                    before = {
                        "studioStatus": task.get("studioStatus"),
                        "assigneeId": task.get("assigneeId"),
                        "programmerId": task.get("programmerId"),
                        "motionId": task.get("motionId"),
                        "playableHtml": task.get("playableHtml"),
                        "sequenceUrl": task.get("sequenceUrl"),
                        "sequenceReady": task.get("sequenceReady"),
                    }
                    loop_now = sys_work.comment_loop_key(comment.get("loop"))
                    force_both = loop_now == "both"
                    force_art = loop_now == "art"
                    if sys_work.apply_client_note_bounce(
                        task, role, force_art=force_art, force_both=force_both
                    ):
                        notice_io.on_task_change(
                            db, task, before, actor_id
                        )
                if not drive_io.studio_pack_folder_id(task):
                    try:
                        drive_io.ensure_live_pack(
                            db, task, task.get("month") or db.get("meta", {}).get("month")
                        )
                    except drive_io.DriveError as e:
                        print(f"[drive] comment pack: {e}", flush=True)
                drive_err = push_comment_to_drive(task, comment)
                if drive_err:
                    print(f"[drive] comment {comment.get('id')}: {drive_err}", flush=True)
                preview = " ".join(str(comment.get("body") or "").split())[:140]
                if not preview:
                    preview = "New note under the brief"
                loop_key = sys_work.comment_loop_key(comment.get("loop"), task) if sys_work.is_playables(task) else ""
                if loop_key == "both":
                    action_label = "Note · Art + HTML"
                elif loop_key == "html":
                    action_label = "Note · HTML"
                elif loop_key == "art":
                    action_label = "Note · Art"
                else:
                    action_label = "Note"
                # Wake the whole seated crew (AD+DEV+MD), not only the active loop seat.
                comment_audience = None
                if sys_work.is_playables(task):
                    comment_audience = sys_work.playable_crew_ids(task) or sys_work.playable_work_ids(task) or None
                notice_io.emit(
                    db,
                    "task.comment",
                    actor_id=actor_id,
                    task=task,
                    payload={
                        "preview": preview,
                        "loop": loop_key,
                        "actionLabel": action_label,
                    },
                    audience_ids=comment_audience,
                )
                # Monday-style @: also fire a direct @ Ping for named seats.
                if mention_ids:
                    notice_io.emit(
                        db,
                        "task.mention",
                        actor_id=actor_id,
                        task=task,
                        payload={
                            "preview": preview,
                            "actionLabel": "@ Ping",
                        },
                        audience_ids=mention_ids,
                    )
                _constructor_sync_task(db, task)
                save_db(db)
                out = {"comment": comment, "task": task, "state": db}
                if drive_err:
                    out["drive"] = {"ok": False, "error": drive_err}
                self._json(200, out)
                return
            if path == "/api/tasks/ping":
                role = str(sess.get("role") or "")
                if role not in PING_ROLES:
                    self._json(403, {"error": "studio seats only"})
                    return
                task = next((t for t in db["tasks"] if t["id"] == data.get("id")), None)
                if not task:
                    self._json(404, {"error": "not found"})
                    return
                if not sys_work.is_playables(task):
                    self._json(400, {"error": "@ ping is for Playables cards"})
                    return
                actor_id = str(data.get("actorId") or "").strip()
                to_ids = playable_mention_ids(task, data.get("toIds"), actor_id)
                if not to_ids:
                    self._json(400, {"error": "pick someone seated on this card"})
                    return
                text = str(data.get("body") or "").strip() or "Ping on the card"
                comment = make_comment(
                    db,
                    actor_id=actor_id,
                    body=text,
                    source="ping",
                    task=task,
                )
                if isinstance(comment, str):
                    self._json(400, {"error": comment})
                    return
                comment["notifyIds"] = to_ids
                task.setdefault("comments", []).append(comment)
                preview = " ".join(text.split())[:140]
                notice_io.emit(
                    db,
                    "task.mention",
                    actor_id=actor_id,
                    task=task,
                    payload={
                        "preview": preview,
                        "actionLabel": "@ Ping",
                    },
                    audience_ids=to_ids,
                )
                save_db(db)
                self._json(200, {"ok": True, "comment": comment, "task": task, "state": db})
                return
            if path == "/api/meta/update":
                if sess.get("role") != "finance":
                    self._json(403, {"error": "only finance can edit rates"})
                    return
                meta = db.setdefault("meta", {})
                try:
                    if "clientRateUsd" in data:
                        rate = parse_money(data.get("clientRateUsd"))
                        if rate is None:
                            self._json(400, {"error": "Superplay rate must be 0 or more"})
                            return
                        meta["clientRateUsd"] = rate
                    if "designerRateUsd" in data:
                        rate = parse_money(data.get("designerRateUsd"))
                        if rate is None:
                            self._json(400, {"error": "pay rate must be 0 or more"})
                            return
                        meta["designerRateUsd"] = rate
                    if "taxPct" in data:
                        try:
                            meta["taxPct"] = parse_tax(data.get("taxPct"))
                        except ValueError as e:
                            self._json(400, {"error": str(e)})
                            return
                    if "nbuRate" in data:
                        rate = parse_money(data.get("nbuRate"))
                        if rate is None or rate <= 0:
                            self._json(400, {"error": "NBU rate must be more than 0"})
                            return
                        meta["nbuRate"] = rate
                except (TypeError, ValueError):
                    self._json(400, {"error": "rates must be numbers, 0 or more"})
                    return
                save_db(db)
                self._json(200, {"meta": meta, "state": db})
                if "taxPct" in data or "nbuRate" in data:
                    _spawn(
                        _sync_files_bg,
                        data.get("month") or db.get("meta", {}).get("month") or "2026-10",
                        True,
                    )
                return
            if path == "/api/playtika/bank":
                role = str(sess.get("role") or "")
                if role != "finance":
                    self._json(403, {"error": "only DL can edit Playtika quotes, invoices, and the hour bank"})
                    return
                meta = db.setdefault("meta", {})
                try:
                    if "orders" in data:
                        orders = list(data.get("orders") or [])
                        sys_finance.playtika.set_orders(
                            meta,
                            orders,
                            warn_below=data.get("warnBelow"),
                        )
                    elif "hours" in data:
                        sys_finance.playtika.add_order(
                            meta,
                            data.get("hours"),
                            note=str(data.get("note") or ""),
                            kind=str(data.get("kind") or "order"),
                            invoice=str(data.get("invoice") or ""),
                        )
                        if data.get("warnBelow") is not None:
                            sys_finance.playtika.ensure(meta)["warnBelow"] = float(data.get("warnBelow"))
                    else:
                        self._json(400, {"error": "send orders[] or hours to credit the bank"})
                        return
                except ValueError as e:
                    self._json(400, {"error": str(e)})
                    return
                save_db(db)
                month = data.get("month") or meta.get("month") or ""
                snap = sys_finance.playtika.snapshot(db, month)
                if role != "finance":
                    snap = sys_finance.playtika.hours_public(snap)
                self._json(
                    200,
                    {
                        "playtikaBank": snap,
                        "state": db,
                    },
                )
                return
            if path == "/api/crew":
                role = str(sess.get("role") or "")
                if role not in sys_crew.EDITOR_ROLES:
                    self._json(403, {"error": "only LP or DL can edit crew"})
                    return
                try:
                    saved = sys_crew.apply(db, data.get("rows"))
                except ValueError as e:
                    self._json(400, {"error": str(e)})
                    return
                save_db(db)
                state = auth_io.attach_pins(db) if role == "finance" else auth_io.view_state(db, sess)
                self._json(
                    200,
                    {
                        "crews": saved,
                        "crewOn": bool((db.get("meta") or {}).get("crewOn")),
                        "state": state,
                    },
                )
                return
            if path == "/api/people/update":
                if sess.get("role") != "finance":
                    self._json(403, {"error": "only finance can edit the team"})
                    return
                items = data.get("people")
                if not items:
                    item = {"id": data.get("id")}
                    if "name" in data:
                        item["name"] = data.get("name")
                    if "rateUsd" in data:
                        item["rateUsd"] = data.get("rateUsd")
                    if "job" in data:
                        item["job"] = data.get("job")
                    if "pin" in data:
                        item["pin"] = data.get("pin")
                    items = [item]
                planned = {p["id"]: p.get("role") for p in db["people"]}
                job_changes = False
                for item in items:
                    person = next((p for p in db["people"] if p["id"] == item.get("id")), None)
                    if not person or "job" not in item or item.get("job") is None:
                        continue
                    nxt = str(item.get("job") or "").strip()
                    if nxt not in CREW_JOBS or person.get("role") not in CREW_JOBS:
                        self._json(400, {"error": "only Motion design and Team Lead can switch"})
                        return
                    planned[person["id"]] = nxt
                    job_changes = True
                if job_changes and not any(role == "teamlead" for role in planned.values()):
                    self._json(400, {"error": "keep at least one Team Lead"})
                    return
                updated = []
                for item in items:
                    person = next((p for p in db["people"] if p["id"] == item.get("id")), None)
                    if not person:
                        continue
                    if "name" in item and item.get("name") is not None:
                        name = str(item.get("name") or "").strip()
                        if not name:
                            self._json(400, {"error": "name cannot be empty"})
                            return
                        person["name"] = name
                    if "rateUsd" in item:
                        try:
                            rate = parse_money(item.get("rateUsd"))
                        except (TypeError, ValueError):
                            self._json(400, {"error": "pay rate must be a number, 0 or more"})
                            return
                        if rate is None:
                            person.pop("rateUsd", None)
                        else:
                            person["rateUsd"] = rate
                    if "rates" in item and isinstance(item.get("rates"), dict):
                        rates = person.setdefault("rates", {})
                        for key, raw in item.get("rates").items():
                            d = sys_work.norm_dir(key)
                            if d not in sys_work.DIRECTIONS:
                                continue
                            try:
                                rate = parse_money(raw)
                            except (TypeError, ValueError):
                                self._json(400, {"error": "pay rate must be a number, 0 or more"})
                                return
                            if rate is None:
                                rates.pop(d, None)
                            else:
                                rates[d] = rate
                    if "job" in item and item.get("job") is not None:
                        err = apply_person_job(db, person, item.get("job"), check_last=False)
                        if err:
                            self._json(400, {"error": err})
                            return
                    for key in ("legalName", "bank", "phone", "taxId", "email"):
                        if key in item and item.get(key) is not None:
                            person[key] = str(item.get(key) or "").strip()
                    if "bankCard" in item and item.get("bankCard") is not None:
                        person["bankCard"] = sys_employees.normalize_bank_card(item.get("bankCard"))
                    if "iban" in item and item.get("iban") is not None:
                        person["iban"] = sys_employees.normalize_iban(item.get("iban"))
                    if "fop" in item and isinstance(item.get("fop"), dict):
                        # Board is source of truth for FOP profile; Excel only mirrors pay sheet.
                        cur = dict(person.get("fop") or {}) if isinstance(person.get("fop"), dict) else {}
                        incoming = item.get("fop") or {}
                        for key, raw in incoming.items():
                            if key == "enabled":
                                cur["enabled"] = bool(raw)
                            elif key == "actSeq":
                                try:
                                    cur["actSeq"] = max(0, int(raw))
                                except (TypeError, ValueError):
                                    pass
                            elif key == "rateUsd":
                                try:
                                    rate = parse_money(raw)
                                except (TypeError, ValueError):
                                    self._json(400, {"error": "FOP rate must be a number, 0 or more"})
                                    return
                                if rate is None:
                                    cur.pop("rateUsd", None)
                                else:
                                    cur["rateUsd"] = rate
                            elif key == "seat":
                                seat = str(raw or "").strip().upper()
                                if seat in {"AD", "DEV", "LP", "SOUND", "MD"}:
                                    cur["seat"] = seat
                            else:
                                cur[key] = str(raw or "").strip()
                        person["fop"] = cur
                    if "leadTeam" in item or "leadScopes" in item:
                        if (db.get("meta") or {}).get("crewOn"):
                            # Crew is the source of truth once it has been saved.
                            pass
                        else:
                            if str(person.get("role") or "") != "teamlead":
                                self._json(400, {"error": "lead team/scopes only on Team Lead"})
                                return
                            sys_employees.set_lead_fields(
                                person,
                                team=item["leadTeam"] if "leadTeam" in item else None,
                                scopes=item["leadScopes"] if "leadScopes" in item else None,
                            )
                    if "pin" in item and item.get("pin") is not None:
                        err = sys_employees.set_person_pin(db.get("people") or [], person["id"], item.get("pin"))
                        if err:
                            self._json(400, {"error": err})
                            return
                    updated.append(person)
                if not updated and data.get("id"):
                    self._json(404, {"error": "not found"})
                    return
                save_db(db)
                self._json(200, {"people": updated, "state": auth_io.attach_pins(db)})
                _spawn(_sync_files_bg, db.get("meta", {}).get("month"), True)
                return
            if path == "/api/people/add":
                if sess.get("role") != "finance":
                    self._json(403, {"error": "only finance can add people"})
                    return
                job = data.get("job") or "designer"
                if job == "client":
                    self._json(
                        400,
                        {"error": "client logins belong in Studio · Clients, not Team"},
                    )
                    return
                labels = {
                    "designer": "Designer",
                    "teamlead": "Team lead",
                    "manager": "Manager",
                    "finance": "Finance",
                    "art_director": "Art Director",
                    "programmer": "Programmer",
                }
                if job not in labels:
                    self._json(400, {"error": "unknown role"})
                    return
                existing = {p["id"] for p in db["people"]}
                n = 1
                while True:
                    pid = job if n == 1 else f"{job}{n}"
                    if pid not in existing:
                        break
                    n += 1
                palette = {
                    "designer": ["#00c875", "#579bfc", "#ff5ac4", "#fdab3d", "#9d50dd", "#00c2e0", "#bb3354"],
                    "teamlead": ["#fdab3d", "#e67e22"],
                    "manager": ["#FFD9A8", "#FFC98A"],
                    "finance": ["#0073ea", "#0059b3"],
                    "art_director": ["#C9A0DC", "#7ED4C2", "#a25ddc"],
                    "programmer": ["#8AA2FF", "#579bfc", "#00c2e0"],
                }[job]
                count = len([p for p in db["people"] if p.get("role") == job])
                person = {
                    "id": pid,
                    "name": labels[job] if n == 1 else f"{labels[job]} {n}",
                    "role": job,
                    "color": palette[count % len(palette)],
                    "payOrder": next_pay_order(db),
                }
                if job in JOB_TITLES:
                    person["jobTitle"] = JOB_TITLES[job]
                if job == "manager":
                    person["rateUsd"] = 5
                    person["directions"] = [sys_work.MGX, sys_work.PLAYABLES]
                    person["rates"] = {sys_work.MGX: 5, sys_work.PLAYABLES: 7}
                elif job in {"designer", "teamlead"}:
                    person["rateUsd"] = 15
                    person["directions"] = [sys_work.MGX]
                    person["rates"] = {sys_work.MGX: 15}
                elif job in {"art_director", "programmer"}:
                    person["rateUsd"] = 15
                    person["directions"] = [sys_work.PLAYABLES]
                    person["rates"] = {sys_work.PLAYABLES: 15}
                db["people"].append(person)
                save_db(db)
                self._json(200, {"person": person, "state": auth_io.attach_pins(db)})
                if job in {"designer", "teamlead", "manager", "art_director", "programmer"}:
                    _spawn(_sync_files_bg, db.get("meta", {}).get("month"), True)
                return
            if path == "/api/people/delete":
                if sess.get("role") != "finance":
                    self._json(403, {"error": "only finance can delete people"})
                    return
                pid = data.get("id")
                person = next((p for p in db["people"] if p["id"] == pid), None)
                if not person:
                    self._json(404, {"error": "not found"})
                    return
                if pid == data.get("actorId"):
                    self._json(400, {"error": "you cannot delete yourself"})
                    return
                if person.get("role") == "finance" and sum(
                    1 for p in db["people"] if p.get("role") == "finance"
                ) <= 1:
                    self._json(400, {"error": "keep at least one finance login"})
                    return
                if person.get("role") == "client":
                    self._json(
                        400,
                        {"error": "client logins belong in Studio · Clients, not Team"},
                    )
                    return
                held = [t for t in db["tasks"] if t.get("assigneeId") == pid]
                if held and "reassignTo" not in data:
                    self._json(
                        409,
                        {
                            "error": "this person still has projects — choose who takes them",
                            "count": len(held),
                        },
                    )
                    return
                dest = data.get("reassignTo", "")
                if dest == pid:
                    self._json(400, {"error": "cannot move projects onto the person being deleted"})
                    return
                if dest and not any(p["id"] == dest for p in db["people"]):
                    self._json(400, {"error": "move-to person not found"})
                    return
                actor_id = data.get("actorId") or ""
                for task in db["tasks"]:
                    help_rows = [
                        row for row in (task.get("help") or []) if (row or {}).get("id") != pid
                    ]
                    if dest and task.get("assigneeId") == dest:
                        help_rows = [row for row in help_rows if (row or {}).get("id") != dest]
                    task["help"] = help_rows
                    prog_help = [
                        row for row in (task.get("programmerHelp") or []) if (row or {}).get("id") != pid
                    ]
                    if dest and task.get("programmerId") == dest:
                        prog_help = [row for row in prog_help if (row or {}).get("id") != dest]
                    task["programmerHelp"] = prog_help
                    if task.get("programmerId") == pid:
                        task["programmerId"] = dest if dest else ""
                for task in held:
                    before = {"assigneeId": pid, "studioStatus": task.get("studioStatus")}
                    task["assigneeId"] = dest
                    if dest:
                        task["help"] = [
                            row for row in (task.get("help") or []) if (row or {}).get("id") != dest
                        ]
                    task.setdefault("activity", []).append(
                        {
                            "at": utc_now(),
                            "text": (
                                f"Moved from deleted person to {dest or 'unassigned'}"
                            ),
                        }
                    )
                    if dest:
                        notice_io.on_task_change(db, task, before, actor_id)
                db["people"] = [p for p in db["people"] if p["id"] != pid]
                sys_employees.drop_person_pin(pid)
                # Adaptive seats: clear any leftover references through constructor.
                _constructor_sync_tasks(db, db.get("tasks") or [])
                save_db(db)
                self._json(200, {"deleted": pid, "reassigned": len(held), "state": auth_io.attach_pins(db)})
                _spawn(_sync_files_bg, db.get("meta", {}).get("month"), True)
                return
            if path == "/api/notices/read":
                person_id = data.get("personId") or ""
                notice_io.ensure(db)
                if data.get("all"):
                    notice_io.ack(db, person_id, all_mine=True)
                elif data.get("taskId"):
                    notice_io.ack(db, person_id, task_id=data.get("taskId"))
                else:
                    notice_io.ack(db, person_id, ids=list(data.get("ids") or []))
                save_db(db)
                self._json(200, {"state": db})
                return
        self._json(404, {"error": "unknown endpoint"})


def _missing_playable_pack_specs(db: dict, ym: str) -> list[dict]:
    now = datetime.now(timezone.utc).strftime("%Y-%m")
    specs = []
    for task in db.get("tasks") or []:
        if not sys_work.is_playables(task):
            continue
        if sys_client.is_slotomania(task):
            continue
        month = str(task.get("month") or ym)
        if sys_work.playable_norm_status(task.get("studioStatus")) == "closed":
            continue
        name = str(task.get("name") or "").strip()
        if not name:
            continue
        has_folder = bool(str(task.get("folderUrl") or "").strip())
        if month not in {ym, now}:
            continue
        if has_folder and month != now:
            continue
        line = task.get("line")
        if sys_client.is_playtika(task):
            line = sys_client.line_of(task)
        else:
            line = drive_io.line_from_name(name) or line
        specs.append(
            {
                "id": task.get("id"),
                "name": name,
                "line": line,
                "month": month,
                "clientId": sys_client.of_task(task),
                "department": task.get("department") or "",
            }
        )
    return specs


def _repair_playtika_sgh_bg() -> None:
    try:
        with LOCK:
            db = load_db()
            out = drive_io.repair_playtika_sgh_packs(db)
            if out.get("ok") and out.get("moved"):
                save_db(db)
                print(f"[drive] playtika SGH repair moved {len(out.get('moved') or [])}", flush=True)
            elif not out.get("ok"):
                print(f"[drive] playtika SGH repair: {out.get('error')}", flush=True)
    except Exception as e:
        print(f"[drive] playtika SGH repair: {e}", flush=True)


def _refresh_runtime_paths() -> None:
    """Re-read public/db/port and canary workbook paths after hosted defaults."""
    global PUBLIC, PORT, DB_PATH
    PUBLIC = board_env.public_dir()
    PORT = board_env.port()
    DB_PATH = board_env.db_path()
    import finance_io as finance_mod
    import playables_io as play_mod

    excel_io.XLSX_PATH = board_env.mgx_xlsx_path()
    play_mod.XLSX_PATH = board_env.plbl_xlsx_path()
    sys_work.XLSX_PATH = play_mod.XLSX_PATH
    finance_mod.CALC_PATH = board_env.finance_dir() / "SUPERPLAY_MGX_Calculator.xlsx"
    finance_mod.PLAY_CALC_PATH = board_env.finance_dir() / "SUPERPLAY_Playable_Calculator.xlsx"
    finance_mod.SLOTO_CALC_PATH = board_env.finance_dir() / "SLOTOMANIA_Calculator.xlsx"
    sys_finance.CALC_PATH = finance_mod.CALC_PATH
    sys_finance.PLAY_CALC_PATH = finance_mod.PLAY_CALC_PATH
    sys_finance.SLOTO_CALC_PATH = finance_mod.SLOTO_CALC_PATH
    mirror_io.ORIGIN_XLSX = board_env.mirror_xlsx_path()
    mirror_io.FOLDERS_PATH = (
        board_env.canary_data_dir() / "mirror" / "live_folders.json"
        if board_env.canary_on()
        else ROOT / "data" / "mirror" / "live_folders.json"
    )
    mirror_io.BUFFER_XLSX = excel_io.XLSX_PATH
    board_env.seed_canary_workbooks()


def _seed_published_db() -> None:
    """Published pack has no gitignored db. Copy the seed once if the file is missing."""
    if not board_env.published_on() or DB_PATH.exists():
        return
    import subprocess
    import sys

    subprocess.check_call(
        [sys.executable, str(ROOT / "tools" / "prep_canary_desk.py")],
        cwd=str(ROOT),
    )


def main() -> None:
    global PORT, DB_PATH
    board_env.assert_mirror_isolated()
    board_env.apply_hosted_defaults()
    _refresh_runtime_paths()
    _seed_published_db()
    db = load_db()
    play_stats = _refresh_playables(db)
    ym = str((db.get("meta") or {}).get("month") or "2026-10")
    missing_packs = _missing_playable_pack_specs(db, ym)
    if play_stats.get("matched") or missing_packs:
        save_db(db)
    auth_io.ensure_pins()
    start_excel_watch()
    # Mirror + canary: no Drive pack fill / SGH repair — those hang for minutes
    # when service-account JSON is missing and make the desk feel frozen.
    if board_env.mirror_on() or board_env.canary_on():
        kind = "canary" if board_env.canary_on() else "mirror"
        print(f"[{kind}] Drive writes off; skip pack fill and Playtika repair", flush=True)
    else:
        if missing_packs:
            _spawn(fill_missing_packs, missing_packs, datetime.now(timezone.utc).strftime("%Y-%m"))
        _spawn(_repair_playtika_sgh_bg)
    ThreadingHTTPServer.allow_reuse_address = True
    host = board_env.bind_host()
    httpd = ThreadingHTTPServer((host, PORT), Handler)
    httpd.daemon_threads = True
    httpd.timeout = 45
    if board_env.mirror_on():
        print(f"constructor mirror {host}:{PORT} db={DB_PATH}", flush=True)
    print(f"LG Board http://127.0.0.1:{PORT}", flush=True)
    print("SuperPlay http://127.0.0.1:%s/superplay" % PORT, flush=True)
    print("Playtika http://127.0.0.1:%s/playtika" % PORT, flush=True)
    print("Slotomania http://127.0.0.1:%s/slotomania" % PORT, flush=True)
    httpd.serve_forever()


if __name__ == "__main__":
    main()
