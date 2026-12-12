from __future__ import annotations

import asyncio
import logging
import re
import shutil
import uuid
from datetime import datetime
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

from .config import ToolsConfig

log = logging.getLogger("pip.tools")

MAX_TOOL_SECONDS = 10.0
SCREENSHOT_MAX_DELAY = 5.0
TIMER_MAX_SECONDS = 24 * 60 * 60

TOOL_DECLARATIONS: list[dict[str, Any]] = [
    {
        "name": "open_website",
        "description": (
            "Open a website in the user's default browser. Only use this when "
            "the user explicitly asks to open or visit a site."
        ),
        "parameters": {
            "type": "OBJECT",
            "properties": {
                "url": {
                    "type": "STRING",
                    "description": (
                        "Full http or https URL, for example "
                        "https://www.youtube.com."
                    ),
                }
            },
            "required": ["url"],
        },
    },
    {
        "name": "set_volume",
        "description": (
            "Set the desktop output volume. Use only when the user asks to "
            "change the volume."
        ),
        "parameters": {
            "type": "OBJECT",
            "properties": {
                "percent": {
                    "type": "INTEGER",
                    "description": "Volume from 0 (muted) to 100 (maximum).",
                }
            },
            "required": ["percent"],
        },
    },
    {
        "name": "media_control",
        "description": (
            "Control the music or video that is currently playing. Use only "
            "when the user asks to play, pause, skip or stop media."
        ),
        "parameters": {
            "type": "OBJECT",
            "properties": {
                "action": {
                    "type": "STRING",
                    "enum": [
                        "play",
                        "pause",
                        "play_pause",
                        "next",
                        "previous",
                        "stop",
                    ],
                    "description": "The playback action to perform.",
                }
            },
            "required": ["action"],
        },
    },
    {
        "name": "take_screenshot",
        "description": (
            "Capture the screen and save it as a PNG in the user's Pictures "
            "folder. Use only when the user asks for a screenshot."
        ),
        "parameters": {
            "type": "OBJECT",
            "properties": {
                "delay_seconds": {
                    "type": "INTEGER",
                    "description": "Seconds to wait before capturing, from 0 to 5.",
                }
            },
        },
    },
    {
        "name": "set_timer",
        "description": (
            "Start a countdown timer that shows a desktop notification when it "
            "finishes. Use only when the user asks for a timer or reminder."
        ),
        "parameters": {
            "type": "OBJECT",
            "properties": {
                "seconds": {
                    "type": "INTEGER",
                    "description": "How long the timer runs, in seconds.",
                },
                "label": {
                    "type": "STRING",
                    "description": "Short description, for example tea or stretch.",
                },
            },
            "required": ["seconds"],
        },
    },
    {
        "name": "get_current_time",
        "description": (
            "Read the current local date and time. Use this instead of guessing "
            "whenever the user asks what time or day it is."
        ),
        "parameters": {"type": "OBJECT", "properties": {}},
    },
]

_ACTION_METHODS = {
    "play": "Play",
    "pause": "Pause",
    "play_pause": "PlayPause",
    "next": "Next",
    "previous": "Previous",
    "stop": "Stop",
}
_PLAYERCTL_ACTIONS = {
    "play": "play",
    "pause": "pause",
    "play_pause": "play-pause",
    "next": "next",
    "previous": "previous",
    "stop": "stop",
}
_LABEL_CLEANER = re.compile(r"[\x00-\x1f\x7f\"'`$\\]")


class ToolBox:
    """Run a small allowlisted set of desktop actions for Pip.

    Every action uses an argument list, never a shell. Unknown tools and
    invalid arguments are refused; failures come back as data so the model can
    explain them instead of claiming success.
    """

    def __init__(self, config: ToolsConfig) -> None:
        self.config = config

    # ------------------------------------------------------------------
    # Availability
    # ------------------------------------------------------------------
    def _have(self, *names: str) -> bool:
        return all(shutil.which(name) for name in names)

    def _open_command(self) -> str | None:
        for name in ("xdg-open", "gio"):
            if shutil.which(name):
                return name
        return None

    def _media_command(self) -> str | None:
        if shutil.which("playerctl"):
            return "playerctl"
        if shutil.which("gdbus"):
            return "gdbus"
        return None

    @property
    def enabled(self) -> bool:
        return self.config.enabled

    def declarations(self) -> list[dict[str, Any]]:
        if not self.config.enabled:
            return []

        available: list[dict[str, Any]] = []
        for declaration in TOOL_DECLARATIONS:
            name = declaration["name"]
            if name == "open_website" and not self._open_command():
                continue
            if name == "set_volume" and not shutil.which("pactl"):
                continue
            if name == "media_control" and not self._media_command():
                continue
            if name == "take_screenshot" and not shutil.which("spectacle"):
                continue
            if name == "set_timer" and not shutil.which("notify-send"):
                continue
            available.append(declaration)
        return available

    # ------------------------------------------------------------------
    # Execution
    # ------------------------------------------------------------------
    async def run(self, name: str, arguments: Any) -> dict[str, Any]:
        args = arguments if isinstance(arguments, dict) else {}
        try:
            if name == "open_website":
                return await self._open_website(str(args.get("url", "")))
            if name == "set_volume":
                return await self._set_volume(args.get("percent"))
            if name == "media_control":
                return await self._media_control(str(args.get("action", "")))
            if name == "take_screenshot":
                return await self._take_screenshot(args.get("delay_seconds", 0))
            if name == "set_timer":
                return await self._set_timer(args.get("seconds"), args.get("label"))
            if name == "get_current_time":
                return self._current_time()
        except Exception as error:  # pragma: no cover - defensive boundary
            log.exception("tool %s failed", name)
            return {"ok": False, "message": f"That action failed: {error}"}

        log.warning("unknown tool requested: %s", name)
        return {"ok": False, "message": "I do not know how to do that."}

    async def _command(
        self, command: list[str], timeout: float = MAX_TOOL_SECONDS
    ) -> tuple[int, str, str]:
        process = await asyncio.create_subprocess_exec(
            *command,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )
        try:
            stdout, stderr = await asyncio.wait_for(
                process.communicate(), timeout=timeout
            )
        except asyncio.TimeoutError:
            process.kill()
            await process.wait()
            return 1, "", "timed out"
        return (
            process.returncode or 0,
            stdout.decode(errors="replace").strip(),
            stderr.decode(errors="replace").strip(),
        )

    # ------------------------------------------------------------------
    # Individual actions
    # ------------------------------------------------------------------
    async def _open_website(self, raw: str) -> dict[str, Any]:
        command = self._open_command()
        if not command:
            return {"ok": False, "message": "I have no browser opener installed."}

        url = raw.strip()
        if not url:
            return {"ok": False, "message": "I need a website address for that."}
        if len(url) > 2048 or any(character.isspace() for character in url):
            return {"ok": False, "message": "That does not look like a valid address."}
        if "://" not in url:
            url = f"https://{url}"

        parsed = urlparse(url)
        host = (parsed.hostname or "").lower()
        if parsed.scheme not in {"http", "https"} or not host:
            return {"ok": False, "message": "I can only open http and https sites."}
        if "." not in host and host != "localhost":
            return {
                "ok": False,
                "message": "That address is missing a domain, so I did not open it.",
            }

        executable = [command, "open", url] if command == "gio" else [command, url]
        code, _, error = await self._command(executable)
        if code != 0:
            log.warning("could not open %s: %s", url, error)
            return {"ok": False, "message": "My browser opener refused that one."}

        log.info("opened %s", url)
        return {"ok": True, "message": f"Opened {host} in the browser."}

    async def _set_volume(self, value: Any) -> dict[str, Any]:
        try:
            percent = int(value)
        except (TypeError, ValueError):
            return {"ok": False, "message": "I need a volume percentage for that."}
        percent = max(0, min(100, percent))

        code, _, error = await self._command(
            ["pactl", "set-sink-volume", "@DEFAULT_SINK@", f"{percent}%"]
        )
        if code != 0:
            log.warning("could not set volume: %s", error)
            return {"ok": False, "message": "I could not change the volume."}

        log.info("volume set to %d%%", percent)
        return {"ok": True, "message": f"Volume is now {percent} percent."}

    async def _media_control(self, action: str) -> dict[str, Any]:
        if action not in _ACTION_METHODS:
            return {"ok": False, "message": "I do not know that playback action."}

        if shutil.which("playerctl"):
            code, _, error = await self._command(
                ["playerctl", _PLAYERCTL_ACTIONS[action]]
            )
        else:
            player = await self._media_player()
            if not player:
                return {
                    "ok": False,
                    "message": "Nothing seems to be playing right now.",
                }
            code, _, error = await self._command(
                [
                    "gdbus",
                    "call",
                    "--session",
                    "--dest",
                    player,
                    "--object-path",
                    "/org/mpris/MediaPlayer2",
                    "--method",
                    f"org.mpris.MediaPlayer2.Player.{_ACTION_METHODS[action]}",
                ]
            )

        if code != 0:
            log.warning("media action %s failed: %s", action, error)
            return {"ok": False, "message": "I could not control the media player."}

        log.info("media action: %s", action)
        return {"ok": True, "message": f"Media action {action} sent."}

    async def _media_player(self) -> str | None:
        code, output, error = await self._command(
            [
                "gdbus",
                "call",
                "--session",
                "--dest",
                "org.freedesktop.DBus",
                "--object-path",
                "/org/freedesktop/DBus",
                "--method",
                "org.freedesktop.DBus.ListNames",
            ]
        )
        if code != 0:
            log.warning("could not list D-Bus names: %s", error)
            return None

        names = re.findall(r"org\.mpris\.MediaPlayer2\.[A-Za-z0-9_.-]+", output)
        players = [name for name in names if not name.endswith(".playerctld")]
        return players[0] if players else None

    async def _take_screenshot(self, value: Any) -> dict[str, Any]:
        try:
            delay = float(value or 0)
        except (TypeError, ValueError):
            delay = 0.0
        delay = max(0.0, min(SCREENSHOT_MAX_DELAY, delay))
        if delay:
            await asyncio.sleep(delay)

        directory = self.config.screenshot_dir.expanduser()
        directory.mkdir(parents=True, exist_ok=True)
        stamp = datetime.now().strftime("%Y-%m-%d-%H%M%S")
        target = directory / f"Pip-{stamp}.png"
        if target.exists():
            target.unlink()

        # Spectacle only writes the file in background mode; foreground mode
        # opens its editor and never returns. It detaches, so wait for the PNG.
        code, _, error = await self._command(
            [
                "spectacle",
                "--background",
                "--nonotify",
                "--fullscreen",
                "--output",
                str(target),
            ]
        )
        if code != 0:
            log.warning("screenshot failed: %s", error)
            return {"ok": False, "message": "I could not take a screenshot."}

        for _ in range(80):
            if target.exists() and target.stat().st_size > 0:
                break
            await asyncio.sleep(0.1)
        else:
            log.warning("screenshot never appeared at %s", target)
            return {"ok": False, "message": "The screenshot did not finish in time."}

        log.info("screenshot saved to %s", target)
        return {"ok": True, "message": f"Screenshot saved as {target.name}."}

    async def _set_timer(self, value: Any, label: Any) -> dict[str, Any]:
        try:
            seconds = int(value)
        except (TypeError, ValueError):
            return {"ok": False, "message": "I need a duration for the timer."}
        if seconds < 1 or seconds > TIMER_MAX_SECONDS:
            return {"ok": False, "message": "That timer is too short or too long."}

        name = _LABEL_CLEANER.sub("", str(label or "timer")).strip()[:60] or "timer"
        unit = f"pip-timer-{uuid.uuid4().hex[:10]}"
        argument = f"Timer finished: {name}"
        command = [
            "systemd-run",
            "--user",
            "--collect",
            f"--on-active={seconds}s",
            "--unit",
            unit,
            "notify-send",
            "--app-name=Pip",
            "Pip",
            argument,
        ]
        if shutil.which("systemd-run"):
            code, _, error = await self._command(command, timeout=5.0)
            if code == 0:
                log.info("timer %s set for %ss (%s)", unit, seconds, name)
                return {
                    "ok": True,
                    "message": f"Timer set for {seconds} seconds: {name}.",
                }
            log.warning("systemd timer failed: %s", error)

        # Fall back to an in-process timer; it lives as long as the backend.
        asyncio.create_task(self._notify_later(seconds, argument))
        log.info("in-process timer set for %ss (%s)", seconds, name)
        return {"ok": True, "message": f"Timer set for {seconds} seconds: {name}."}

    async def _notify_later(self, seconds: int, message: str) -> None:
        await asyncio.sleep(seconds)
        await self._command(
            ["notify-send", "--app-name=Pip", "Pip", message], timeout=5.0
        )

    @staticmethod
    def _current_time() -> dict[str, Any]:
        now = datetime.now().astimezone()
        human = now.strftime("%A, %B %d, %Y at %I:%M %p %Z")
        return {"ok": True, "message": human, "iso": now.isoformat()}
