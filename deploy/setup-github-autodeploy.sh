#!/bin/bash
# One-time on Dmytro’s Mac: register VPS SSH secrets for GitHub Actions auto-deploy.
# Needs: gh auth login, and ~/.ssh/lg_board_ovh (same key as ssh board-update).
set -euo pipefail
REPO="${BOARD_GITHUB_REPO:-lisenbart/lg-board}"
KEY="${BOARD_SSH_KEY_FILE:-$HOME/.ssh/lg_board_ovh}"
HOST="${BOARD_HOST:-15.235.127.163}"
USER_NAME="${BOARD_USER:-ubuntu}"

if ! command -v gh >/dev/null 2>&1; then
  echo "Install GitHub CLI first: brew install gh && gh auth login" >&2
  exit 1
fi
if [[ ! -f "$KEY" ]]; then
  echo "Missing SSH key: $KEY" >&2
  echo "Expected the same private key used by Host board-update." >&2
  exit 1
fi

echo "Setting secrets on $REPO …"
gh secret set BOARD_HOST -R "$REPO" -b "$HOST"
gh secret set BOARD_USER -R "$REPO" -b "$USER_NAME"
gh secret set BOARD_SSH_KEY -R "$REPO" < "$KEY"
echo
echo "Done. Next push to studio (or Actions → Deploy studio → Run workflow) deploys the board."
echo "Watch: https://github.com/$REPO/actions/workflows/deploy-studio.yml"
