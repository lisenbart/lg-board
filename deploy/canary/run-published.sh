#!/bin/bash
# Cursor Apps host: canary desk with Cursor sign-in (no pinless, no baked-in PINs).
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
cd "$ROOT"

export LG_BOARD_CANARY=1
export LG_BOARD_PUBLISHED=1
export LG_BOARD_CONSTRUCTOR_WRITES=1
# Explicit: published never skips PIN via pinless — Cursor identity opens seats.
export LG_BOARD_PINLESS=0
unset LG_BOARD_MIRROR || true
export LG_BOARD_BIND=0.0.0.0
export LG_BOARD_PORT="${PORT:-${LG_BOARD_PORT:-43161}}"
export LG_BOARD_PUBLIC="${LG_BOARD_PUBLIC:-$ROOT/public-v2}"
export LG_BOARD_DB="${LG_BOARD_DB:-$ROOT/data/canary-desk-v2/db.json}"

python3 tools/prep_canary_desk.py

echo "Published canary desk on 0.0.0.0:${LG_BOARD_PORT} (Cursor identity open)"
exec python3 server.py
