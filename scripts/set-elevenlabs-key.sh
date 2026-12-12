#!/usr/bin/env bash
set -euo pipefail

CONFIG_DIR="${XDG_CONFIG_HOME:-$HOME/.config}/pip"
KEY_FILE="$CONFIG_DIR/elevenlabs.key"
FORCE=0

if [ "${1:-}" = "--force" ]; then
    FORCE=1
fi

mkdir -p "$CONFIG_DIR"
chmod 700 "$CONFIG_DIR"

if [ -s "$KEY_FILE" ] && [ "$FORCE" -eq 0 ]; then
    echo "An ElevenLabs key already exists at $KEY_FILE."
    echo "Re-run with --force to replace it."
    exit 0
fi

read -r -s -p "ElevenLabs API key: " key
echo

if [ -z "$key" ]; then
    echo "No key entered, nothing changed." >&2
    exit 1
fi

printf '%s\n' "$key" > "$KEY_FILE"
chmod 600 "$KEY_FILE"
echo "Saved the key to $KEY_FILE"

cat <<EOF

Next, in backend/config.toml:
  [tts]
  engine = "elevenlabs"

  [tts.elevenlabs]
  voice_id = "<id from ./run.sh --voices>"

Then restart the backend.
EOF

if systemctl --user cat pip-backend.service >/dev/null 2>&1; then
    systemctl --user restart pip-backend.service
    echo "Restarted pip-backend.service."
    echo "Follow it with: journalctl --user -u pip-backend.service -f"
elif [ -x "$(dirname "$0")/../backend/run.sh" ]; then
    echo "Start the backend with: $(dirname "$0")/../backend/run.sh"
fi
