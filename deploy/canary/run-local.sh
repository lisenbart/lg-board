#!/bin/bash
# Local canary: same UI as the live desk, constructor writes ON, separate db.
# Does NOT touch data/db.json or the VPS live board (studio / :43141).
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
cd "$ROOT"

# prep bootstraps canary-local PINs into data/secrets/ when live pins are absent
# (kept as fallback; canary defaults to pinless open doors for solo testing)
set +e
python3 tools/prep_canary_desk.py
prep_rc=$?
set -e
if [[ "$prep_rc" -eq 1 ]]; then
  exit 1
fi

export LG_BOARD_CANARY=1
export LG_BOARD_CONSTRUCTOR_WRITES=1
# Pinless login ON by default on canary. Set LG_BOARD_PINLESS=0 to require PINs again.
export LG_BOARD_PINLESS="${LG_BOARD_PINLESS:-1}"
unset LG_BOARD_MIRROR || true
export LG_BOARD_BIND=127.0.0.1
export LG_BOARD_PORT="${LG_BOARD_PORT:-43191}"
export LG_BOARD_PUBLIC="${LG_BOARD_PUBLIC:-$ROOT/public-v2}"
export LG_BOARD_DB="${LG_BOARD_DB:-$ROOT/data/canary-desk-v2/db.json}"

echo "Canary desk: http://127.0.0.1:${LG_BOARD_PORT}/  (live-shaped UI + constructor writes)"
echo "NOT the live board. Database: $LG_BOARD_DB"
echo "Drive is read-only on canary."
if [[ "${LG_BOARD_PINLESS}" == "1" || "${LG_BOARD_PINLESS}" == "true" ]]; then
  echo "PINLESS login: click any Studio/Client seat (no PIN). LG_BOARD_PINLESS=0 to lock again."
fi
exec python3 server.py
