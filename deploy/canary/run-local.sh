#!/bin/bash
# Local canary: same UI as the live desk, constructor writes ON, separate db.
# Does NOT touch data/db.json or the VPS live board (studio / :43141).
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
cd "$ROOT"

python3 tools/prep_canary_desk.py

export LG_BOARD_CANARY=1
export LG_BOARD_CONSTRUCTOR_WRITES=1
unset LG_BOARD_MIRROR || true
export LG_BOARD_BIND=127.0.0.1
export LG_BOARD_PORT="${LG_BOARD_PORT:-43161}"
export LG_BOARD_DB="${LG_BOARD_DB:-$ROOT/data/canary-desk/db.json}"

echo "Canary desk: http://127.0.0.1:${LG_BOARD_PORT}/  (live-shaped UI + constructor writes)"
echo "NOT the live board. Database: $LG_BOARD_DB"
echo "Drive is read-only on canary."
exec python3 server.py
