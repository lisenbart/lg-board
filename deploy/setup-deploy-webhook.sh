#!/bin/bash
# One-time on Dmytro’s Mac: instant deploy when GitHub `studio` is pushed.
# Needs: ssh board, gh auth, and the board already serving https://board.lisenbart.games
set -euo pipefail
REPO="${BOARD_GITHUB_REPO:-lisenbart/lg-board}"
HOOK_URL="${BOARD_DEPLOY_HOOK_URL:-https://board.lisenbart.games/api/hooks/deploy}"
SECRET="${BOARD_DEPLOY_SECRET:-$(openssl rand -hex 32)}"

if ! command -v gh >/dev/null 2>&1; then
  echo "Install GitHub CLI: brew install gh && gh auth login" >&2
  exit 1
fi
if ! command -v ssh >/dev/null 2>&1; then
  echo "ssh is required (Host board in ~/.ssh/config)" >&2
  exit 1
fi

echo "1) Writing deploy secret on the VPS…"
ssh board "mkdir -p \"\$HOME/lg-board/data/secrets\" && umask 077 && cat > \"\$HOME/lg-board/data/secrets/deploy_hook.json\" <<EOF
{\"secret\": \"$SECRET\"}
EOF"

echo "2) Ensuring auto-deploy timer exists as fallback…"
ssh board 'test -x "$HOME/lg-board/deploy/install-autodeploy.sh" && bash "$HOME/lg-board/deploy/install-autodeploy.sh" || true'

echo "3) Creating / updating GitHub webhook for push → studio…"
# Remove previous board deploy hooks with the same URL (idempotent-ish).
existing="$(gh api "repos/$REPO/hooks" --jq ".[] | select(.config.url==\"$HOOK_URL\") | .id" 2>/dev/null || true)"
if [[ -n "${existing:-}" ]]; then
  while read -r hid; do
    [[ -z "$hid" ]] && continue
    gh api -X DELETE "repos/$REPO/hooks/$hid" >/dev/null
    echo "   removed old hook $hid"
  done <<<"$existing"
fi
gh api "repos/$REPO/hooks" \
  -f name=web \
  -F active=true \
  -f "config[url]=$HOOK_URL" \
  -f "config[content_type]=json" \
  -f "config[secret]=$SECRET" \
  -F "config[insecure_ssl]=0" \
  -f "events[]=push" >/dev/null

echo
echo "Done. Next push to studio hits the board in seconds."
echo "Hook: $HOOK_URL"
echo "Test ping: GitHub → Settings → Webhooks → Recent Deliveries"
echo "Manual: curl -X POST -H \"X-Board-Deploy-Token: \$SECRET\" $HOOK_URL"
