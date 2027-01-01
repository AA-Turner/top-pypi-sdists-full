"""A leg: the one function invocation a part of a step's work runs in, and its budget.

A step that outlasts one invocation runs as several legs (see
``docs/pipeline-engine-continuation-spec.md``). The caller that owns the legs (the SegmentStream
engine) hands the code that waits a :class:`LegBudget`: the worker's own clock about its own
work. It decides when the worker yields and nothing else; what another party did is still read
from a fact, never from the time. Code that waits on a warehouse job stops waiting once the
budget is spent and raises :class:`LegEnded`, which unwinds the step's function to the caller,
who ends the leg and carries what the next one needs.

The caller also states the budget as the deadline of the leg's work (:meth:`LegBudget.work`,
:mod:`segmentstream._deadline`), so a credential refresh and the warehouse's requests about its
jobs keep trying a passing failure only while the leg has time; work that ends the leg takes
the deadline :meth:`~segmentstream._deadline.Deadline.ending` gives. :func:`send_within` sends
one request bounded so. :func:`bound_requests` makes a warehouse client's transport hold each
of these requests to its deadline at the moment it is sent.

Without a budget nothing here applies: a caller that hands none (the Dagster path, a test) gets
waits that last as long as their job, exactly as before legs existed.
"""

from __future__ import annotations

import time
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

import requests
from requests.adapters import BaseAdapter

from segmentstream._deadline import Deadline, DeadlinePassed, Pacing, sending, sending_within
from segmentstream.warehouse._errors import is_transient

#: How long the cleanup of a step (the drops of its tables, the pushes of their expiry at a
#: leg's end) and the report that a commit it cancelled ended take at most, each, from the
#: deadline in force (see :meth:`~segmentstream._deadline.Deadline.ending`).
CLEANUP_SECONDS = 30.0


class LegEnded(BaseException):
    """The leg's budget is spent while its step still has work: the leg ends, the step does not.

    A ``BaseException`` so an author's ``except Exception`` cannot swallow it. It is a signal,
    not a failure: nothing it passes through may record the step failed, drop what a later leg
    needs (a staging or scratch table, a publication seat) or cancel the job being waited on.
    """


@dataclass(frozen=True)
class LegBudget:
    """When a leg stops starting work and stops waiting, on the worker's own monotonic clock."""

    #: The value of ``clock`` at which the budget is spent.
    deadline: float
    clock: Callable[[], float] = time.monotonic
    #: The value of ``clock`` at which the platform stops the invocation, when the caller knows
    #: it: past the budget, the leg still flushes, renews its seats and records its outcome.
    limit: float | None = None
    #: How the worker pauses its own work, on ``clock``.
    sleep: Callable[[float], None] = time.sleep

    def remaining(self) -> float:
        """Seconds left, never negative."""
        return max(0.0, self.deadline - self.clock())

    @property
    def spent(self) -> bool:
        return self.clock() >= self.deadline

    def fits(self, seconds: float) -> bool:
        """Whether work expected to take ``seconds`` still ends inside the budget."""
        return self.clock() + seconds <= self.deadline

    def work(self) -> Deadline:
        """The budget as the deadline of the leg's own work, on the same clock. The work that
        ends the leg (:meth:`~segmentstream._deadline.Deadline.ending`) may run past it, never
        past halfway from the budget's end to the invocation's limit (see :meth:`closing`)."""
        end = self.deadline if self.limit is None else (self.deadline + self.limit) / 2
        return Deadline(self.deadline, self.clock, self.sleep, end)

    def closing(self, seconds: float) -> float:
        """The value of ``clock`` by which work an ending attempt does before its outcome is
        recorded (stopping a warehouse job it left running) stops: ``seconds`` from now, and
        never past halfway from the budget's end to the invocation's limit, so the other half
        of what the budget kept back still records the outcome, even after a failure that came
        once the budget was spent. Without a known limit, never past the budget's end."""
        return self.work().ending(seconds).at


def send_within[T](
    deadline: Deadline,
    request: Callable[[float], T],
    *,
    what: str,
    pacing: Pacing | None = None,
) -> T:
    """Sends one warehouse request bounded by ``deadline``, and returns its answer.

    ``request`` sends it once, with the client's own retry off (its deadline is ten minutes) and
    the seconds it is given as its transport timeout: what is left of the deadline. A transient
    failure is tried again after a pause (``pacing``'s, growing) while time is left. The
    deadline governs the request while it is sent (:func:`~segmentstream._deadline.
    sending_within`): a refresh of credentials inside it keeps to it, and the client's transport
    (:func:`bound_requests`) gives the request what is left once that refresh is done. Raises
    the last failure, or :class:`TimeoutError` when no time is left to send the request at all;
    ``what`` says what it was for.
    """
    pacing = pacing or Pacing(deadline)
    while True:
        left = deadline.remaining()
        if left <= 0:
            raise TimeoutError(f"No time was left to {what}.")
        try:
            with sending_within(deadline):
                return request(left)
        except Exception as error:
            if not is_transient(error) or not pacing.pause():
                raise


def bound_requests[C](client: C) -> C:
    """Holds each HTTP request ``client`` sends under a deadline that governs requests
    (:func:`~segmentstream._deadline.sending_within`) to that deadline, and returns ``client``.

    The bound sits in the client's transport, below its credentials, where a request is actually
    sent: it is given what is left of the deadline at that moment, after any refresh of
    credentials before it, whatever timeout its caller or the client chose (the BigQuery client
    raises a result poll's to two minutes, and sends a job's submission with none). None is sent
    once the deadline has passed, and a request that fails once it has passed fails with
    :class:`~segmentstream._deadline.DeadlinePassed`, which the client's own retry does not try
    again. A request sent with no such deadline in force goes exactly as before. A client
    without a ``requests`` session (a stand-in) is returned unchanged.
    """
    # The client's authorized session (google-cloud-core makes it on first use): its adapters
    # send each request once the credentials have been applied, a refresh included.
    session = getattr(client, "_http", None)
    if isinstance(session, requests.Session):
        for prefix, adapter in list(session.adapters.items()):
            if not isinstance(adapter, _DeadlineAdapter):
                session.mount(prefix, _DeadlineAdapter(adapter))
    return client


class _DeadlineAdapter(BaseAdapter):
    """A ``requests`` transport adapter that holds each request it sends to the deadline that
    governs requests in its context (see :func:`bound_requests`), and sends it with ``inner``."""

    def __init__(self, inner: BaseAdapter) -> None:
        super().__init__()
        self._inner = inner

    def send(
        self,
        request: Any,
        stream: bool = False,
        timeout: Any = None,
        verify: Any = True,
        cert: Any = None,
        proxies: Any = None,
    ) -> Any:
        deadline = sending()
        if deadline is not None:
            left = deadline.remaining()
            if left <= 0:
                raise DeadlinePassed(f"No time was left to send {request.method} {_path(request)}.")
            timeout = _within(timeout, left)
        try:
            return self._inner.send(
                request, stream=stream, timeout=timeout, verify=verify, cert=cert, proxies=proxies
            )
        except Exception as error:
            if deadline is None or not deadline.passed:
                raise
            raise DeadlinePassed(
                f"{request.method} {_path(request)} was unanswered when no time was left "
                f"({type(error).__name__}: {error})."
            ) from error

    def close(self) -> None:
        self._inner.close()


def _within(timeout: Any, left: float) -> Any:
    """The transport timeout of a request with ``left`` seconds to go: ``timeout``'s parts (none,
    seconds, or a ``(connect, read)`` pair), each never longer than ``left``, and its connection
    and its wait for an answer together ``left`` at most (a ``requests`` timeout of seconds
    bounds each of the two on its own)."""
    from urllib3.util import Timeout

    if isinstance(timeout, Timeout):
        connect, read = timeout.connect_timeout, timeout.read_timeout
    elif isinstance(timeout, tuple):
        connect, read = timeout
    else:
        connect = read = timeout
    return Timeout(connect=_shorter(connect, left), read=_shorter(read, left), total=left)


def _shorter(part: Any, left: float) -> float:
    return min(float(part), left) if isinstance(part, int | float) else left


def _path(request: Any) -> str:
    """A request's URL without its query, which may carry what a log should not."""
    return str(getattr(request, "url", "") or "").split("?", 1)[0]


__all__ = ["CLEANUP_SECONDS", "LegBudget", "LegEnded", "bound_requests", "send_within"]
