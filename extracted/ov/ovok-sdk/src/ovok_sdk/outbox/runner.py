"""Sends what is due: one exclusive loop, newest first, one request at a time, within the budget."""

from __future__ import annotations

import logging
import threading
from collections.abc import Callable
from concurrent.futures import Future
from dataclasses import dataclass, replace
from math import inf
from typing import TypeVar

from ovok_sdk.http.request import RequestOptions
from ovok_sdk.outbox.group_links import GroupLinks
from ovok_sdk.outbox.models import (
    BundleEntry,
    FlushReport,
    OutboxFailure,
    OutboxItem,
    OutboxItemSummary,
    OutboxSentItem,
    Resource,
    is_due_for,
    newest_first,
)
from ovok_sdk.outbox.policy import (
    Failed,
    Outcome,
    PauseReason,
    RequestBudget,
    Sent,
    classify,
    retry_delay_ms,
)
from ovok_sdk.outbox.runner_state import RunnerState, RunnerView
from ovok_sdk.outbox.store import OutboxStore
from ovok_sdk.resources.measurement_sender import pack_observation_groups

ROUND_LIMIT = 50
MAX_ENTRIES_PER_REQUEST = 50
MAX_ATTEMPTS = 5
PENDING_TICK_MS = 15_000
OFFLINE_PROBE_MS = 30_000
MIN_WAKE_MS = 1_000
MS_PER_SECOND = 1_000

OutboxTransport = Callable[[list[list[BundleEntry]], str, "RequestOptions | None", Callable[[], None]], Resource]
"""Sends items' entries for an owner with request options, calling its last argument per HTTP request."""

ItemOrSummary = TypeVar("ItemOrSummary", bound=OutboxItemSummary)

_LOGGER = logging.getLogger(__name__)


@dataclass(frozen=True)
class RunnerPorts:
    """What the runner needs from the outbox around it.

    Attributes:
        store: Where items are kept.
        transport: Sends one request of items.
        owner_key: Returns the account items are sent for now; None for a guest or nobody.
        now: Returns the current time, in epoch milliseconds.
        changed: Called after every change, to tell subscribers.
    """

    store: OutboxStore
    transport: OutboxTransport
    owner_key: Callable[[], str | None]
    now: Callable[[], int]
    changed: Callable[[], None]


@dataclass(frozen=True)
class _RequestContext:
    owner_key: str
    options: RequestOptions | None


class Wakeup:
    """One daemon timer that calls `fire` at the earliest time anyone asked for.

    Args:
        now: Returns the current time, in epoch milliseconds.
        fire: Called on the timer's thread when it rings.
    """

    def __init__(self, now: Callable[[], int], fire: Callable[[], None]) -> None:
        self._now = now
        self._fire = fire
        self._lock = threading.Lock()
        self._due_at: float = inf
        self._timer: threading.Timer | None = None
        self._ticket = 0

    def at(self, delay_ms: int) -> None:
        """Ring after `delay_ms`, unless the timer already rings sooner."""
        with self._lock:
            due_at = self._now() + delay_ms
            if self._due_at <= due_at:
                return
            self._due_at = due_at
            self._ticket += 1
            if self._timer is not None:
                self._timer.cancel()
            self._timer = threading.Timer(delay_ms / MS_PER_SECOND, self._ring, args=(self._ticket,))
            self._timer.daemon = True
            self._timer.start()

    def _ring(self, ticket: int) -> None:
        with self._lock:
            if ticket != self._ticket:
                return
            self._due_at = inf
            self._timer = None
        self._fire()


class OutboxRunner:
    """Sends due items for the signed-in account, in the background and when asked.

    Args:
        ports: What the runner needs from the outbox.
        budget: The request budget.
        writes: The lock every change to the store takes.
    """

    def __init__(self, ports: RunnerPorts, budget: RequestBudget, writes: threading.RLock) -> None:
        self._ports = ports
        self._store = ports.store
        self._budget = budget
        self._writes = writes
        self._state = RunnerState(ports.now)
        self._links = GroupLinks(ports.store)
        self._wakeup = Wakeup(ports.now, self._flush_in_background)
        self._lock = threading.Lock()
        self._active: Future[FlushReport] | None = None
        self._is_draining = False
        self._has_another_pass = False
        self._last_owner_key: str | None = None

    def view(self) -> RunnerView:
        """Return what the runner is doing now."""
        return self._state.view()

    def recently_sent(self) -> list[OutboxSentItem]:
        """Return the last items the server accepted, newest first."""
        return self._state.recently_sent()

    def wake(self, delay_ms: int) -> None:
        """Flush in the background after `delay_ms`, unless a flush is already due sooner."""
        self._wakeup.at(delay_ms)

    def supersede(self, item_id: str) -> None:
        """A stored item was replaced or deleted: whatever is planned or sending for it is stale."""
        self._state.supersede(item_id)

    def flush(self, options: RequestOptions | None = None) -> FlushReport:
        """Send what is due now and return when nothing more can go.

        A flush already draining takes one more pass and its report is returned.

        Args:
            options: Per-request options; `timeout` overrides the client's.

        Returns:
            What the flush did.
        """
        with self._lock:
            is_new_flush = self._active is None
            if is_new_flush:
                self._active = Future()
                self._is_draining = True
            running = self._active
            can_join_drain = not is_new_flush and self._is_draining
            self._has_another_pass = self._has_another_pass or can_join_drain
        if is_new_flush:
            return self._run(options, running)
        report = running.result()
        return report if can_join_drain else self.flush(options)

    def _send_requests(
        self, requests: list[list[OutboxItem]], report: FlushReport, request: _RequestContext
    ) -> bool:
        for items in requests:
            if not self._send_request(items, report, request):
                return False
        return bool(requests)

    def _flush_in_background(self) -> None:
        try:
            self.flush()
        except Exception as error:
            _LOGGER.error("outbox.failed", extra={"error": type(error).__name__})

    def _run(self, options: RequestOptions | None, running: Future[FlushReport]) -> FlushReport:
        report = FlushReport()
        try:
            self._drain_then_finish(report, options)
        except BaseException as error:
            self._release(running)
            running.set_exception(error)
            raise
        self._release(running)
        running.set_result(report)
        return report

    def _drain_then_finish(self, report: FlushReport, options: RequestOptions | None) -> None:
        try:
            self._drain_until_quiet(report, options)
        finally:
            with self._lock:
                self._is_draining = False
            self._finish(report)

    def _drain_until_quiet(self, report: FlushReport, options: RequestOptions | None) -> None:
        while True:
            self._drain(report, options)
            with self._lock:
                if not self._has_another_pass:
                    self._is_draining = False
                    return
                self._has_another_pass = False

    def _release(self, running: Future[FlushReport]) -> None:
        with self._lock:
            if self._active is running:
                self._active = None
                self._is_draining = False

    def _drain(self, report: FlushReport, options: RequestOptions | None) -> None:
        owner_key = self._ports.owner_key()
        self._last_owner_key = owner_key
        if owner_key is None:
            return
        request = _RequestContext(owner_key, options)
        while self._round(request, report):
            pass

    def _round(self, request: _RequestContext, report: FlushReport) -> bool:
        if self._state.paused_until() is not None:
            return False
        ready = load_round_items(self._store, request.owner_key, self._ports.now())
        for item in ready:
            self._state.claim(item.id)
        try:
            return self._send_requests(plan_requests(ready), report, request)
        finally:
            for item in ready:
                self._state.release(item.id)

    def _send_request(self, planned: list[OutboxItem], report: FlushReport, request: _RequestContext) -> bool:
        items = [item for item in planned if not self._state.was_superseded(item.id)]
        if not items:
            return True
        budget_wait_ms = self._budget.wait_ms(self._ports.now())
        if budget_wait_ms > 0:
            self.wake(budget_wait_ms)
            return False
        if self._ports.owner_key() != request.owner_key:
            return False
        settlement = _RequestSettlement(self, report, request)
        should_continue = self._attempt(items, report, request).settle(settlement, items)
        self._ports.changed()
        return should_continue

    def _attempt(self, items: list[OutboxItem], report: FlushReport, request: _RequestContext) -> Outcome:
        for item in items:
            self._state.start_sending(item.id)
        report.attempted += len(items)
        try:
            groups = [self._entries_to_send(item) for item in items]
            response = self._ports.transport(groups, request.owner_key, request.options, self._count_request)
            return Sent(response)
        except Exception as error:
            return classify(error, items)
        finally:
            for item in items:
                self._state.stop_sending(item.id)

    def _count_request(self) -> None:
        self._budget.record(self._ports.now())

    def _entries_to_send(self, item: OutboxItem) -> list[BundleEntry]:
        return item.entries if item.group is None else self._links.entries_to_send(item)

    def _finish(self, report: FlushReport) -> None:
        owner_key = self._last_owner_key
        pending = 0 if owner_key is None else self._store.count(owner_key, "pending")
        if report.sent + report.rejected > 0:
            _LOGGER.info(
                "outbox.flushed",
                extra={"sent": report.sent, "rejected": report.rejected, "pending": pending},
            )
        self._ports.changed()
        if pending > 0:
            self.wake(self._next_wake_ms())

    def _next_wake_ms(self) -> int:
        paused_until = self._state.paused_until()
        if paused_until is not None:
            return max(MIN_WAKE_MS, paused_until - self._ports.now())
        return OFFLINE_PROBE_MS if self._state.is_offline() else PENDING_TICK_MS

    def _settle_sent(self, items: list[OutboxItem], response: Resource, report: FlushReport) -> bool:
        with self._writes:
            for item in items:
                report.sent += 1
                report.responses[item.id] = response
                if not self._state.was_superseded(item.id):
                    self._store.remove(item.id)
                    self._links.landed(item, response)
                self._state.remember(item)
        self._state.succeeded()
        return True

    def _settle_failed(
        self, items: list[OutboxItem], outcome: Failed, report: FlushReport, request: _RequestContext
    ) -> bool:
        if len(items) > 1:
            return self._send_requests([[item] for item in items], report, request)
        item = items[0]
        self._state.failed(outcome.failure)
        with self._writes:
            if self._state.was_superseded(item.id) or not self._is_stored_as_sent(item):
                return True
            attempts = item.attempts + 1
            is_refused = outcome.is_refused or attempts >= MAX_ATTEMPTS
            if is_refused:
                self._store.put(replace(item, state="rejected", attempts=attempts, last_failure=outcome.failure))
                report.rejected += 1
                report.errors[item.id] = outcome.error
            else:
                retry_at = self._ports.now() + retry_delay_ms(attempts)
                self._store.put(
                    replace(item, attempts=attempts, next_attempt_at=retry_at, last_failure=outcome.failure)
                )
        return True

    def _is_stored_as_sent(self, item: OutboxItem) -> bool:
        stored = self._store.get(item.id)
        return stored is not None and stored.entries == item.entries

    def _went_offline(self, failure: OutboxFailure) -> None:
        self._state.went_offline(failure)

    def _owner_unavailable(self, failure: OutboxFailure) -> None:
        self._state.failed(failure)

    def _pause(self, reason: PauseReason, retry_after_ms: int | None, failure: OutboxFailure) -> None:
        self._state.pause(reason, retry_after_ms, failure)
        _LOGGER.warning("outbox.paused", extra={"reason": reason, "until": self._state.paused_until()})


class _RequestSettlement:
    """Writes the result of one request to the store, for the flush that sent it."""

    def __init__(self, runner: OutboxRunner, report: FlushReport, request: _RequestContext) -> None:
        self._runner = runner
        self._report = report
        self._request = request

    def sent(self, items: list[OutboxItem], response: Resource) -> bool:
        return self._runner._settle_sent(items, response, self._report)

    def failed(self, items: list[OutboxItem], outcome: Failed) -> bool:
        return self._runner._settle_failed(items, outcome, self._report, self._request)

    def offline(self, failure: OutboxFailure) -> None:
        self._runner._went_offline(failure)

    def owner_unavailable(self, failure: OutboxFailure) -> None:
        self._runner._owner_unavailable(failure)

    def pause(self, reason: PauseReason, retry_after_ms: int | None, failure: OutboxFailure) -> None:
        self._runner._pause(reason, retry_after_ms, failure)


def load_round_items(store: OutboxStore, owner_key: str, now: int) -> list[OutboxItem]:
    """Return the newest items that may go now, at most a round's worth.

    A segment waits for its recording's earlier ones before the limit applies, so a long recording
    cannot fill a round with segments that may not go yet.

    Args:
        store: Where items are kept.
        owner_key: The account to send for.
        now: The current time, in epoch milliseconds.

    Returns:
        The items, newest first.
    """
    due = store.due(owner_key, now, ROUND_LIMIT)
    if all(item.group is None for item in due):
        return due
    stored = store.summaries(owner_key)
    candidates = [summary for summary in stored if is_due_for(summary, owner_key, now)]
    ready = sorted(ready_items(candidates, stored), key=newest_first)[:ROUND_LIMIT]
    items = [store.get(summary.id) for summary in ready]
    return [item for item in items if item is not None]


def ready_items(due: list[ItemOrSummary], stored: list[OutboxItemSummary]) -> list[ItemOrSummary]:
    """Return the due items that may go: of a recording, only the lowest `seq` still stored.

    Args:
        due: The due items or their summaries, newest first.
        stored: Every stored item of the owner, when any due item is part of a recording.

    Returns:
        The items that may go, in the same order.
    """
    return [item for item in due if item.group is None or _is_next_in_group(item, stored)]


def plan_requests(ready: list[OutboxItem]) -> list[list[OutboxItem]]:
    """Return the requests to send: each item of a recording alone, the rest packed into as few as fit.

    Args:
        ready: The items that may go, newest first.

    Returns:
        The requests, in sending order.
    """
    requests: list[list[OutboxItem]] = []
    plain: list[OutboxItem] = []
    for item in ready:
        if item.group is None:
            plain.append(item)
            continue
        requests.extend(_pack_plain(plain))
        plain = []
        requests.append([item])
    requests.extend(_pack_plain(plain))
    return requests


def _is_next_in_group(item: OutboxItemSummary, stored: list[OutboxItemSummary]) -> bool:
    return not any(
        other.group == item.group and other.id != item.id and _position_in(other) < _position_in(item)
        for other in stored
    )


def _position_in(item: OutboxItemSummary) -> float:
    return inf if item.seq is None else item.seq


def _pack_plain(items: list[OutboxItem]) -> list[list[OutboxItem]]:
    requests = []
    taken = 0
    for request in pack_observation_groups([item.entries for item in items], MAX_ENTRIES_PER_REQUEST):
        requests.append(items[taken : taken + len(request)])
        taken += len(request)
    return requests
