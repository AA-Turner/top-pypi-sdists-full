"""Where a dispatched deploy keeps the run it started, so that a process that dies while following it leaves the run to another to follow.

`journal(j)` sets the journal for the block: the hosted worker stores each target's run on its job and stops following on shutdown; the CLI sets none and a deploy follows its run to the end."""

from __future__ import annotations

import time
from collections.abc import Iterator
from contextlib import contextmanager
from contextvars import ContextVar
from typing import Any, Protocol

from action_platform.core.exception import ActionPlatformError


class Suspended(Exception):
    """The process is shutting down, or the job lost its lock, while a run is followed: the run goes on and is followed again from the journal."""


class Cancelled(ActionPlatformError):
    """Someone cancelled the job: nothing more is started, and a run already dispatched goes on in its CI."""


class LockLost(Cancelled):
    """The connection that held the job's lock is gone, so another job may work on the same resource, and it stored no run to follow: nothing more is started."""


class Journal(Protocol):
    def known(self, target: str) -> dict[str, Any] | None:
        """The run stored for `target`, when one was started."""

    def started(self, target: str, run: dict[str, Any]) -> None:
        """Store the run of `target`: what `known` gives back."""

    def wait(self, seconds: float) -> bool:
        """Sleep up to `seconds`; True when the process is shutting down. Raises `Cancelled` once the job is cancelled."""

    def check(self) -> None:
        """Raise `Cancelled` when the job was cancelled; `LockLost`, or `Suspended` when it stored a run, once it lost its lock."""


_journal: ContextVar[Journal | None] = ContextVar(
    "action_platform_dispatch_journal", default=None
)


@contextmanager
def journal(j: Journal | None) -> Iterator[None]:
    token = _journal.set(j)

    try:
        yield
    finally:
        _journal.reset(token)


def current() -> Journal | None:
    return _journal.get()


def check() -> None:
    """Stop here, with `Cancelled`, when the job this runs for was cancelled."""
    j = _journal.get()

    if j is not None:
        j.check()


def pause(seconds: float) -> None:
    """Sleep between two polls of a run; raise `Suspended` when the process is shutting down."""
    j = _journal.get()

    if j is None:
        time.sleep(seconds)
        return

    if j.wait(seconds):
        raise Suspended("shutting down while a run is followed")
