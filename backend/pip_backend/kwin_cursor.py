import logging
from collections.abc import Callable
from pathlib import Path
from typing import Any

from dbus_next import Message, MessageType
from dbus_next.aio import MessageBus
from dbus_next.constants import RequestNameReply
from dbus_next.service import ServiceInterface, method

log = logging.getLogger("pip.kwin")

SERVICE_NAME = "org.mavreign.Pip"
OBJECT_PATH = "/cursor"
INTERFACE = "org.mavreign.Pip.Cursor"
PLUGIN_NAME = "pip-cursor"
SCRIPT_PATH = Path(__file__).resolve().parent.parent / "kwin" / "pip-cursor.js"

PositionCallback = Callable[[int, int], None]


class CursorService(ServiceInterface):
    def __init__(self, on_position: PositionCallback) -> None:
        super().__init__(INTERFACE)
        self._on_position = on_position

    @method()
    def Position(self, value: "s") -> None:  # noqa: N802 - D-Bus method name
        try:
            x_text, y_text = value.split(",", 1)
            x, y = int(x_text), int(y_text)
        except ValueError:
            log.debug("ignoring malformed cursor position %r", value)
            return
        self._on_position(x, y)


async def _call(bus: MessageBus, destination: str, path: str, interface: str,
                member: str, signature: str = "", body: list[Any] | None = None) -> Any:
    reply = await bus.call(
        Message(
            destination=destination,
            path=path,
            interface=interface,
            member=member,
            signature=signature,
            body=body or [],
        )
    )
    if reply.message_type == MessageType.ERROR:
        raise RuntimeError(f"{member}: {reply.error_name} {reply.body}")
    return reply.body


async def _load_script(bus: MessageBus) -> None:
    kwin = "org.kde.KWin"
    try:
        await _call(bus, kwin, "/Scripting", "org.kde.kwin.Scripting",
                    "unloadScript", "s", [PLUGIN_NAME])
    except RuntimeError:
        pass
    script_id = (await _call(
        bus, kwin, "/Scripting", "org.kde.kwin.Scripting", "loadScript",
        "ss", [str(SCRIPT_PATH), PLUGIN_NAME],
    ))[0]
    await _call(bus, kwin, f"/Scripting/Script{script_id}",
                "org.kde.kwin.Script", "run")
    log.info("KWin cursor script loaded (id %s)", script_id)


async def start_kwin_bridge(on_position: PositionCallback) -> MessageBus | None:
    """Receive the global pointer position from a KWin script.

    Returns the bus connection on success, or None when KWin or the session bus
    is unavailable. The caller then keeps using xdotool.
    """
    try:
        bus = await MessageBus().connect()
    except Exception as error:  # noqa: BLE001 - any bus failure means no bridge
        log.warning("session bus unavailable, KWin cursor bridge disabled: %s", error)
        return None

    bus.export(OBJECT_PATH, CursorService(on_position))
    reply = await bus.request_name(SERVICE_NAME)
    if reply != RequestNameReply.PRIMARY_OWNER:
        log.warning("could not own %s on the session bus", SERVICE_NAME)
        bus.disconnect()
        return None

    try:
        await _load_script(bus)
    except Exception as error:  # noqa: BLE001 - KWin missing or script rejected
        log.warning("KWin cursor script unavailable, falling back to xdotool: %s", error)
        bus.disconnect()
        return None
    return bus
