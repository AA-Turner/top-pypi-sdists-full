"""Cancelling a run from another process: ``lazaret cancel`` or the web UI.

The request is a file in the run's folder. The run's own process sees it, stops what it
is doing, and cleans up after itself, so nothing here needs a process id or credentials.

A cancel, like Ctrl+C, is an exception raised wherever the main thread happens to be.
That is only safe where nothing would be left behind, so while a run is watched it can be
raised only inside ``allowed()``. Everywhere else, such as between asking for a machine
and knowing its id, or while one is deleted, it waits.
"""

from __future__ import annotations

import _thread
import json
import os
import signal
import threading
from collections.abc import Iterator
from contextlib import contextmanager, suppress
from datetime import UTC, datetime
from pathlib import Path
from types import FrameType, TracebackType

from lazaret_ml import run_log
from lazaret_ml.runs import RunState, RunStateError, RunStore, _write_atomic

CANCEL_NAME = "cancel.json"
POLL_SECONDS = 1.0
PREFIX = "cancelled by "  # how RunState.stopped starts for a cancelled run
MAX_NAME = 200


class CancelError(Exception):
    """The run cannot be cancelled."""


class Cancelled(KeyboardInterrupt):
    """Someone cancelled the run. Not an Exception, so no check takes it for a failure."""


class _State:
    held = 0  # above zero, an interruption waits
    waiting: KeyboardInterrupt | None = None


_state = _State()
_leftovers: list[str] = []


def _deliver() -> None:
    if _state.held == 0 and _state.waiting is not None:
        waiting, _state.waiting = _state.waiting, None
        raise waiting


class held:
    """Finish this block before a cancel or Ctrl+C takes effect."""

    def __enter__(self) -> None:
        self.before = _state.held
        _state.held = self.before + 1

    def __exit__(
        self,
        kind: type[BaseException] | None,
        exc: BaseException | None,
        trace: TracebackType | None,
    ) -> None:
        _state.held = self.before
        _deliver()


class allowed:
    """Let a cancel or Ctrl+C interrupt this block, inside one that is held."""

    def __enter__(self) -> None:
        self.before = _state.held
        _state.held = 0
        try:
            _deliver()
        except BaseException:
            _state.held = self.before
            raise

    def __exit__(
        self,
        kind: type[BaseException] | None,
        exc: BaseException | None,
        trace: TracebackType | None,
    ) -> None:
        _state.held = self.before


class Watch:
    """The run being watched, and who cancelled it, if anyone."""

    def __init__(self, folder: Path) -> None:
        self.folder = folder
        self.by: str | None = None
        self.closed = threading.Event()  # set once it is too late to cancel

    def check(self, *, last: bool = False) -> None:
        """Stop here if a cancel was asked for. After the ``last`` check none is taken."""
        if last:
            self.closed.set()
        self.by = self.by or requested(self.folder)
        if self.by is not None:
            _state.waiting = None
            raise Cancelled
        if _state.waiting is not None:
            waiting, _state.waiting = _state.waiting, None
            raise waiting


def leftover(what: str) -> None:
    """Note something that could not be cleaned up, to be said when the run is cancelled."""
    _leftovers.append(what)


def leftovers() -> list[str]:
    return list(_leftovers)


@contextmanager
def watch(folder: Path) -> Iterator[Watch]:
    """Act on a cancel of the run in ``folder``. Nothing is interrupted outside allowed()."""
    found = Watch(folder)
    _leftovers.clear()
    if threading.current_thread() is not threading.main_thread():
        yield found  # signals reach only the main thread; Watch.check still works
        return
    with suppress(OSError):
        (folder / CANCEL_NAME).unlink(missing_ok=True)
    done = threading.Event()
    asked = threading.Event()
    main = threading.main_thread().ident

    def handle(number: int, frame: FrameType | None) -> None:
        if asked.is_set():
            asked.clear()
            _state.waiting = Cancelled()
        elif _state.waiting is None:
            _state.waiting = KeyboardInterrupt()
        _deliver()

    def poll() -> None:
        while not done.wait(POLL_SECONDS) and not found.closed.is_set():
            by = requested(folder)
            if by is not None and not found.closed.is_set():
                found.by = by
                asked.set()
                if os.name == "posix" and main is not None:
                    signal.pthread_kill(main, signal.SIGINT)  # also ends a blocking call
                else:
                    _thread.interrupt_main()  # seen when the call in progress returns
                return

    before = signal.signal(signal.SIGINT, handle)
    _state.held, _state.waiting = 1, None
    poller = threading.Thread(target=poll, name="lazaret-cancel", daemon=True)
    poller.start()
    try:
        yield found
    finally:
        done.set()
        poller.join()
        signal.signal(signal.SIGINT, before)
        _state.held, _state.waiting = 0, None
        with suppress(OSError):
            (folder / CANCEL_NAME).unlink(missing_ok=True)


def requested(folder: Path) -> str | None:
    """Who asked to cancel the run in ``folder``."""
    try:
        by = json.loads((folder / CANCEL_NAME).read_text(encoding="utf-8"))["by"]
    except FileNotFoundError:
        return None
    except (OSError, ValueError, KeyError, TypeError):
        return "someone"  # the file is there: stopping is the safe reading of it
    return str(by)[:MAX_NAME]


def problem(folder: Path) -> str | None:
    """Why the run in ``folder`` cannot be cancelled now. None when it can."""
    busy = run_log.activity(folder)
    if busy is None or not busy["alive"]:
        return "nothing is working on this run, so there is nothing to cancel"
    if busy["command"] != "request":
        return f"`{busy['command']}` is working on it: press Ctrl+C where it was started"
    if busy["step"] == "promote":
        return "it is being signed and stored, which must finish"
    return None


def request(store: RunStore, run_id: str, by: str | None) -> RunState:
    """Ask the process working on a run to stop and clean up. It does so within seconds."""
    who = (by or "").strip()
    if not who or len(who) > MAX_NAME or not who.isprintable():
        raise CancelError("say who you are")
    try:
        run = store.load(run_id)
    except RunStateError as exc:
        raise CancelError(str(exc)) from exc
    folder = store.path(run_id).parent
    why = problem(folder)
    if why is not None:
        raise CancelError(f"cannot cancel run {run_id}: {why}")
    if requested(folder) is None:
        data = {"by": who, "at": datetime.now(UTC).isoformat(timespec="seconds")}
        _write_atomic(folder / CANCEL_NAME, json.dumps(data).encode())
    return run


def was_cancelled(run: RunState) -> bool:
    return (run.stopped or "").startswith(PREFIX)
