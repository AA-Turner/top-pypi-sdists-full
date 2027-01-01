# @scry.entry
# id: code.dashboard-stall-watch~912c3158
# kind: code
# status: active
# weight: 0.6
# tags: ["topic:dashboard", "dashboard", "topic:performance", "performance",
#        "topic:stall", "stall", "topic:shutdown", "shutdown", "sigterm",
#        "scope:runtime", "runtime", "faulthandler"]
# summary: >
#   How reflect-dash says why it was slow and how it stops. Three parts:
#   when the event loop does not run for STALL_S, faulthandler writes every
#   thread's stack to agent/runtime/state/dash-stalls.log (SIGUSR1 writes
#   them on demand); a request that takes SLOW_REQUEST_S or more to answer
#   is logged with its path and time, also when its client has gone; and
#   serve() gives open connections GRACE_S after SIGTERM and ends the
#   process after EXIT_S whatever is still running.
#   Also: dashboard freeze, hang, stall dump, stack dump without py-spy,
#   slow request log, "slow request:", "event loop stalled", SIGTERM
#   ignored, SIGKILL on restart, timeout_graceful_shutdown, hard exit.
# rationale: >
#   On 2026-12-30 the dashboard froze for seconds at a time and nothing
#   recorded what it was doing (py-spy needs root here), and on restart the
#   old process waited on open connections until it was killed.
# applies: >
#   finding why the dashboard was slow or frozen, reading dash-stalls.log,
#   dumping the dashboard's stacks, changing how reflect-dash starts or
#   stops
# seeded_questions:
#   - "Why did the dashboard freeze?"
#   - "How do I get a stack dump of the running dashboard?"
#   - "Why did reflect-dash not exit on SIGTERM?"
#   - "dashboard slow request log event loop stalled"
# @scry.entry.end
"""Stall dumps, a slow-request log and a bounded stop for reflect-dash."""
from __future__ import annotations

import asyncio
import datetime as dt
import faulthandler
import logging
import os
import signal
import sys
import threading
import time
from pathlib import Path

import uvicorn

_log = logging.getLogger("uvicorn.error")

STALL_S = 3.0           # a loop silent this long has its stacks written
BEAT_S = 1.0            # how often the loop re-arms the dump
MAX_DUMP_BYTES = 5_000_000
SLOW_REQUEST_S = 3.0
#: Routes that hold a request open on purpose.
LONG_POLLS = ("/voice/questions/settled", "/voice/look/wait", "/voice/live",
              "/voice/music/")
GRACE_S = 10            # open connections and requests, after SIGTERM
EXIT_S = 25.0           # then the process ends, whatever still runs


def dump_path(root) -> Path:
    return Path(root) / "agent" / "runtime" / "state" / "dash-stalls.log"


def _open_dump(path: Path):
    path.parent.mkdir(parents=True, exist_ok=True)
    try:
        if path.stat().st_size > MAX_DUMP_BYTES:
            os.replace(path, path.with_name(path.name + ".1"))
    except FileNotFoundError:
        pass
    return open(path, "a", encoding="utf-8")


def _note(fh, text: str) -> None:
    now = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    fh.write(f"{now} pid {os.getpid()}: {text}\n")
    fh.flush()


async def watch_loop(path: Path, *, stall_s: float = STALL_S,
                     beat_s: float = BEAT_S) -> None:
    """Run on the loop to be watched, until cancelled. faulthandler's own
    thread writes the stacks, so it works while a thread holds the GIL."""
    fh = _open_dump(path)
    user_signal = getattr(signal, "SIGUSR1", None)
    if user_signal is not None:
        faulthandler.register(user_signal, file=fh, all_threads=True)
    try:
        while True:
            faulthandler.dump_traceback_later(stall_s, file=fh)
            start = time.monotonic()
            await asyncio.sleep(beat_s)
            took = time.monotonic() - start
            if took >= stall_s:
                text = (f"event loop stalled {took:.1f}s "
                        f"(the stacks above were taken {stall_s:g}s in)")
                _note(fh, text)
                _log.warning("%s: %s", text, path)
                if fh.tell() > MAX_DUMP_BYTES:
                    faulthandler.cancel_dump_traceback_later()
                    fh.close()
                    fh = _open_dump(path)
                    if user_signal is not None:
                        faulthandler.register(user_signal, file=fh, all_threads=True)
    finally:
        faulthandler.cancel_dump_traceback_later()
        if user_signal is not None:
            faulthandler.unregister(user_signal)
        fh.close()


class SlowRequestMiddleware:
    """Log a request whose answer took ``slow_s`` or more to start. A
    request whose client has gone is logged too: uvicorn's access log
    leaves it out."""

    def __init__(self, app, slow_s: float = SLOW_REQUEST_S,
                 skip: tuple[str, ...] = LONG_POLLS):
        self.app, self.slow_s, self.skip = app, slow_s, skip

    async def __call__(self, scope, receive, send):
        path = scope.get("path", "")
        if scope["type"] != "http" or path.startswith(self.skip):
            return await self.app(scope, receive, send)
        start = time.monotonic()
        answered: list[float] = []

        async def _send(message):
            if message["type"] == "http.response.start" and not answered:
                answered.append(time.monotonic())
            await send(message)

        try:
            await self.app(scope, receive, _send)
        finally:
            took = (answered[0] if answered else time.monotonic()) - start
            if took >= self.slow_s:
                # The path only: a query string can carry what was typed.
                _log.warning("slow request: %s %s took %.1fs",
                             scope.get("method", ""), path, took)


class _Server(uvicorn.Server):
    def __init__(self, config, *, path: Path | None, exit_s: float):
        super().__init__(config)
        self._dump, self._exit_s = path, exit_s
        self._deadline: threading.Timer | None = None

    def handle_exit(self, sig, frame):
        super().handle_exit(sig, frame)
        if self._deadline is None:
            self._deadline = threading.Timer(self._exit_s, self._end_now)
            self._deadline.daemon = True
            self._deadline.start()

    def _end_now(self) -> None:
        sys.stderr.write(f"reflect-dash: still running {self._exit_s:g}s after "
                         "the signal to stop; ending the process\n")
        sys.stderr.flush()
        os._exit(1)

    async def serve(self, sockets=None):
        watch = (asyncio.create_task(watch_loop(self._dump))
                 if self._dump is not None else None)
        try:
            await super().serve(sockets=sockets)
        finally:
            if watch is not None:
                watch.cancel()


def serve(app, *, host: str, port: int, root=None, log_level: str = "info",
          grace_s: int = GRACE_S, exit_s: float = EXIT_S) -> None:
    """``uvicorn.run`` with the stall dump and a stop that always ends."""
    config = uvicorn.Config(app, host=host, port=port, log_level=log_level,
                            timeout_graceful_shutdown=grace_s)
    server = _Server(config, path=dump_path(root) if root else None, exit_s=exit_s)
    try:
        server.run()
    except KeyboardInterrupt:
        pass
    if not server.started:
        sys.exit(3)
