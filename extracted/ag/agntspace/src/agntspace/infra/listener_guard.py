"""Keep a server's port open when a client hangs up, and stop it if the port is lost.

Two layers. The accept retry skips a client that left before it was accepted
and keeps listening. The guard stops a server whose listening socket was
closed anyway, so its supervisor starts a fresh one.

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
its supervisor starts a fresh one with every listener open. A process that
keeps running with a closed port is the failure itself.

That restart is slow. On 2026-12-25 shutdown took a minute on a busy loop and
boot three more, for one client that hung up. Measured the same day with real
sockets: WinError 64 describes the one connection that was reset while it
waited to be accepted, and the same listening socket accepts the next client.
Only the loop's reaction, closing the socket, loses the port. So the retry
sits below the loop, on the proactor's ``accept``: the loop never sees the
error of a client that left, and nothing has to be reopened. A listener that
keeps failing for ``GIVE_UP_AFTER_S`` goes to the guard after all.

Every listener in the process shares the server's loop (the HTTPS listener
and the IPv6 loopback twin are tasks on it), so one retry and one handler
cover all of them. Standard library only; nothing here imports the application.
"""

from __future__ import annotations

import asyncio
import logging
import os
import time
from collections.abc import Callable
from typing import Any

log = logging.getLogger(__name__)

#: The message ``asyncio`` passes to the exception handler right before it
#: closes a listening socket for good (proactor_events._start_serving).
ACCEPT_FAILED = "Accept failed on a socket"

#: Windows errors that describe the one client being accepted, never the
#: listening socket. 64 is the one observed in production and reproduced; the
#: others are the documented codes for a connection that was reset, aborted or
#: gone by the time its accept finished.
CLIENT_GONE = frozenset({
    64,     # ERROR_NETNAME_DELETED
    1236,   # ERROR_CONNECTION_ABORTED
    10053,  # WSAECONNABORTED
    10054,  # WSAECONNRESET
    10057,  # WSAENOTCONN
})

# arch:deterministic — structural safety net (bounds on a retry loop), not strategy.
#: A listener that has failed without a break for this long is broken, not unlucky.
GIVE_UP_AFTER_S = 60.0
#: An accept that waited this long was listening, so a failure after it starts a
#: new run: a quiet hour between two lost clients is not an hour of failing.
QUIET_S = 1.0
#: Each failure normally uses up one waiting client, so the first ones retry at
#: once. A longer run is slowed down so it can never spin the loop.
FAST_RETRIES = 100
SLOW_RETRY_S = 0.05
#: Lost clients are reported together: a burst after this short wait, and at
#: most one log line and one supervisor event per ``REPORT_EVERY_S``.
REPORT_AFTER_S = 1.0
REPORT_EVERY_S = 60.0


def is_listener_closed(context: dict[str, Any]) -> bool:
    """True for the loop report that means a listening socket was closed."""
    return context.get("message") == ACCEPT_FAILED and isinstance(context.get("exception"), OSError)


def is_client_gone(exc: BaseException | None) -> bool:
    """True when an accept failed because its client had already left."""
    return isinstance(exc, OSError) and getattr(exc, "winerror", None) in CLIENT_GONE


def _is_lost_client_task(context: dict[str, Any]) -> bool:
    """True for the stdlib's second report of a client the retry has handled.

    ``IocpProactor.accept`` starts a helper task per connection that nobody
    awaits, so each lost client would also log a traceback of its own.
    """
    if not is_client_gone(context.get("exception")):
        return False
    get_coro = getattr(context.get("future"), "get_coro", None)
    return getattr(get_coro() if get_coro else None, "__name__", "") == "accept_coro"


def _address(sock: Any) -> str:
    """``host:port`` of the socket the report names, or ``unknown``."""
    try:
        name = sock.getsockname()
    except (OSError, AttributeError, ValueError):
        return "unknown"
    if isinstance(name, tuple) and len(name) >= 2:
        return f"{name[0]}:{name[1]}"
    return str(name)


class _LostClients:
    """Counts clients that left before they were accepted; reports in batches."""

    def __init__(
        self, loop: asyncio.AbstractEventLoop, record_event: Callable[[dict], None] | None,
    ) -> None:
        self._loop = loop
        self._record_event = record_event
        self._count = 0
        self._last: tuple[str, str] = ("", "")
        self._next_report = 0.0
        self._scheduled = False

    def add(self, listener: Any, exc: BaseException) -> None:
        self._count += 1
        self._last = (_address(listener), repr(exc)[:300])
        if not self._scheduled:
            self._scheduled = True
            wait = max(REPORT_AFTER_S, self._next_report - time.monotonic())
            self._loop.call_later(wait, self._report)

    def _report(self) -> None:
        count, self._count = self._count, 0
        address, error = self._last
        self._scheduled = False
        self._next_report = time.monotonic() + REPORT_EVERY_S
        log.warning(
            "%d client(s) hung up before they were accepted (last on %s: %s); still listening",
            count, address, error,
        )
        if self._record_event is not None:
            try:
                self._record_event({
                    "kind": "accept_client_gone",
                    "address": address,
                    "count": count,
                    "error": error,
                    "pid": os.getpid(),
                })
            except Exception:  # noqa: BLE001 — recording must not stop the server
                log.debug("accept_client_gone event not recorded", exc_info=True)


class _PersistentAccept(asyncio.Future):
    """One accept that outlives clients which leave while it is pending.

    The loop holds this future as it would the proactor's own: it gets the
    next connection that works, or an error that is about the listener.
    """

    def __init__(
        self,
        accept: Callable[[Any], asyncio.Future],
        listener: Any,
        lost: _LostClients,
        *,
        loop: asyncio.AbstractEventLoop,
    ) -> None:
        super().__init__(loop=loop)
        self._accept = accept
        self._listener = listener
        self._lost = lost
        self._pending: Any = None  # the proactor's future, or a timer before a retry
        self._failures = 0
        self._failing_since = 0.0
        self._tried_at = 0.0
        self._try()

    def _try(self) -> None:
        if self.done():
            return
        self._tried_at = time.monotonic()
        try:
            attempt = self._accept(self._listener)
        except OSError as exc:
            self._failed(exc)
            return
        self._pending = attempt
        attempt.add_done_callback(self._settled)

    def _settled(self, attempt: asyncio.Future) -> None:
        exc = None if attempt.cancelled() else attempt.exception()
        if self.done():
            # Cancelled by a stopping server after a client had been accepted.
            if not attempt.cancelled() and exc is None:
                attempt.result()[0].close()
        elif attempt.cancelled():
            super().cancel()
        elif exc is None:
            self.set_result(attempt.result())
        else:
            self._failed(exc)

    def _failed(self, exc: BaseException) -> None:
        now = time.monotonic()
        if self._failures == 0 or now - self._tried_at >= QUIET_S:
            self._failures = 0
            self._failing_since = now
        self._failures += 1
        if (
            not is_client_gone(exc)
            or self._listener.fileno() == -1
            or now - self._failing_since >= GIVE_UP_AFTER_S
        ):
            self.set_exception(exc)
            return
        self._lost.add(self._listener, exc)
        delay = 0.0 if self._failures <= FAST_RETRIES else SLOW_RETRY_S
        self._pending = self.get_loop().call_later(delay, self._try)

    def cancel(self, msg: Any = None) -> bool:
        # The pending operation first: the loop closes the listener right after.
        if self._pending is not None and not self.done():
            self._pending.cancel()
        return super().cancel(msg=msg)


def keep_accepting(
    loop: asyncio.AbstractEventLoop,
    *,
    record_event: Callable[[dict], None] | None = None,
) -> bool:
    """Make ``loop`` skip clients that hang up instead of closing the port.

    Returns False on a loop without a proactor (macOS, Linux), whose accept
    loop never closes the listener for a lost client.
    """
    proactor = getattr(loop, "_proactor", None)
    if proactor is None:
        return False
    accept = proactor.accept
    lost = _LostClients(loop, record_event)

    def persistent_accept(listener: Any) -> asyncio.Future:
        return _PersistentAccept(accept, listener, lost, loop=loop)

    proactor.accept = persistent_accept
    return True


def install_listener_guard(
    loop: asyncio.AbstractEventLoop,
    server: Any,
    *,
    record_event: Callable[[dict], None] | None = None,
) -> None:
    """Chain a handler onto ``loop`` that stops ``server`` when a listener closes.

    Any previous handler still runs for every report, this one included. The
    one exception is the stdlib's duplicate report of a client that hung up,
    which ``keep_accepting`` has already counted.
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
        if _is_lost_client_task(context):
            return
        if previous is not None:
            previous(lp, context)
        else:
            lp.default_exception_handler(context)

    loop.set_exception_handler(handler)


def guard_server_listeners(
    server: Any, *, record_event: Callable[[dict], None] | None = None,
) -> None:
    """Install the accept retry and the guard on the loop ``server`` runs on.

    uvicorn creates the loop inside ``Server.run`` and calls
    ``await self.startup(sockets=...)`` on it, so wrapping ``startup`` on the
    instance is the first moment the right loop exists. The guard goes in
    before the listeners open, so a failure from the first accept is covered.
    """
    original = server.startup

    async def startup(*args: Any, **kwargs: Any) -> Any:
        loop = asyncio.get_running_loop()
        keep_accepting(loop, record_event=record_event)
        install_listener_guard(loop, server, record_event=record_event)
        return await original(*args, **kwargs)

    server.startup = startup
