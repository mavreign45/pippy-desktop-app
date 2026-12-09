#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")/.."

if ! command -v kpackagetool6 >/dev/null 2>&1; then
    echo "kpackagetool6 is missing. Install KDE Plasma's development package." >&2
    exit 1
fi

python3 scripts/gen_sounds.py

if kpackagetool6 -t Plasma/Applet -u plasmoid >/dev/null 2>&1; then
    echo "Pip updated."
else
    kpackagetool6 -t Plasma/Applet -i plasmoid
    echo "Pip installed."
fi

echo "Right-click the desktop → Add Widgets → search for 'Pip'."
