"""Process env for the live desk vs the constructor mirror.

The live systemd unit sets none of these. Defaults stay port 43141 and data/db.json.
The mirror is a second tree (~/lg-board-mirror), a second port, and a copied db.
"""
from __future__ import annotations

import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent
LIVE_PORT = 43141
MIRROR_PORT = 43151
_ON = {"1", "true", "yes"}


def mirror_on() -> bool:
    return os.environ.get("LG_BOARD_MIRROR", "").strip().lower() in _ON


def constructor_writes() -> bool:
    """True when desk saves should walk cards through constructor_io.sync_task.

    Always on the mirror. On the live desk, set LG_BOARD_CONSTRUCTOR_WRITES=1
    (thin transfer / canary) — default stays off so studio is unchanged until
    that flag is flipped or this branch lands with the flag in the unit.
    """
    if mirror_on():
        return True
    return os.environ.get("LG_BOARD_CONSTRUCTOR_WRITES", "").strip().lower() in _ON


def port() -> int:
    """Live desk stays on 43141. A mirror with no port uses 43151 and cannot take 43141."""
    raw = os.environ.get("LG_BOARD_PORT", "").strip()
    if not raw:
        return MIRROR_PORT if mirror_on() else LIVE_PORT
    try:
        n = int(raw)
    except ValueError as e:
        raise SystemExit(f"LG_BOARD_PORT is not a port: {raw}") from e
    if not (1024 <= n <= 65535):
        raise SystemExit(f"LG_BOARD_PORT out of range: {raw}")
    if mirror_on() and n == LIVE_PORT:
        raise SystemExit("mirror refuses port 43141 (that is the live desk)")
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
    return ROOT / "data" / "db.json"


def bind_host() -> str:
    raw = os.environ.get("LG_BOARD_BIND", "").strip()
    if raw:
        return raw
    # Mirror stays on loopback until someone points a tunnel or a vhost at it.
    return "127.0.0.1" if mirror_on() else "0.0.0.0"


def drive_mutation(method: str) -> bool:
    """True when this process must not send a Drive/Docs write."""
    if not mirror_on():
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
