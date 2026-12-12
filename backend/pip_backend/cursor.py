from __future__ import annotations

import asyncio
import logging
import os
import shutil
from collections.abc import Awaitable, Callable

from .config import CursorConfig

log = logging.getLogger("pip.cursor")

Position = tuple[int, int]
PositionCallback = Callable[[Position], Awaitable[None]]
ClientPresence = Callable[[], bool]


class CursorTracker:
    """Track the global pointer position.

    The preferred source is a KWin script that reports every pointer move over
    D-Bus (see kwin_cursor.py). On Wayland, XWayland hides the pointer while it
    is over native windows and xdotool reports (0, 0), so xdotool is only used
    on X11 sessions. When neither source has a position, Pip keeps local hover
    gaze.
    """

    def __init__(
        self,
        config: CursorConfig,
        has_clients: ClientPresence | None = None,
    ) -> None:
        self.config = config
        self.has_clients = has_clients or (lambda: True)
        wayland = os.environ.get("XDG_SESSION_TYPE", "").lower() == "wayland"
        self.available = shutil.which("xdotool") is not None and not wayland
        self._fed: Position | None = None
        self._wake: asyncio.Event | None = None
        self.last: Position | None = None

    def feed(self, x: int, y: int) -> None:
        self._fed = (x, y)
        if self._wake is not None:
            self._wake.set()

    async def position(self) -> Position | None:
        # A pointer that has not moved is still where it was. Keeping the last
        # KWin position avoids falling back to a misleading X11 reading.
        if self._fed is not None:
            return self._fed
        if not self.available:
            return None

        try:
            process = await asyncio.create_subprocess_exec(
                "xdotool",
                "getmouselocation",
                "--shell",
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.DEVNULL,
            )
            stdout, _ = await asyncio.wait_for(process.communicate(), timeout=0.25)
        except (OSError, asyncio.TimeoutError):
            return None

        values: dict[str, int] = {}
        for line in stdout.decode(errors="replace").splitlines():
            key, separator, value = line.partition("=")
            if separator and key in {"X", "Y"}:
                try:
                    values[key] = int(value)
                except ValueError:
                    continue

        if "X" not in values or "Y" not in values:
            return None
        return values["X"], values["Y"]

    async def run(self, callback: PositionCallback) -> None:
        if not self.config.enabled:
            log.info("global cursor tracking disabled")
            return
        log.info("global cursor tracking enabled")
        previous: Position | None = None
        delay = self.config.interval_ms / 1000
        self._wake = asyncio.Event()
        while True:
            if not self.has_clients():
                previous = None
                await asyncio.sleep(delay)
                continue

            current = await self.position()
            if current is not None and current != previous:
                previous = current
                self.last = current
                await callback(current)
            # A KWin update wakes the loop at once; the timer is the fallback.
            try:
                await asyncio.wait_for(self._wake.wait(), timeout=delay)
            except asyncio.TimeoutError:
                pass
            self._wake.clear()
