#!/bin/bash
# Cursor Apps / published host: canary desk, pinless, bind all interfaces.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
cd "$ROOT"

export LG_BOARD_CANARY=1
export LG_BOARD_CONSTRUCTOR_WRITES=1
export LG_BOARD_PINLESS=1
unset LG_BOARD_MIRROR || true
export LG_BOARD_BIND=0.0.0.0
# Hosted apps inject PORT; local fallback stays 43161.
export LG_BOARD_PORT="${PORT:-${LG_BOARD_PORT:-43161}}"
export LG_BOARD_DB="${LG_BOARD_DB:-$ROOT/data/canary-desk/db.json}"

python3 tools/prep_canary_desk.py

echo "Published canary desk on 0.0.0.0:${LG_BOARD_PORT} (pinless)"
exec python3 server.py
