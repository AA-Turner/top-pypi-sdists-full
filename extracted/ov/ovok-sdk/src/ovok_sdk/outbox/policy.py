"""What a failed send means for its items, and how long the outbox waits before the next one."""

from __future__ import annotations

import threading
from collections import deque
from collections.abc import Callable
from dataclasses import dataclass
from typing import Literal, Protocol

from ovok_sdk.errors import (
    OvokAuthenticationError,
    OvokConflictError,
    OvokConnectionError,
    OvokError,
    OvokNotFoundError,
    OvokPermissionError,
    OvokRateLimitError,
    OvokServiceError,
    OvokTimeoutError,
    OvokValidationError,
)
from ovok_sdk.outbox.models import BundleEntry, OutboxFailure, OutboxItem, Resource

SECOND_MS = 1_000
RATE_LIMIT_PAUSE_MS = 60 * SECOND_MS
SERVER_PAUSE_MS = 300 * SECOND_MS
SERVER_PAUSE_STEP_MS = 100 * SECOND_MS
SERVER_PAUSE_CAP_MS = 3_600 * SECOND_MS
RETRY_BACKOFF_MS = 60 * SECOND_MS
RETRY_BACKOFF_CAP_MS = 900 * SECOND_MS
BUDGET_WINDOW_MS = 30 * SECOND_MS
CONFLICT = 409
PRECONDITION_FAILED = 412

PauseReason = Literal["rate-limited", "server-error"]


class Settlement(Protocol):
    """What the runner does with the items of a request that ended one way or another."""

    def sent(self, items: list[OutboxItem], response: Resource) -> bool:
        """The server accepted the items; returns whether the flush goes on."""
        ...

    def failed(self, items: list[OutboxItem], outcome: Failed) -> bool:
        """One item settles its failure; several are sent one by one to find out whose it is."""
        ...

    def offline(self, failure: OutboxFailure) -> None:
        """The server could not be reached."""
        ...

    def owner_unavailable(self, failure: OutboxFailure) -> None:
        """The account signed out or changed."""
        ...

    def pause(self, reason: PauseReason, retry_after_ms: int | None, failure: OutboxFailure) -> None:
        """The server asked the whole outbox to wait."""
        ...


class Outcome(Protocol):
    """How one request ended; settling it returns whether the flush goes on."""

    def settle(self, settlement: Settlement, items: list[OutboxItem]) -> bool:
        """Apply the outcome to the request's items."""
        ...


@dataclass(frozen=True)
class Sent:
    """The server accepted the request.

    Attributes:
        response: The response Bundle.
    """

    response: Resource

    def settle(self, settlement: Settlement, items: list[OutboxItem]) -> bool:
        """Count the items as sent."""
        return settlement.sent(items, self.response)


@dataclass(frozen=True)
class AlreadyApplied:
    """The server already has what the request asked for: a duplicate create or a gone deletion."""

    def settle(self, settlement: Settlement, items: list[OutboxItem]) -> bool:
        """Count the items as sent."""
        return settlement.sent(items, _already_saved_response())


@dataclass(frozen=True)
class Offline:
    """The server could not be reached.

    Attributes:
        failure: The failure.
    """

    failure: OutboxFailure

    def settle(self, settlement: Settlement, items: list[OutboxItem]) -> bool:
        """Report the outbox offline and end the flush."""
        settlement.offline(self.failure)
        return False


@dataclass(frozen=True)
class OwnerUnavailable:
    """The account signed out or changed during the send.

    Attributes:
        failure: The failure.
    """

    failure: OutboxFailure

    def settle(self, settlement: Settlement, items: list[OutboxItem]) -> bool:
        """Keep the items for their account and end the flush."""
        settlement.owner_unavailable(self.failure)
        return False


@dataclass(frozen=True)
class Pause:
    """The server asked the outbox to wait: a 429 or a 5xx.

    Attributes:
        reason: Why the outbox waits.
        retry_after_ms: How long the server asked for, from `Retry-After`.
        failure: The failure.
    """

    reason: PauseReason
    retry_after_ms: int | None
    failure: OutboxFailure

    def settle(self, settlement: Settlement, items: list[OutboxItem]) -> bool:
        """Pause the outbox and end the flush."""
        settlement.pause(self.reason, self.retry_after_ms, self.failure)
        return False


@dataclass(frozen=True)
class Failed:
    """A failure of the items themselves: refused at once, or tried again later.

    Attributes:
        failure: The failure.
        error: The error, raised to the caller when the item is refused.
        is_refused: Whether the server refused the items for good.
        should_end_flush: Whether the flush stops after it, as after a timeout.
    """

    failure: OutboxFailure
    error: Exception
    is_refused: bool
    should_end_flush: bool

    def settle(self, settlement: Settlement, items: list[OutboxItem]) -> bool:
        """Reschedule or refuse the items."""
        should_continue = settlement.failed(items, self)
        return not self.should_end_flush and should_continue


Rule = Callable[[Exception, list[OutboxItem]], "Outcome | None"]


def summarize_failure(error: Exception) -> OutboxFailure:
    """Return what the outbox keeps of an error: its class name, code and status, never its message.

    Args:
        error: The error.

    Returns:
        The failure.
    """
    if not isinstance(error, OvokError):
        return OutboxFailure(name=type(error).__name__)
    return OutboxFailure(name=type(error).__name__, code=error.code, status=error.status)


def classify(error: Exception, items: list[OutboxItem]) -> Outcome:
    """Return what a failed send means for its items.

    Anything the rules do not name is tried again on the timeout schedule, then refused.

    Args:
        error: What the send raised.
        items: The items in the request.

    Returns:
        The outcome.
    """
    for rule in _RULES:
        outcome = rule(error, items)
        if outcome is not None:
            return outcome
    return Failed(summarize_failure(error), error, is_refused=False, should_end_flush=False)


def retry_delay_ms(attempts: int) -> int:
    """Return how long an item waits after a failure of its own: 1 minute, doubling, at most 15.

    Args:
        attempts: The failed attempts so far, the latest included.

    Returns:
        The wait, in milliseconds.
    """
    return min(RETRY_BACKOFF_CAP_MS, RETRY_BACKOFF_MS * 2 ** max(attempts - 1, 0))


class PauseLadder:
    """How long the whole outbox waits after a 429 or a 5xx; repeated 5xx wait longer each time."""

    def __init__(self) -> None:
        self._server_errors = 0

    def duration_ms(self, reason: PauseReason, retry_after_ms: int | None) -> int:
        """Return the pause for a 429 (`Retry-After`, or 60 s) or the next 5xx (300 s, +100 s each, ≤1 h).

        Args:
            reason: Why the outbox pauses.
            retry_after_ms: How long the server asked for.

        Returns:
            The pause, in milliseconds.
        """
        if reason == "rate-limited":
            self.reset()
            return RATE_LIMIT_PAUSE_MS if retry_after_ms is None else retry_after_ms
        self._server_errors += 1
        return min(SERVER_PAUSE_CAP_MS, SERVER_PAUSE_MS + SERVER_PAUSE_STEP_MS * (self._server_errors - 1))

    def reset(self) -> None:
        """Start the 5xx ladder over, after a request went through."""
        self._server_errors = 0


class RequestBudget:
    """How many requests the outbox may make in 30 seconds, to leave room under the rate limit.

    Args:
        limit: The most requests in the window.
    """

    def __init__(self, limit: int) -> None:
        self._limit = limit
        self._times: deque[int] = deque()
        self._lock = threading.Lock()

    def record(self, now: int) -> None:
        """Count a request made at `now`."""
        with self._lock:
            self._times.append(now)

    def wait_ms(self, now: int) -> int:
        """Return the milliseconds until a request fits; 0 when one fits now."""
        with self._lock:
            while self._times and self._times[0] <= now - BUDGET_WINDOW_MS:
                self._times.popleft()
            if len(self._times) < self._limit:
                return 0
            return self._times[0] + BUDGET_WINDOW_MS - now


def _already_saved_response() -> Resource:
    return {"resourceType": "Bundle", "type": "batch-response", "entry": []}


def _account_changed(error: Exception, items: list[OutboxItem]) -> Outcome | None:
    is_own_guard = isinstance(error, OvokConflictError) and error.status is None
    return OwnerUnavailable(summarize_failure(error)) if is_own_guard else None


def _rate_limited(error: Exception, items: list[OutboxItem]) -> Outcome | None:
    if not isinstance(error, OvokRateLimitError):
        return None
    return Pause("rate-limited", error.retry_after_ms, summarize_failure(error))


def _server_failed(error: Exception, items: list[OutboxItem]) -> Outcome | None:
    if not isinstance(error, OvokServiceError):
        return None
    return Pause("server-error", None, summarize_failure(error))


def _signed_out(error: Exception, items: list[OutboxItem]) -> Outcome | None:
    return OwnerUnavailable(summarize_failure(error)) if isinstance(error, OvokAuthenticationError) else None


def _timed_out(error: Exception, items: list[OutboxItem]) -> Outcome | None:
    if not isinstance(error, OvokTimeoutError):
        return None
    return Failed(summarize_failure(error), error, is_refused=False, should_end_flush=True)


def _unreachable(error: Exception, items: list[OutboxItem]) -> Outcome | None:
    return Offline(summarize_failure(error)) if isinstance(error, OvokConnectionError) else None


def _already_saved(error: Exception, items: list[OutboxItem]) -> Outcome | None:
    status = error.status if isinstance(error, OvokError) else None
    is_duplicate = (
        status in (CONFLICT, PRECONDITION_FAILED)
        and len(items) == 1
        and all(map(_is_conditional, items[0].entries))
    )
    return AlreadyApplied() if is_duplicate else None


def _already_deleted(error: Exception, items: list[OutboxItem]) -> Outcome | None:
    is_gone = isinstance(error, OvokNotFoundError) and len(items) == 1 and items[0].kind == "delete"
    return AlreadyApplied() if is_gone else None


def _refused(error: Exception, items: list[OutboxItem]) -> Outcome | None:
    if not isinstance(error, (OvokValidationError, OvokPermissionError, OvokNotFoundError)):
        return None
    return Failed(summarize_failure(error), error, is_refused=True, should_end_flush=False)


def _is_conditional(entry: BundleEntry) -> bool:
    request = entry.get("request") or {}
    is_conditional_put = request.get("method") == "PUT" and "?" in request.get("url", "")
    return request.get("ifNoneExist") is not None or is_conditional_put


_RULES: tuple[Rule, ...] = (
    _account_changed,
    _rate_limited,
    _server_failed,
    _signed_out,
    _timed_out,
    _unreachable,
    _already_saved,
    _already_deleted,
    _refused,
)
