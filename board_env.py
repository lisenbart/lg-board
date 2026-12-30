"""Process env for the live desk vs the constructor mirror.

Live desk: port 43141, data/db.json. deploy/lg-board.service sets
LG_BOARD_CONSTRUCTOR_WRITES=1 so thin-transfer is on; Drive stays read+write.
The mirror is a second tree (~/lg-board-mirror), a second port, and a copied db.
"""
from __future__ import annotations

import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent
LIVE_PORT = 43141
MIRROR_PORT = 43151
CANARY_PORT = 43191
_ON = {"1", "true", "yes"}


def mirror_on() -> bool:
    return os.environ.get("LG_BOARD_MIRROR", "").strip().lower() in _ON


def canary_on() -> bool:
    """Local/staging canary: live-shaped desk with constructor writes, not the VPS live unit."""
    return os.environ.get("LG_BOARD_CANARY", "").strip().lower() in _ON


def published_on() -> bool:
    """Cursor Apps / hosted canary — never pinless; Cursor identity opens seats.

    The Apps host sets CURSOR_APP_ID (and VERCEL) for every published app.
    It may start server.py directly, without deploy/canary/run-published.sh,
    so those platform vars also mean published mode.
    """
    if os.environ.get("LG_BOARD_PUBLISHED", "").strip().lower() in _ON:
        return True
    if (os.environ.get("CURSOR_APP_ID") or "").strip():
        return True
    if (os.environ.get("VERCEL") or "").strip():
        return True
    return False


def apply_hosted_defaults() -> None:
    """Fill published-host paths when the platform starts server.py itself."""
    if not published_on():
        return
    os.environ.setdefault("LG_BOARD_PUBLISHED", "1")
    os.environ.setdefault("LG_BOARD_CANARY", "1")
    os.environ.setdefault("LG_BOARD_PINLESS", "0")
    os.environ.setdefault("LG_BOARD_CONSTRUCTOR_WRITES", "1")
    if not (os.environ.get("LG_BOARD_BIND") or "").strip():
        os.environ["LG_BOARD_BIND"] = "0.0.0.0"
    if not (os.environ.get("LG_BOARD_PUBLIC") or "").strip():
        os.environ["LG_BOARD_PUBLIC"] = str(ROOT / "public-v2")
    if not (os.environ.get("LG_BOARD_DB") or "").strip():
        os.environ["LG_BOARD_DB"] = str(ROOT / "data" / "canary-desk-v2" / "db.json")
    port = (os.environ.get("PORT") or "").strip()
    if port and not (os.environ.get("LG_BOARD_PORT") or "").strip():
        os.environ["LG_BOARD_PORT"] = port


def pinless_on() -> bool:
    """Test-only: empty PIN opens Studio/Client seats.

    Default ON for local canary (solo front testing). Never on live.
    Never on published hosts (use Cursor identity instead).
    Set LG_BOARD_PINLESS=0 to require PINs again on local canary.
    """
    if not canary_on():
        return False
    if published_on():
        return False
    raw = os.environ.get("LG_BOARD_PINLESS", "").strip().lower()
    if raw in {"0", "false", "no", "off"}:
        return False
    return True


def phone_board() -> bool:
    """Opt-in redesigned phone task cards (vertical board). Off by default.

    Live keeps the proven full-width phone-queue. Canary/mirror can still flip
    LG_BOARD_PHONE_BOARD=1 to try the alternate layout. Desktop sheet is never
    swapped by this flag.
    """
    return os.environ.get("LG_BOARD_PHONE_BOARD", "").strip().lower() in _ON


def constructor_writes() -> bool:
    """True when desk saves should walk cards through constructor_io.sync_task.

    Always on the mirror and the canary desk. On the live VPS unit,
    deploy/lg-board.service sets LG_BOARD_CONSTRUCTOR_WRITES=1 (update.sh
    copies that unit on each deploy). Without the env var, process default
    stays off — useful for local runs that are not canary/mirror.
    """
    if mirror_on() or canary_on():
        return True
    return live_constructor_writes()


def live_constructor_writes() -> bool:
    """Live studio opt-in via LG_BOARD_CONSTRUCTOR_WRITES (never canary/mirror)."""
    if mirror_on() or canary_on():
        return False
    return os.environ.get("LG_BOARD_CONSTRUCTOR_WRITES", "").strip().lower() in _ON


def port() -> int:
    """Live desk stays on 43141. Mirror defaults to 43151; canary to 43191."""
    raw = os.environ.get("LG_BOARD_PORT", "").strip()
    if not raw:
        if mirror_on():
            return MIRROR_PORT
        if canary_on():
            return CANARY_PORT
        return LIVE_PORT
    try:
        n = int(raw)
    except ValueError as e:
        raise SystemExit(f"LG_BOARD_PORT is not a port: {raw}") from e
    if not (1024 <= n <= 65535):
        raise SystemExit(f"LG_BOARD_PORT out of range: {raw}")
    if (mirror_on() or canary_on()) and n == LIVE_PORT:
        raise SystemExit("mirror/canary refuse port 43141 (that is the live desk)")
    return n


def db_path() -> Path:
    raw = os.environ.get("LG_BOARD_DB", "").strip()
    if raw:
        path = Path(raw)
        if not path.is_absolute():
            path = ROOT / path
        return path
    if mirror_on():
        return ROOT / "data" / "mirror-desk" / "db.json"
    if canary_on():
        return ROOT / "data" / "canary-desk-v2" / "db.json"
    return ROOT / "data" / "db.json"


def public_dir() -> Path:
    """Canary serves public-v2. Live keeps /public unless LG_BOARD_PUBLIC is set."""
    raw = os.environ.get("LG_BOARD_PUBLIC", "").strip()
    if raw:
        path = Path(raw)
        return path if path.is_absolute() else ROOT / path
    if canary_on():
        return ROOT / "public-v2"
    return ROOT / "public"


def canary_data_dir() -> Path:
    """Workbook copies sit next to the canary db, never in the live data root."""
    if canary_on():
        return db_path().parent
    return ROOT / "data"


def mgx_xlsx_path() -> Path:
    if canary_on():
        return canary_data_dir() / "SP_MGX_check.xlsx"
    return ROOT / "data" / "SP_MGX_check.xlsx"


def plbl_xlsx_path() -> Path:
    if canary_on():
        return canary_data_dir() / "SP_PLBL_check.xlsx"
    return ROOT / "data" / "SP_PLBL_check.xlsx"


def mirror_xlsx_path() -> Path:
    if canary_on():
        return canary_data_dir() / "mirror" / "SP_MGX_check.xlsx"
    return ROOT / "data" / "mirror" / "SP_MGX_check.xlsx"


def finance_dir() -> Path:
    if canary_on():
        return canary_data_dir() / "finance"
    return ROOT / "data" / "finance"


def seed_canary_workbooks() -> None:
    """Copy live workbooks into the canary folder once. Never writes the live files."""
    if not canary_on():
        return
    import shutil

    pairs = (
        (ROOT / "data" / "SP_MGX_check.xlsx", mgx_xlsx_path()),
        (ROOT / "data" / "SP_PLBL_check.xlsx", plbl_xlsx_path()),
        (ROOT / "data" / "mirror" / "SP_MGX_check.xlsx", mirror_xlsx_path()),
        (ROOT / "data" / "finance" / "SUPERPLAY_MGX_Calculator.xlsx", finance_dir() / "SUPERPLAY_MGX_Calculator.xlsx"),
        (ROOT / "data" / "finance" / "SUPERPLAY_Playable_Calculator.xlsx", finance_dir() / "SUPERPLAY_Playable_Calculator.xlsx"),
        (ROOT / "data" / "finance" / "SLOTOMANIA_Calculator.xlsx", finance_dir() / "SLOTOMANIA_Calculator.xlsx"),
    )
    for src, dst in pairs:
        if dst.exists() or not src.exists():
            continue
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, dst)


def bind_host() -> str:
    raw = os.environ.get("LG_BOARD_BIND", "").strip()
    if raw:
        return raw
    # Mirror/canary stay on loopback until someone points a tunnel or a vhost at them.
    return "127.0.0.1" if (mirror_on() or canary_on()) else "0.0.0.0"


def drive_mutation(method: str) -> bool:
    """True when this process must not send a Drive/Docs write."""
    if not (mirror_on() or canary_on()):
        return False
    return str(method or "GET").upper() not in {"GET", "HEAD"}


def assert_mirror_isolated() -> None:
    """Refuse to boot a mirror inside the live desk tree.

    A mirror flag in ~/lg-board would still write that tree's Excel files.
    The mirror is a separate checkout. Call from main(), not at import.
    """
    if not mirror_on():
        return
    if ROOT.name == "lg-board":
        raise SystemExit(
            "LG_BOARD_MIRROR=1 refused in the live desk tree (~/lg-board). "
            "Use ~/lg-board-mirror."
        )
    parts = db_path().resolve().parts
    if "lg-board" in parts and "lg-board-mirror" not in parts:
        raise SystemExit(
            "mirror db path sits inside the live desk tree. "
            "Point LG_BOARD_DB at ~/lg-board-mirror/data/db.json."
        )
