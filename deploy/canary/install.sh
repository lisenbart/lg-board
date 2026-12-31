#!/bin/bash
# Stand up the redesign canary beside the live desk on the VPS.
# Does not restart lg-board, does not write live data/db.json, and does not
# edit the live nginx server for board.lisenbart.games.
#
# The live desk clones GitHub lisenbart/lg-board. This branch is on Origin,
# not on that GitHub repo. This script does not push to GitHub and does not
# fetch cursor/board-redesign-6126 from GitHub.
#
# How the canary tree gets the branch, later, on a machine that already has it:
#   git bundle create board-redesign-6126.bundle cursor/board-redesign-6126
#   scp board-redesign-6126.bundle board:~/
# On the VPS:
#   git clone -b cursor/board-redesign-6126 ~/board-redesign-6126.bundle ~/lg-board-canary
#   bash ~/lg-board-canary/deploy/canary/install.sh
#
# Run from that canary checkout:
#   bash deploy/canary/install.sh
#   bash deploy/canary/install.sh --refresh   # recopy live db.json and live workbooks onto the canary
set -euo pipefail

LIVE="${LG_BOARD_LIVE:-$HOME/lg-board}"
CANARY="${LG_BOARD_CANARY_DIR:-$HOME/lg-board-canary}"
BRANCH="cursor/board-redesign-6126"
GITHUB_LIVE="lisenbart/lg-board"
REFRESH=0
if [[ "${1:-}" == "--refresh" ]]; then
  REFRESH=1
elif [[ -n "${1:-}" ]]; then
  echo "Usage: deploy/canary/install.sh [--refresh]" >&2
  exit 2
fi

if [[ ! -d "$LIVE/.git" ]]; then
  echo "live desk not found: $LIVE" >&2
  exit 1
fi

live_real="$(readlink -f "$LIVE")"
if [[ -e "$CANARY" ]]; then
  canary_real="$(readlink -f "$CANARY")"
else
  canary_real="$CANARY"
fi
if [[ "$canary_real" == "$live_real" ]]; then
  echo "refusing: canary path is the live desk ($LIVE)" >&2
  exit 1
fi
case "$canary_real/" in
  "$live_real"/*)
    echo "refusing: canary path sits inside the live desk ($LIVE)" >&2
    exit 1
    ;;
esac
case "$live_real/" in
  "$canary_real"/*)
    echo "refusing: live desk sits inside the canary path" >&2
    exit 1
    ;;
esac

if [[ ! -d "$CANARY/.git" ]]; then
  echo "refusing: canary tree missing: $CANARY" >&2
  echo "Live $LIVE clones GitHub $GITHUB_LIVE. Branch $BRANCH is on Origin, not on that GitHub repo." >&2
  echo "This script does not push to GitHub and does not clone the branch from GitHub." >&2
  echo "Create the tree from a git bundle of $BRANCH:" >&2
  echo "  git clone -b $BRANCH ~/board-redesign-6126.bundle $CANARY" >&2
  exit 1
fi

if [[ "$(readlink -f "$CANARY")" == "$live_real" ]]; then
  echo "refusing: canary path resolves to the live desk" >&2
  exit 1
fi

branch_ref=""
if git -C "$CANARY" show-ref --verify --quiet "refs/heads/$BRANCH"; then
  branch_ref="$BRANCH"
elif git -C "$CANARY" show-ref --verify --quiet "refs/remotes/origin/$BRANCH"; then
  branch_ref="origin/$BRANCH"
else
  echo "refusing: branch $BRANCH is missing in $CANARY" >&2
  echo "Live GitHub remote is $GITHUB_LIVE. Do not fetch this branch from GitHub." >&2
  echo "Bring $BRANCH in with a git bundle from the Origin checkout, then rerun." >&2
  exit 1
fi

git -C "$CANARY" checkout "$BRANCH" 2>/dev/null || git -C "$CANARY" checkout -B "$BRANCH" "$branch_ref"
checked="$(git -C "$CANARY" rev-parse --abbrev-ref HEAD)"
if [[ "$checked" != "$BRANCH" ]]; then
  echo "refusing: canary checkout is $checked, not $BRANCH" >&2
  exit 1
fi

if [[ ! -f "$CANARY/public-v2/index.html" ]]; then
  echo "refusing: $CANARY/public-v2 is missing" >&2
  exit 1
fi

copy_file() {
  local src="$1"
  local dst="$2"
  if [[ ! -f "$src" ]]; then
    return 0
  fi
  if [[ -e "$dst" && "$src" -ef "$dst" ]]; then
    echo "refusing: $src and $dst are the same file" >&2
    exit 1
  fi
  mkdir -p "$(dirname "$dst")"
  cp -a "$src" "$dst"
}

CANARY_DB="$CANARY/data/canary-desk-v2/db.json"
LIVE_DB="$LIVE/data/db.json"
FIRST_INSTALL=0
if [[ ! -f "$CANARY_DB" ]]; then
  FIRST_INSTALL=1
fi

# Board database: copy live → canary only. Never the other way.
if [[ ! -f "$CANARY_DB" || "$REFRESH" == "1" ]]; then
  if [[ ! -f "$LIVE_DB" ]]; then
    echo "live database missing: $LIVE_DB" >&2
    exit 1
  fi
  copy_file "$LIVE_DB" "$CANARY_DB"
  python3 - "$CANARY_DB" "$LIVE_DB" <<'PY'
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

path = Path(sys.argv[1])
live = Path(sys.argv[2]).resolve()
if path.resolve() == live:
    raise SystemExit("refusing: canary db resolves to the live db")
db = json.loads(path.read_text(encoding="utf-8"))
if not isinstance(db, dict):
    raise SystemExit("db.json is not an object")
meta = db.setdefault("meta", {})
meta["mode"] = "canary"
meta["driveMode"] = "read"
meta["canarySnapshot"] = True
meta["canaryOf"] = "lg-board data/db.json"
meta["canaryCopyAt"] = datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")
path.write_text(json.dumps(db, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
PY
  echo "copied live db.json → $CANARY_DB (canary snapshot)"
else
  echo "keeping existing canary db.json (pass --refresh to recopy)"
fi

# PIN login uses the live pins when the canary does not already have them.
# Do not print PIN values. Do not copy live sessions.
if [[ ! -f "$CANARY/data/secrets/pins.json" ]]; then
  if [[ ! -f "$LIVE/data/secrets/pins.json" ]]; then
    echo "live pins missing: $LIVE/data/secrets/pins.json" >&2
    exit 1
  fi
  mkdir -p "$CANARY/data/secrets"
  copy_file "$LIVE/data/secrets/pins.json" "$CANARY/data/secrets/pins.json"
  chmod 600 "$CANARY/data/secrets/pins.json"
  echo "copied live pins into the canary secrets (values not printed)"
else
  echo "keeping existing canary pins"
fi

# Drive read needs the live service-account file. Copy only when the canary lacks it.
if [[ ! -f "$CANARY/data/secrets/google_service.json" && -f "$LIVE/data/secrets/google_service.json" ]]; then
  mkdir -p "$CANARY/data/secrets"
  copy_file "$LIVE/data/secrets/google_service.json" "$CANARY/data/secrets/google_service.json"
  chmod 600 "$CANARY/data/secrets/google_service.json"
  echo "copied Drive service account into the canary secrets (read-only at runtime)"
fi

# Tracked repo copies are already in the clone. First install and --refresh
# replace them with the live VPS files, in the canary tree and in the folder
# the canary process reads. Never write the live files.
copy_live_snapshot() {
  local rel="$1"
  local src="$LIVE/$rel"
  local tree_dst="$CANARY/$rel"
  local desk_rel="${rel#data/}"
  local desk_dst="$CANARY/data/canary-desk-v2/$desk_rel"
  if [[ ! -f "$src" ]]; then
    return 0
  fi
  copy_file "$src" "$tree_dst"
  copy_file "$src" "$desk_dst"
  local tree_real desk_real canary_real
  tree_real="$(readlink -f "$tree_dst")"
  desk_real="$(readlink -f "$desk_dst")"
  canary_real="$(readlink -f "$CANARY")"
  case "$tree_real" in
    "$canary_real"/*) ;;
    *) echo "refusing: copied file left the canary tree: $tree_dst" >&2; exit 1 ;;
  esac
  case "$desk_real" in
    "$canary_real"/*) ;;
    *) echo "refusing: copied file left the canary tree: $desk_dst" >&2; exit 1 ;;
  esac
}

if [[ "$FIRST_INSTALL" == "1" || "$REFRESH" == "1" ]]; then
  for rel in \
    data/SP_MGX_check.xlsx \
    data/SP_PLBL_check.xlsx \
    data/mirror/SP_MGX_check.xlsx \
    data/finance/SUPERPLAY_MGX_Calculator.xlsx \
    data/finance/SUPERPLAY_Playable_Calculator.xlsx \
    data/finance/SLOTOMANIA_Calculator.xlsx \
    data/drive_packs.json \
    data/drive_index.json \
    data/drive_roots.json
  do
    copy_live_snapshot "$rel"
  done
  echo "copied live workbooks and Drive indexes into the canary tree and data/canary-desk-v2"
else
  echo "keeping existing canary workbooks (pass --refresh to recopy from live)"
fi

printf '%s\n' "$BRANCH" "port 43191" "canary snapshot of $LIVE_DB" > "$CANARY/data/CANARY"

unit_src="$CANARY/deploy/canary/lg-board-canary.service"
if [[ ! -f "$unit_src" ]]; then
  echo "canary unit missing: $unit_src" >&2
  exit 1
fi
if [[ ! -x "$LIVE/.venv/bin/python" ]]; then
  echo "live venv missing: $LIVE/.venv — install deps before starting the canary" >&2
  exit 1
fi

# Only the canary unit. Do not daemon-reload in a way that restarts lg-board,
# and do not systemctl the live unit except to read its state.
sudo cp "$unit_src" /etc/systemd/system/lg-board-canary.service
sudo systemctl daemon-reload
sudo systemctl enable --now lg-board-canary
sudo systemctl restart lg-board-canary

echo "canary: systemctl is-active lg-board-canary → $(systemctl is-active lg-board-canary)"
echo "live:   systemctl is-active lg-board → $(systemctl is-active lg-board)"
echo "local check: curl -s http://127.0.0.1:43191/api/version"
echo "nginx vhost is not installed by this script. HTTPS and DNS are a later step."
echo "open with: ssh -L 43191:127.0.0.1:43191 board"
