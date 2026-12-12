#!/bin/bash
# Local canary: same UI as the live desk, constructor writes ON, separate db.
# Does NOT touch data/db.json or the VPS live board (studio / :43141).
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
cd "$ROOT"

# prep may exit 2 when PINs are missing — still allow start, but warn loudly
set +e
python3 tools/prep_canary_desk.py
prep_rc=$?
set -e
if [[ "$prep_rc" -eq 1 ]]; then
  exit 1
fi
if [[ ! -f "$ROOT/data/secrets/pins.json" && -z "${BOARD_PINS_JSON:-}" ]]; then
  echo "ERROR: no data/secrets/pins.json and BOARD_PINS_JSON is empty — Studio PIN login will fail." >&2
  echo "Copy pins from live: cp ~/lg-board/data/secrets/pins.json data/secrets/pins.json" >&2
  exit 1
fi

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
