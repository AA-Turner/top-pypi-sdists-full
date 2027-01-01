"""Anonymize a conversation's new events off the event loop before they are sent.

The HTTP event broker has a single endpoint, so when PII must not leave the
process the only copy it sends has to be the anonymized one. This module does
that work for one save at a time on a dedicated, capped thread pool and hands
the serialised result back to the broker on the event loop.
"""

from __future__ import annotations

import asyncio
import concurrent.futures
import functools
import math
from dataclasses import dataclass
from enum import StrEnum
from typing import Any, Callable, Coroutine, Dict, List, Optional, Protocol, Set

import structlog

from rasa.core.brokers.broker_only_metadata import (
    deepcopy_without_broker_only_metadata,
)
from rasa.core.tracker_stores.tracker_store import serialise_events_for_broker
from rasa.privacy.privacy_filter import PrivacyFilter
from rasa.shared.core.events import Event
from rasa.tracing.privacy_metrics import record_all_workers_stuck, record_dropped_save

structlogger = structlog.get_logger(__name__)

DEFAULT_ANONYMIZATION_WORKERS = 1
DEFAULT_ANONYMIZATION_MAX_PENDING_SAVES = 200
DEFAULT_ANONYMIZATION_TIMEOUT_IN_SECONDS = 5.0
# Added to the anonymization timeout to get the default wait at shutdown, as
# the HTTP event broker does for its own in-flight saves.
CLOSE_GRACE_MARGIN_IN_SECONDS = 2.0
ANONYMIZATION_THREAD_NAME_PREFIX = "pii-anonymize-"

BatchBodies = List[Dict[str, Any]]


class DropReason(StrEnum):
    """Why a save was dropped instead of published."""

    ANONYMIZATION_FAILED = "anonymization_failed"
    COPY_FAILED = "copy_failed"
    SERIALISATION_FAILED = "serialisation_failed"
    PUBLISH_FAILED = "publish_failed"
    TIMEOUT = "timeout"
    AT_CAPACITY = "at_capacity"
    CLOSED = "closed"
    SHUTDOWN = "shutdown"


class BatchPublisher(Protocol):
    """Sends one conversation's serialised events, without waiting for them."""

    def publish_batch(self, events: BatchBodies) -> None:
        """Schedule *events* for sending and return immediately."""
        ...


@dataclass(frozen=True)
class AnonymizationJob:
    """One save's events and everything needed to anonymize them.

    Attributes:
        events: Copies of the save's new events, in the order they were
            appended. The loop never sees these objects again.
        prior_pii_writes: Writes to PII fields from earlier saves of the
            conversation, so a value stored then is masked when it recurs now.
        sender_id: The conversation the events belong to.
        user_id: The end user of the conversation, if known.
        privacy_filter: The filter that was live when the events were produced.
    """

    events: List[Event]
    prior_pii_writes: List[Event]
    sender_id: str
    user_id: Optional[str]
    privacy_filter: PrivacyFilter


class LiveEventAnonymizer:
    """Anonymize each save's events on a dedicated thread pool, then publish them.

    ``submit`` is called from the event loop on every save. It returns as soon
    as the save is scheduled, so a conversation never waits for anonymization.
    Rule-based masking is pure Python and holds the GIL, so for masking one
    worker gives all the throughput there is; the pool exists to keep a slow
    save from stalling the loop. GLiNER inference releases the GIL, so more
    workers can help there, but sharing one GLiNER model across threads has
    not been checked for thread safety.
    """

    def __init__(
        self,
        publisher: BatchPublisher,
        *,
        workers: int = DEFAULT_ANONYMIZATION_WORKERS,
        max_pending_saves: int = DEFAULT_ANONYMIZATION_MAX_PENDING_SAVES,
        timeout_in_seconds: float = DEFAULT_ANONYMIZATION_TIMEOUT_IN_SECONDS,
    ) -> None:
        """Create the anonymizer and its thread pool.

        Args:
            publisher: Receives each save's serialised, anonymized events.
            workers: Number of threads in the pool.
            max_pending_saves: Saves that may be in progress at once before
                new ones are dropped.
            timeout_in_seconds: How long one save may take to anonymize once
                a worker has started on it, before it is dropped.

        Raises:
            ValueError: If a limit is not positive.
        """
        if not isinstance(workers, int) or isinstance(workers, bool):
            raise ValueError(f"`workers` must be a whole number, got {workers!r}.")
        _require_positive("workers", workers)
        _require_positive("max_pending_saves", max_pending_saves)
        _require_positive("timeout_in_seconds", timeout_in_seconds)

        self._publisher = publisher
        self.workers = workers
        self.max_pending_saves = max_pending_saves
        self.timeout_in_seconds = timeout_in_seconds
        self._executor = concurrent.futures.ThreadPoolExecutor(
            max_workers=workers,
            thread_name_prefix=ANONYMIZATION_THREAD_NAME_PREFIX,
        )
        self._pending_saves: Set[asyncio.Task] = set()
        self._latest_save_by_conversation: Dict[str, asyncio.Task] = {}
        self._dropped_saves = 0
        self._closed = False
        self._closing: Optional[asyncio.Task] = None
        # Workers still busy with a save that already timed out. While every
        # worker is, the queue does not move.
        self._overrunning_workers = 0

    @property
    def dropped_saves(self) -> int:
        """Number of saves dropped instead of published since creation."""
        return self._dropped_saves

    def submit(
        self,
        events: List[Event],
        prior_pii_writes: List[Event],
        sender_id: str,
        user_id: Optional[str],
        privacy_filter: Optional[PrivacyFilter],
    ) -> None:
        """Schedule one save's events for anonymization and publishing.

        Must be called from the running event loop. Returns without waiting.
        Saves of one conversation are handed to the publisher in the order
        they were submitted, however many workers there are; the publisher
        may still deliver them in a different order.

        Without a filter nothing is marked as PII, so the save is serialised
        and published straight away. It skips the pool and is never dropped
        at capacity, but while it waits behind a pending save of its
        conversation it counts toward ``max_pending_saves``.

        A save to anonymize is dropped rather than queued when
        ``max_pending_saves`` saves are already in progress, so a backlog
        cannot grow without bound. After ``close`` every save is dropped.

        Args:
            events: The save's new events, in the order they were appended.
            prior_pii_writes: Writes to PII fields from earlier saves.
            sender_id: The conversation the events belong to.
            user_id: The end user of the conversation, if known.
            privacy_filter: The filter live for these events, or ``None`` when
                no field is marked as PII.
        """
        if not events:
            return None
        if self._closed:
            self._drop(events, DropReason.CLOSED)
            return None
        if privacy_filter is None:
            self._pass_through(events, sender_id, user_id)
            return None
        if len(self._pending_saves) >= self.max_pending_saves:
            self._drop(events, DropReason.AT_CAPACITY)
            return None

        try:
            job = AnonymizationJob(
                # The worker thread must never read an object the loop may
                # still change, so it gets its own copies of this save's events.
                events=[
                    deepcopy_without_broker_only_metadata(event) for event in events
                ],
                # Earlier events are never changed once appended, and the
                # filter copies them before writing, so they are safe to share.
                prior_pii_writes=list(prior_pii_writes),
                sender_id=sender_id,
                user_id=user_id,
                privacy_filter=privacy_filter,
            )
        except Exception as error:
            # An event that cannot be copied must not fail the tracker save.
            self._drop(events, DropReason.COPY_FAILED, error)
            return None
        previous_save = self._latest_save_by_conversation.get(sender_id)
        self._track(sender_id, self._process_save(job, previous_save))
        return None

    async def close(self, grace_period_in_seconds: Optional[float] = None) -> None:
        """Stop accepting saves, let pending ones finish, then drop the rest.

        Must be called before the publisher is closed, so saves that finish
        in the grace period can still be handed to it. Saves still pending
        when it runs out, including ones still queued for a worker, are
        cancelled and logged as dropped, never sent raw.

        The pool is shut down without waiting, but its threads are not
        daemon threads: a worker that never returns keeps the interpreter
        from exiting until the process is killed.

        Safe to call more than once: every call returns only once the first
        call's drain has finished. Cancelling a call does not stop the drain.

        Args:
            grace_period_in_seconds: How long to wait for pending saves.
                Defaults to the anonymization timeout plus
                ``CLOSE_GRACE_MARGIN_IN_SECONDS``, enough for a save a worker
                has already started. A backlog queued behind it is dropped.
                Only the first call's value is used.
        """
        if self._closing is None:
            self._closed = True
            if grace_period_in_seconds is None:
                grace_period_in_seconds = (
                    self.timeout_in_seconds + CLOSE_GRACE_MARGIN_IN_SECONDS
                )
            self._closing = asyncio.get_running_loop().create_task(
                self._drain_and_shut_down(grace_period_in_seconds)
            )
        await asyncio.shield(self._closing)
        return None

    async def _drain_and_shut_down(self, grace_period_in_seconds: float) -> None:
        """Wait for pending saves, cancel the rest, then shut the pool down."""
        try:
            if self._pending_saves:
                _, still_pending = await asyncio.wait(
                    set(self._pending_saves), timeout=grace_period_in_seconds
                )
                for task in still_pending:
                    task.cancel()
                # Cancelling only asks. Waiting for the tasks to unwind makes
                # sure each has logged its drop before the publisher is closed.
                await asyncio.gather(*still_pending, return_exceptions=True)
        finally:
            self._executor.shutdown(wait=False, cancel_futures=True)
        return None

    def _pass_through(
        self, events: List[Event], sender_id: str, user_id: Optional[str]
    ) -> None:
        """Publish a save with nothing to anonymize, after any pending save."""
        try:
            bodies = serialise_events_for_broker(events, sender_id, user_id)
        except Exception as error:
            self._drop(events, DropReason.SERIALISATION_FAILED, error)
            return None
        previous_save = self._latest_save_by_conversation.get(sender_id)
        if previous_save is None:
            self._publish_or_drop(events, bodies)
            return None
        # A save from before the filter was removed is still pending, and
        # this one must not overtake it.
        self._track(sender_id, self._publish_in_order(events, bodies, previous_save))
        return None

    def _track(self, sender_id: str, save: Coroutine[Any, Any, None]) -> None:
        """Run *save* as the conversation's latest pending save."""
        task = asyncio.get_running_loop().create_task(save)
        self._pending_saves.add(task)
        self._latest_save_by_conversation[sender_id] = task
        task.add_done_callback(functools.partial(self._forget_save, sender_id))
        return None

    async def _process_save(
        self, job: AnonymizationJob, previous_save: Optional[asyncio.Task]
    ) -> None:
        """Anonymize *job* on the pool, then publish it after *previous_save*.

        Anonymization runs as soon as a worker is free, but publishing waits
        until the conversation's previous save has finished, so a slow save
        is never overtaken by a later one. A save cancelled by ``close`` is
        dropped.
        """
        try:
            bodies = await self._anonymize_or_drop(job)
        except asyncio.CancelledError:
            self._drop(job.events, DropReason.SHUTDOWN)
            raise
        await self._publish_in_order(job.events, bodies, previous_save)
        return None

    async def _publish_in_order(
        self,
        events: List[Event],
        bodies: Optional[BatchBodies],
        previous_save: Optional[asyncio.Task],
    ) -> None:
        """Wait for *previous_save*, then publish *bodies* unless already dropped.

        A dropped save, with no *bodies*, still waits, so the order holds
        across a chain of saves.
        """
        if previous_save is not None:
            try:
                # `wait` rather than `await`: a cancelled or failed predecessor
                # must not stop this save from being published.
                await asyncio.wait({previous_save})
            except asyncio.CancelledError:
                # A save with no bodies was dropped already, so it is not
                # counted twice.
                if bodies is not None:
                    self._drop(events, DropReason.SHUTDOWN)
                raise
        if bodies is not None:
            self._publish_or_drop(events, bodies)
        return None

    async def _anonymize_or_drop(self, job: AnonymizationJob) -> Optional[BatchBodies]:
        """Return *job* anonymized and serialised, or ``None`` if it was dropped.

        Fails closed: if anonymization raises or overruns the timeout, the
        whole save is dropped. Nothing is returned that has not been through
        the filter.
        """
        try:
            return await self._run_on_worker(job)
        except _WorkerNeverStarted:
            self._drop(job.events, DropReason.SHUTDOWN)
        except _WorkerOverran as overrun:
            self._drop(job.events, DropReason.TIMEOUT)
            self._watch_overrunning_worker(overrun.thread_work)
        except Exception as error:
            # Any failure must end in a drop, never a raw publish, and this
            # task has no caller to raise to.
            self._drop(job.events, DropReason.ANONYMIZATION_FAILED, error)
        return None

    async def _run_on_worker(self, job: AnonymizationJob) -> BatchBodies:
        """Anonymize and serialise *job* on the pool, within the timeout.

        The timeout starts when a worker picks the save up, so time queued
        behind other saves does not count against it.

        Raises:
            _WorkerNeverStarted: If the pool shut down with the save queued.
            _WorkerOverran: If the worker took longer than the timeout.
        """
        loop = asyncio.get_running_loop()
        started = loop.create_future()
        on_start = functools.partial(loop.call_soon_threadsafe, _mark_started, started)
        thread_work = self._executor.submit(_anonymize_save, job, on_start)
        work = asyncio.wrap_future(thread_work, loop=loop)
        try:
            await _wait_for_start(started, work)
            return await asyncio.wait_for(work, timeout=self.timeout_in_seconds)
        except asyncio.CancelledError:
            # Detach from the worker, so a late error is discarded rather than
            # logged with a traceback that may quote the events.
            work.cancel()
            raise
        except TimeoutError:
            # `asyncio.TimeoutError` is the built-in one, so the filter can
            # raise it too. Only `wait_for` giving up cancels `work`.
            if work.cancelled():
                raise _WorkerOverran(thread_work) from None
            raise

    def _publish_or_drop(self, events: List[Event], bodies: BatchBodies) -> None:
        """Hand *bodies* to the publisher, dropping the save if it raises.

        Without this, the error would end up in an unawaited task and be
        logged with a traceback that may quote the events.
        """
        try:
            self._publisher.publish_batch(bodies)
        except Exception as error:
            self._drop(events, DropReason.PUBLISH_FAILED, error)
        return None

    def _watch_overrunning_worker(self, thread_work: concurrent.futures.Future) -> None:
        """Count a worker still busy with a timed-out save until it returns.

        Logs once when every worker is busy like this, because saves then
        queue up without being anonymized or dropped until one returns or
        ``max_pending_saves`` is reached.
        """
        self._overrunning_workers += 1
        if self._overrunning_workers == self.workers:
            record_all_workers_stuck()
            structlogger.error(
                "live_anonymizer.all_workers_stuck",
                event_info=(
                    "Every anonymization worker is still busy with a save that "
                    "timed out. New saves wait until one returns, and are "
                    "dropped once too many are pending."
                ),
                workers=self.workers,
                pending_saves=len(self._pending_saves),
            )
        loop = asyncio.get_running_loop()
        thread_work.add_done_callback(
            functools.partial(
                _call_soon_if_open, loop, self._overrunning_worker_returned
            )
        )
        return None

    def _overrunning_worker_returned(self) -> None:
        """Release a worker that has returned from a timed-out save."""
        all_were_stuck = self._overrunning_workers >= self.workers
        self._overrunning_workers -= 1
        if all_were_stuck:
            structlogger.info(
                "live_anonymizer.worker_recovered",
                event_info="An anonymization worker is free again.",
                workers=self.workers,
                pending_saves=len(self._pending_saves),
            )
        return None

    def _forget_save(self, sender_id: str, task: asyncio.Task) -> None:
        """Release a finished save, and its conversation if it was the latest."""
        self._pending_saves.discard(task)
        if self._latest_save_by_conversation.get(sender_id) is task:
            del self._latest_save_by_conversation[sender_id]
        return None

    def _drop(
        self,
        events: List[Event],
        reason: DropReason,
        error: Optional[BaseException] = None,
    ) -> None:
        """Count and log a save that will not be published.

        Logs event identifiers, types and counts only. The conversation ID is
        left out because it can be a phone number, and the error's message
        because it may quote the values being anonymized.
        """
        self._dropped_saves += 1
        record_dropped_save(reason.value)
        structlogger.error(
            "live_anonymizer.save_dropped",
            event_info=(
                "Dropped a save instead of sending it unanonymized. "
                "Its events will not reach the event broker."
            ),
            reason=reason.value,
            event_count=len(events),
            event_ids=[event.event_id for event in events],
            event_types=[event.type_name for event in events],
            error_type=type(error).__name__ if error is not None else None,
            dropped_saves=self._dropped_saves,
        )
        return None


def _anonymize_save(job: AnonymizationJob, on_start: Callable[[], Any]) -> BatchBodies:
    """Return *job*'s events anonymized and serialised. Runs on a worker thread.

    Calls *on_start* first, so the loop can start the timeout. Broker-only
    metadata such as rephraser prompts was left out of the job's events, so
    it is withheld from the anonymized stream.
    """
    on_start()
    events = job.privacy_filter.anonymize(job.events, job.prior_pii_writes)
    return serialise_events_for_broker(events, job.sender_id, job.user_id)


class _WorkerNeverStarted(Exception):
    """The pool shut down while the save was still queued."""


class _WorkerOverran(Exception):
    """The worker is still busy with a save after the timeout.

    The thread cannot be interrupted. It finishes in the background, keeps
    its pool slot until then, and its result is discarded.
    """

    def __init__(self, thread_work: concurrent.futures.Future) -> None:
        super().__init__()
        self.thread_work = thread_work


async def _wait_for_start(started: asyncio.Future, work: asyncio.Future) -> None:
    """Wait until a worker has started *work*.

    Raises:
        _WorkerNeverStarted: If *work* was cancelled before a worker took it.
    """
    # Either future: without `work`, a save cancelled while still queued
    # would wait for a start that never comes.
    await asyncio.wait({started, work}, return_when=asyncio.FIRST_COMPLETED)
    if work.cancelled():
        raise _WorkerNeverStarted()


def _mark_started(future: asyncio.Future) -> None:
    # The waiting task may have been cancelled by `close` in the meantime.
    if not future.done():
        future.set_result(None)


def _call_soon_if_open(
    loop: asyncio.AbstractEventLoop, callback: Callable[[], None], _: Any
) -> None:
    # Runs on the worker thread when it returns, possibly after the loop is gone.
    try:
        loop.call_soon_threadsafe(callback)
    except RuntimeError:
        pass


def _require_positive(name: str, value: float) -> None:
    if not math.isfinite(value) or value <= 0:
        raise ValueError(
            f"`{name}` must be a finite number greater than 0, got {value}."
        )
