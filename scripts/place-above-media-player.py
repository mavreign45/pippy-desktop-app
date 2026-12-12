#!/usr/bin/env python3
"""Place Pip above the desktop media-player widget.

Plasma's desktop containment owns applet geometry, so this is intentionally a
small placement helper rather than a second window-management implementation.
It updates both geometry keys used by the current screen and lets plasmashell
reload its saved layout.
"""

from __future__ import annotations

import argparse
import re
import shutil
import subprocess
import sys
from pathlib import Path


CONFIG = Path.home() / ".config" / "plasma-org.kde.plasma.desktop-appletsrc"
SECTION_RE = re.compile(r"^\[Containments\]\[(\d+)\](?:\[Applets\]\[(\d+)\])?$")
PLUGIN_RE = re.compile(r"^plugin=(.+)$", re.MULTILINE)
GEOMETRY_RE = re.compile(r"Applet-(\d+):(-?\d+),(-?\d+),(\d+),(\d+),(-?\d+)")


def section_blocks(text: str):
    matches = list(re.finditer(r"(?m)^\[Containments\]\[\d+\](?:\[Applets\]\[\d+\])?$", text))
    for index, match in enumerate(matches):
        end = matches[index + 1].start() if index + 1 < len(matches) else len(text)
        header = match.group(0)
        section = SECTION_RE.match(header)
        if section:
            yield section.group(1), section.group(2), text[match.start():end]


def find_applet(text: str, containment_id: str, plugin_names: set[str], contains: str = "") -> str | None:
    for current_containment, applet_id, block in section_blocks(text):
        if current_containment != containment_id or applet_id is None:
            continue
        plugin_match = PLUGIN_RE.search(block)
        if not plugin_match:
            continue
        plugin = plugin_match.group(1).strip()
        if plugin in plugin_names or (contains and contains in plugin.lower()):
            return applet_id
    return None


def find_desktop_containment(text: str) -> str | None:
    for containment_id, applet_id, block in section_blocks(text):
        if applet_id is not None:
            continue
        plugin_match = PLUGIN_RE.search(block)
        if plugin_match and plugin_match.group(1).strip() == "org.kde.plasma.folder":
            return containment_id
    return None


def screen_size() -> tuple[int, int]:
    doctor = shutil.which("kscreen-doctor")
    if doctor:
        result = subprocess.run([doctor, "-o"], capture_output=True, text=True, check=False)
        match = re.search(r"Geometry:\s+0,0\s+(\d+)x(\d+)", result.stdout)
        if match:
            return int(match.group(1)), int(match.group(2))
    return 1920, 1080


def update_geometry(value: str, pip_id: str, media_id: str, width: int, height: int) -> str:
    entries = {
        match.group(1): (
            int(match.group(2)),
            int(match.group(3)),
            int(match.group(4)),
            int(match.group(5)),
            int(match.group(6)),
        )
        for match in GEOMETRY_RE.finditer(value)
    }
    if media_id not in entries:
        raise RuntimeError(f"Media player geometry for applet {media_id} was not found.")

    media_x, media_y, media_w, media_h, _ = entries[media_id]
    pip_size = max(220, min(280, entries.get(pip_id, (0, 0, 240, 240, 0))[2]))
    x = media_x + (media_w - pip_size) // 2
    y = media_y - pip_size - 24
    x = max(16, min(width - pip_size - 16, x))
    y = max(16, min(height - pip_size - 16, y))

    replacement = f"Applet-{pip_id}:{x},{y},{pip_size},{pip_size},0"
    pattern = re.compile(rf"Applet-{re.escape(pip_id)}:-?\d+,-?\d+,\d+,\d+,-?\d+")
    if pattern.search(value):
        return pattern.sub(replacement, value, count=1)
    return value.rstrip(";") + ";" + replacement + ";"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=CONFIG)
    parser.add_argument("--no-restart", action="store_true")
    args = parser.parse_args()

    if not args.config.exists():
        print(f"Plasma config not found: {args.config}", file=sys.stderr)
        return 1

    text = args.config.read_text()
    containment_id = find_desktop_containment(text)
    if containment_id is None:
        print("Desktop containment not found.", file=sys.stderr)
        return 1

    pip_id = find_applet(text, containment_id, {"org.mavreign.pip"})
    media_id = find_applet(
        text,
        containment_id,
        {"com.mcc45tr.musicplayer"},
        contains="music",
    )
    if pip_id is None:
        print("Pip is not installed on the desktop.", file=sys.stderr)
        return 1
    if media_id is None:
        print("Desktop Media Player widget was not found.", file=sys.stderr)
        return 1

    width, height = screen_size()
    changed = False
    for key in (f"ItemGeometries-{width}x{height}", "ItemGeometriesHorizontal"):
        pattern = re.compile(rf"(?m)^{re.escape(key)}=(.*)$")
        match = pattern.search(text)
        if not match:
            continue
        updated = update_geometry(match.group(1), pip_id, media_id, width, height)
        text = text[: match.start(1)] + updated + text[match.end(1) :]
        changed = True

    if not changed:
        print(f"No geometry entries for {width}x{height} were found.", file=sys.stderr)
        return 1

    backup = args.config.with_suffix(args.config.suffix + ".pip-backup")
    if not backup.exists():
        shutil.copy2(args.config, backup)
    args.config.write_text(text)

    print(f"Placed Pip (applet {pip_id}) above Media Player (applet {media_id}).")
    print(f"Backup: {backup}")

    if not args.no_restart:
        subprocess.run(
            ["systemctl", "--user", "restart", "plasma-plasmashell.service"],
            check=False,
        )
        print("Plasma Shell restarted to apply the placement.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
