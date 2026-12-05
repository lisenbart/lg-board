#!/bin/bash
# Stand up the constructor mirror on the VPS.
# Does not restart lg-board and does not deploy studio.
# Run from a checkout of cursor/cabinet-constructor-9612:
#   bash deploy/mirror/install.sh
#   bash deploy/mirror/install.sh --refresh   # recopy live db.json onto the mirror
set -euo pipefail

LIVE="${LG_BOARD_LIVE:-$HOME/lg-board}"
MIRROR="${LG_BOARD_MIRROR_DIR:-$HOME/lg-board-mirror}"
BRANCH="${LG_BOARD_TRACK:-cursor/cabinet-constructor-9612}"
REFRESH=0
if [[ "${1:-}" == "--refresh" ]]; then
  REFRESH=1
elif [[ -n "${1:-}" ]]; then
  echo "Usage: deploy/mirror/install.sh [--refresh]" >&2
  exit 2
fi

if [[ ! -d "$LIVE/.git" ]]; then
  echo "live desk not found: $LIVE" >&2
  exit 1
fi

live_real="$(readlink -f "$LIVE")"
if [[ -d "$MIRROR" ]]; then
  mirror_real="$(readlink -f "$MIRROR")"
else
  mirror_real="$MIRROR"
fi
if [[ "$mirror_real" == "$live_real" ]]; then
  echo "refusing: mirror path is the live desk ($LIVE)" >&2
  exit 1
fi

origin="$(git -C "$LIVE" remote get-url origin)"
if [[ ! -d "$MIRROR/.git" ]]; then
  git clone --branch "$BRANCH" "$origin" "$MIRROR"
else
  git -C "$MIRROR" fetch origin "$BRANCH"
  git -C "$MIRROR" checkout "$BRANCH"
  git -C "$MIRROR" reset --hard "origin/$BRANCH"
fi

if [[ "$(readlink -f "$MIRROR")" == "$live_real" ]]; then
  echo "refusing: clone landed on the live desk" >&2
  exit 1
fi

copy_file() {
  local src="$1"
  local dst="$2"
  if [[ ! -f "$src" ]]; then
    return 0
  fi
  if [[ "$src" -ef "$dst" ]]; then
    echo "refusing: $src and $dst are the same file" >&2
    exit 1
  fi
  mkdir -p "$(dirname "$dst")"
  cp -a "$src" "$dst"
}

# Board database: copy live → mirror only. Never the other way.
if [[ ! -f "$MIRROR/data/db.json" || "$REFRESH" == "1" ]]; then
  copy_file "$LIVE/data/db.json" "$MIRROR/data/db.json"
  python3 - "$MIRROR/data/db.json" <<'PY'
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

path = Path(sys.argv[1])
db = json.loads(path.read_text(encoding="utf-8"))
if not isinstance(db, dict):
    raise SystemExit("db.json is not an object")
meta = db.setdefault("meta", {})
meta["mode"] = "mirror"
meta["driveMode"] = "read"
meta["mirrorOf"] = "lg-board data/db.json"
meta["mirrorCopyAt"] = datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")
path.write_text(json.dumps(db, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
PY
  echo "copied db.json → $MIRROR/data/db.json"
else
  echo "keeping existing mirror db.json (pass --refresh to recopy)"
fi

# Login and local month files. Skip when the mirror already has them,
# so a test PIN or a local xlsx edit on the mirror is not wiped.
if [[ ! -f "$MIRROR/data/secrets/pins.json" ]]; then
  mkdir -p "$MIRROR/data/secrets"
  if [[ -d "$LIVE/data/secrets" ]]; then
    cp -a "$LIVE/data/secrets/." "$MIRROR/data/secrets/"
  fi
fi
for rel in \
  data/SP_MGX_check.xlsx \
  data/SP_PLBL_check.xlsx \
  data/finance/SUPERPLAY_MGX_Calculator.xlsx \
  data/finance/SUPERPLAY_Playable_Calculator.xlsx \
  data/finance/SLOTOMANIA_Calculator.xlsx \
  data/drive_packs.json \
  data/drive_index.json \
  data/drive_roots.json
do
  if [[ ! -f "$MIRROR/$rel" ]]; then
    copy_file "$LIVE/$rel" "$MIRROR/$rel"
  fi
done

printf '%s\n' "$BRANCH" "port 43151" "db copy of $LIVE/data/db.json" > "$MIRROR/data/MIRROR"

unit_src="$MIRROR/deploy/mirror/lg-board-mirror.service"
if [[ ! -x "$LIVE/.venv/bin/python" ]]; then
  echo "live venv missing: $LIVE/.venv — install deps before starting the mirror" >&2
  exit 1
fi
sudo cp "$unit_src" /etc/systemd/system/lg-board-mirror.service
sudo systemctl daemon-reload
sudo systemctl enable --now lg-board-mirror
sudo systemctl restart lg-board-mirror

echo "mirror: systemctl is-active lg-board-mirror → $(systemctl is-active lg-board-mirror)"
echo "live:   systemctl is-active lg-board → $(systemctl is-active lg-board)"
echo "open with: ssh -L 43151:127.0.0.1:43151 board"
