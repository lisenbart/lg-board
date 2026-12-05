#!/bin/bash
# Run the REAL board UI against a local mirror desk (constructor track).
# Same pages as production (/ not /constructor/). Drive writes are refused.
# Does not touch data/db.json.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
cd "$ROOT"

python3 tools/prep_mirror_desk.py

export LG_BOARD_MIRROR=1
export LG_BOARD_BIND=127.0.0.1
export LG_BOARD_PORT="${LG_BOARD_PORT:-43151}"
export LG_BOARD_DB="${LG_BOARD_DB:-$ROOT/data/mirror-desk/db.json}"

echo "Mirror desk: http://127.0.0.1:${LG_BOARD_PORT}/  (same UI as the live board)"
echo "Constructor lab: http://127.0.0.1:${LG_BOARD_PORT}/constructor/"
echo "Drive is read-only. Database: $LG_BOARD_DB"
exec python3 server.py
