#!/bin/bash
# On the VPS: if origin/studio moved, run the same path as ssh board-update.
# Installed by deploy/install-autodeploy.sh (systemd timer).
set -euo pipefail
ROOT="${HOME}/lg-board"
LOCK="/tmp/lg-board-autodeploy.lock"
LOG_DIR="${HOME}/lg-board-autodeploy-logs"
mkdir -p "$LOG_DIR"
LOG="$LOG_DIR/$(date -u +%Y%m%d).log"

exec 9>"$LOCK"
if ! flock -n 9; then
  echo "$(date -u +%Y-%m-%dT%H:%M:%SZ) skip — deploy already running" >>"$LOG"
  exit 0
fi

cd "$ROOT"
git fetch origin studio --quiet
LOCAL="$(git rev-parse HEAD)"
REMOTE="$(git rev-parse origin/studio)"
if [[ "$LOCAL" == "$REMOTE" ]]; then
  exit 0
fi

{
  echo "$(date -u +%Y-%m-%dT%H:%M:%SZ) deploy $LOCAL → $REMOTE"
  bash "$ROOT/deploy/update.sh"
  echo "$(date -u +%Y-%m-%dT%H:%M:%SZ) done"
} >>"$LOG" 2>&1
