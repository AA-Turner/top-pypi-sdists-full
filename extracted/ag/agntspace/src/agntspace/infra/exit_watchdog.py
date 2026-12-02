"""Make a server process that has decided to stop actually stop.

Measured on the owner's machine, 2026-11-22. After a computer start, the
web and worker processes both failed application startup about a second
into their lifespan. uvicorn 0.52 answers a failed startup with
``sys.exit(3)`` from INSIDE the event loop, so the ``SystemExit`` then
passes through ``asyncio.run``'s teardown, which waits for the default
executor's threads, and after that through interpreter shutdown, which
joins those same threads again with no timeout. One ``to_thread`` call that
never returns is enough: the process stays alive forever with no server in
it. The boot shell's socket was already closed, so port 8000 refused every
connection, and because the process still existed the supervisor saw
nothing to restart. The page stayed dark until someone noticed.

This module arms a daemon thread beside ``uvicorn.Server.run``. It waits for
the server to decide to stop (``should_exit``, or the lifespan's own
``should_exit`` on a failed startup, which uvicorn does not copy onto the
server before it exits), gives the normal teardown a grace period, and if
the process is still here after that, records why and ends it with
``os._exit``. A server that never started exits 3, the code the supervisor
already treats as "respawn with backoff".

Standard library only, and nothing here imports the application.
"""

from __future__ import annotations

import logging
import os
import threading
import time
from collections.abc import Callable
from typing import Any

log = logging.getLogger(__name__)

# arch:deterministic — structural safety net (a bound on teardown time), not strategy.
NEVER_STARTED_GRACE_S = 15.0
# A started server's lifespan shutdown closes databases and flushes queues;
# give it far longer before treating it as stuck.
STOPPING_GRACE_S = 90.0
_POLL_S = 0.5

NEVER_STARTED_EXIT_CODE = 3
STALLED_STOP_EXIT_CODE = 1


def stop_requested(server: Any) -> bool:
    """True once the server or its lifespan has decided to stop."""
    if getattr(server, "should_exit", False):
        return True
    lifespan = getattr(server, "lifespan", None)
    return bool(getattr(lifespan, "should_exit", False))


def _flush_logging() -> None:
    for name in ("agntspace", "uvicorn.error", ""):
        for handler in logging.getLogger(name).handlers:
            try:
                handler.flush()
            except Exception:  # noqa: BLE001 — flushing is best effort before a hard exit
                pass


def arm_exit_watchdog(
    server: Any,
    *,
    record_event: Callable[[dict], None] | None = None,
    never_started_grace: float = NEVER_STARTED_GRACE_S,
    stopping_grace: float = STOPPING_GRACE_S,
    poll: float = _POLL_S,
    exit_process: Callable[[int], None] = os._exit,
    clock: Callable[[], float] = time.monotonic,
) -> threading.Thread:
    """Start the watchdog for ``server`` and return its (daemon) thread.

    The thread does nothing until the server decides to stop. If the process
    is still running ``grace`` seconds after that, it logs, records a
    ``server_exit_stalled`` event, flushes the log handlers and calls
    ``exit_process``. A process that exits normally takes the thread with it.
    """

    def _watch() -> None:
        while not stop_requested(server):
            time.sleep(poll)
        started = bool(getattr(server, "started", False))
        grace = stopping_grace if started else never_started_grace
        deadline = clock() + grace
        while clock() < deadline:
            time.sleep(poll)
        code = STALLED_STOP_EXIT_CODE if started else NEVER_STARTED_EXIT_CODE
        alive = sorted(
            t.name for t in threading.enumerate()
            if t is not threading.current_thread() and not t.daemon
        )
        log.error(
            "Server process did not exit %.0fs after it %s; ending it (rc=%d). "
            "Threads still running: %s",
            grace, "began stopping" if started else "failed to start", code,
            ", ".join(alive) or "none",
        )
        if record_event is not None:
            try:
                record_event({
                    "kind": "server_exit_stalled",
                    "started": started,
                    "grace_seconds": grace,
                    "exit_code": code,
                    "threads": alive,
                })
            except Exception:  # noqa: BLE001 — the exit must happen even if recording fails
                log.warning("could not record server_exit_stalled", exc_info=True)
        _flush_logging()
        exit_process(code)

    thread = threading.Thread(target=_watch, name="agnt-exit-watchdog", daemon=True)
    thread.start()
    return thread
