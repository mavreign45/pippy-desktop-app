#!/usr/bin/env bash
set -euo pipefail

PROJECT="$(cd "$(dirname "$0")/.." && pwd)"
UNIT_DIR="${XDG_CONFIG_HOME:-$HOME/.config}/systemd/user"
UNIT="$UNIT_DIR/pip-backend.service"

mkdir -p "$UNIT_DIR"

cat > "$UNIT" <<EOF
[Unit]
Description=Pip desktop companion voice backend
After=graphical-session.target pipewire.service pipewire-pulse.service
PartOf=graphical-session.target

[Service]
Type=simple
WorkingDirectory=$PROJECT/backend
ExecStart=$PROJECT/backend/run.sh
Restart=on-failure
RestartSec=3
Environment=PATH=$HOME/.opencode/bin:/usr/local/bin:/usr/bin:/bin
# Optional: GEMINI_API_KEY=... in this file instead of ~/.config/pip/gemini.key
EnvironmentFile=-%h/.config/pip/gemini.env

[Install]
WantedBy=default.target
EOF

systemctl --user daemon-reload

echo "Installed $UNIT"
echo
echo "Enable it now with:"
echo "  systemctl --user enable --now pip-backend.service"
echo
echo "Follow the log with:"
echo "  journalctl --user -u pip-backend.service -f"
