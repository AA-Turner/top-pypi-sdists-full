"""Stop a server whose listening socket the event loop has closed.

Measured on the owner's machine, 2026-12-13. The web process stopped
accepting connections on port 8000 and the page went dark, while the process
stayed alive: it still listened on 8443 (its HTTPS listener), uvicorn's
``Server.main_loop`` was still sleeping normally, and nothing was logged. The
supervisor saw a live child and restarted nothing.

The cause is in the standard library. On Windows the proactor event loop
accepts connections in a loop (``asyncio/proactor_events.py``,
``_start_serving``). When ``accept`` raises ``OSError`` (on Windows
typically WinError 64, "the specified network name is no longer available",
after a client drops mid-handshake), it reports ``"Accept failed on a
socket"`` to the loop's exception handler and then CLOSES the listening
socket. Nothing reopens it. The default handler writes the report to the
``asyncio`` logger, which under ``pythonw`` reached no file at all.

The guard installs a loop exception handler that recognises that report,
logs it as an error on the ``agntspace`` logger (so it reaches the log files
and /logs), records a ``listener_closed`` supervisor event, and asks uvicorn
to stop. The process then exits (the exit watchdog bounds the teardown) and
its supervisor starts a fresh one with every listener open. Restarting is
the honest repair: uvicorn has no way to re-open a socket it already serves,
and a process that keeps running with a closed port is the failure itself.

Every listener in the process shares the server's loop (the HTTPS listener
and the IPv6 loopback twin are tasks on it), so one handler covers all of
them. Standard library only; nothing here imports the application.
"""

from __future__ import annotations

import asyncio
import logging
import os
from collections.abc import Callable
from typing import Any

log = logging.getLogger(__name__)

#: The message ``asyncio`` passes to the exception handler right before it
#: closes a listening socket for good (proactor_events._start_serving).
ACCEPT_FAILED = "Accept failed on a socket"


def is_listener_closed(context: dict[str, Any]) -> bool:
    """True for the loop report that means a listening socket was closed."""
    return context.get("message") == ACCEPT_FAILED and isinstance(context.get("exception"), OSError)


def _address(sock: Any) -> str:
    """``host:port`` of the socket the report names, or ``unknown``."""
    try:
        name = sock.getsockname()
    except (OSError, AttributeError, ValueError):
        return "unknown"
    if isinstance(name, tuple) and len(name) >= 2:
        return f"{name[0]}:{name[1]}"
    return str(name)


def install_listener_guard(
    loop: asyncio.AbstractEventLoop,
    server: Any,
    *,
    record_event: Callable[[dict], None] | None = None,
) -> None:
    """Chain a handler onto ``loop`` that stops ``server`` when a listener closes.

    Any previous handler still runs for every report, this one included, so
    the guard adds behaviour and removes none.
    """
    previous = loop.get_exception_handler()

    def handler(lp: asyncio.AbstractEventLoop, context: dict[str, Any]) -> None:
        if is_listener_closed(context) and not getattr(server, "should_exit", False):
            exc = context.get("exception")
            address = _address(context.get("socket"))
            log.error(
                "The listening socket %s was closed after an accept failure (%s); "
                "stopping this server so its supervisor starts a fresh one",
                address, exc, exc_info=exc,
            )
            if record_event is not None:
                try:
                    record_event({
                        "kind": "listener_closed",
                        "address": address,
                        "error": repr(exc)[:300],
                        "pid": os.getpid(),
                    })
                except Exception:  # noqa: BLE001 — recording must not stop the repair
                    log.debug("listener_closed event not recorded", exc_info=True)
            server.should_exit = True
        if previous is not None:
            previous(lp, context)
        else:
            lp.default_exception_handler(context)

    loop.set_exception_handler(handler)


def guard_server_listeners(
    server: Any, *, record_event: Callable[[dict], None] | None = None,
) -> None:
    """Install the guard on the loop ``server`` runs on, as it starts.

    uvicorn creates the loop inside ``Server.run`` and calls
    ``await self.startup(sockets=...)`` on it, so wrapping ``startup`` on the
    instance is the first moment the right loop exists. The guard goes in
    before the listeners open, so a failure from the first accept is covered.
    """
    original = server.startup

    async def startup(*args: Any, **kwargs: Any) -> Any:
        install_listener_guard(asyncio.get_running_loop(), server, record_event=record_event)
        return await original(*args, **kwargs)

    server.startup = startup
