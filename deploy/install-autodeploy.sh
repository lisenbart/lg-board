#!/bin/bash
# One-time on the VPS (via: ssh board 'bash ~/lg-board/deploy/install-autodeploy.sh').
# Fallback poller if the GitHub webhook is down. Prefer setup-deploy-webhook.sh for instant deploys.
set -euo pipefail
ROOT="${HOME}/lg-board"
UNIT_DIR="${HOME}/.config/systemd/user"
mkdir -p "$UNIT_DIR" "$HOME/lg-board-autodeploy-logs"
chmod +x "$ROOT/deploy/autodeploy-poll.sh" "$ROOT/deploy/update.sh"

cat >"$UNIT_DIR/lg-board-autodeploy.service" <<EOF
[Unit]
Description=LG Board auto-deploy from origin/studio

[Service]
Type=oneshot
ExecStart=$ROOT/deploy/autodeploy-poll.sh
WorkingDirectory=$ROOT
EOF

cat >"$UNIT_DIR/lg-board-autodeploy.timer" <<'EOF'
[Unit]
Description=LG Board auto-deploy poll (fallback every 10 min)

[Timer]
OnBootSec=2min
OnUnitActiveSec=10min
AccuracySec=1min
Persistent=true
Unit=lg-board-autodeploy.service

[Install]
WantedBy=timers.target
EOF

# User lingering so the timer runs without an interactive login.
if command -v loginctl >/dev/null 2>&1; then
  sudo loginctl enable-linger "$(whoami)" 2>/dev/null || true
fi

systemctl --user daemon-reload
systemctl --user enable --now lg-board-autodeploy.timer
systemctl --user start lg-board-autodeploy.service || true
echo "Auto-deploy timer on. Status:"
systemctl --user --no-pager status lg-board-autodeploy.timer || true
echo
echo "Logs: ~/lg-board-autodeploy-logs/"
echo "Manual tick: systemctl --user start lg-board-autodeploy.service"
