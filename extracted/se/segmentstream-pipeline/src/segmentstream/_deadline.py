"""The deadline of the work at hand, on the worker's own monotonic clock.

A worker that knows how long its work may still take (the SegmentStream engine, in a leg of a
step: see ``docs/pipeline-engine-continuation-spec.md``) states it with :func:`within` around
that work. Code underneath reads it with :func:`current` wherever it would otherwise keep
trying without end (a refresh of the deployment's Google credentials, a request about a
warehouse job, the drop of a table), and tries again only while the deadline has not passed.

Work that ends other work (dropping what a failed attempt made, asking BigQuery to cancel a job
it left running) takes a deadline of its own from the one in force, :meth:`Deadline.ending`: a
few seconds from now, and never past the point the leg keeps for recording its outcome.

A deadline is the worker reading its own clock about its own work. It decides when the worker
stops trying, and nothing else: what another party did is still read from a fact, never from
the time. Where nothing states one (a service route, a launch, the Dagster path), code that
needs a bound takes :func:`bounded`: :data:`DEFAULT_SECONDS` from now on the process's own
clock.

The engine's own requests about its work (a wait on a warehouse job, its submission and
lookups, the work that ends a leg) are sent with :func:`sending_within`, which also makes the
deadline govern each HTTP request: the warehouse client's transport (see
:func:`segmentstream.warehouse._leg.bound_requests`) gives each one what is left of it at the
moment it is sent, after any refresh of credentials before it, and sends none once it has passed,
raising :class:`DeadlinePassed`. A credential refresh inside such a request keeps to it too: no
token request is started with nothing left. The other requests of a leg's work state no such
deadline and go as their client sends them.
"""

from __future__ import annotations

import time
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from contextvars import ContextVar
from dataclasses import dataclass

#: How long work that no worker states a deadline for keeps trying: a service route, a launch,
#: anything outside a leg.
DEFAULT_SECONDS = 60.0


@dataclass(frozen=True)
class Deadline:
    """When the work at hand stops trying, on the worker's own monotonic clock."""

    #: The value of ``clock`` at which the work stops trying.
    at: float
    clock: Callable[[], float] = time.monotonic
    #: How the worker pauses its own work, on ``clock``.
    sleep: Callable[[float], None] = time.sleep
    #: The value of ``clock`` past which no work that ends this work may run (see
    #: :meth:`ending`); None when nothing but ``at`` is known.
    end: float | None = None

    def remaining(self) -> float:
        """Seconds left, never negative."""
        return max(0.0, self.at - self.clock())

    @property
    def passed(self) -> bool:
        return self.clock() >= self.at

    def ending(self, seconds: float) -> Deadline:
        """The deadline of work that ends this work (dropping what it made, cancelling a job it
        left running): ``seconds`` from now, and never past :attr:`end`, or, without one, past
        :attr:`at`. It may come after :attr:`at`: a leg's ending work runs once its budget is
        spent."""
        limit = self.at if self.end is None else self.end
        return Deadline(min(self.clock() + seconds, limit), self.clock, self.sleep, self.end)


class DeadlinePassed(TimeoutError):  # noqa: N818 - named for what happened, as TimeoutError is
    """No time was left to send a request under the deadline that governs it.

    A ``TimeoutError``, so it passes as any timed-out request does; the BigQuery client's own
    retry does not try it again, so the deadline having passed never turns into another request
    or another pause."""


_CURRENT: ContextVar[Deadline | None] = ContextVar("segmentstream_deadline", default=None)
_SENDING: ContextVar[Deadline | None] = ContextVar("segmentstream_request_deadline", default=None)


def current() -> Deadline | None:
    """The deadline the worker stated for the work at hand, or None outside such work."""
    return _CURRENT.get()


def sending() -> Deadline | None:
    """The deadline each HTTP request sent in this context keeps to (see
    :func:`sending_within`), or None: requests go with the timeouts their callers give."""
    return _SENDING.get()


def bounded(seconds: float = DEFAULT_SECONDS) -> Deadline:
    """The deadline in force, or, where none is, ``seconds`` from now on the process's clock."""
    deadline = _CURRENT.get()
    if deadline is not None:
        return deadline
    # The process's clock as it is now, so a test that replaces it is followed.
    return Deadline(time.monotonic() + seconds, time.monotonic, time.sleep)


@contextmanager
def within(deadline: Deadline | None) -> Iterator[Deadline | None]:
    """States ``deadline`` for the work inside the block, in this context; None states none.

    It replaces the deadline in force, so work that ends a leg can be given more time than the
    leg's spent budget leaves. The block's end restores what was in force, however it ends.
    """
    token = _CURRENT.set(deadline)
    try:
        yield deadline
    finally:
        _CURRENT.reset(token)


@contextmanager
def sending_within(deadline: Deadline) -> Iterator[Deadline]:
    """States ``deadline`` for the work inside the block, as :func:`within` does, and makes it
    govern each HTTP request sent in it: the request is given what is left of it when it is
    sent, and none is sent once it has passed (:class:`DeadlinePassed`). A token request a
    refresh of credentials makes inside the block keeps to it the same way."""
    work, each = _CURRENT.set(deadline), _SENDING.set(deadline)
    try:
        yield deadline
    finally:
        _SENDING.reset(each)
        _CURRENT.reset(work)


class Pacing:
    """The pauses between the tries of one piece of work: growing, and never past its deadline."""

    def __init__(self, deadline: Deadline, *, first: float = 0.5, most: float = 4.0) -> None:
        self.deadline = deadline
        self._next = first
        self._most = most

    def pause(self) -> bool:
        """Pauses before the next try, longer each time; False, without pausing, when no time is
        left to try again."""
        left = self.deadline.remaining()
        if left <= 0:
            return False
        self.deadline.sleep(min(self._next, left))
        self._next = min(self._next * 2, self._most)
        return not self.deadline.passed


__all__ = [
    "DEFAULT_SECONDS",
    "Deadline",
    "DeadlinePassed",
    "Pacing",
    "bounded",
    "current",
    "sending",
    "sending_within",
    "within",
]
