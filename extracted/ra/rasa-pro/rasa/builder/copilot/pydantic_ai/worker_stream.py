"""Stream an agent run's events from a worker task that can be cancelled.

The agent run and the SSE writer are one chain of async generators driven by
one producer task. Cancelling that task to stop the run would end the response
too, before the turn could be closed. Racing each ``__anext__`` in a short task
is not safe either: pydantic-ai and the MCP client enter anyio cancel scopes
and ``asyncio.timeout`` blocks, which must be exited in the task that entered
them. So the whole run moves into one worker task that owns it from start to
end, and hands its events over through a queue. A cancel ends that one task,
which tears the run down the same way a disconnect does.
"""

from __future__ import annotations

import asyncio
from collections.abc import AsyncGenerator
from contextlib import aclosing
from dataclasses import dataclass

import structlog

structlogger = structlog.get_logger()

# The part of the teardown timeout kept for a second cancel. A worker that
# ignored the first one, like an agent exit stack stuck closing an MCP server,
# would otherwise hold pydantic-ai's agent lock and wedge every later turn.
_SECOND_CANCEL_SHARE = 0.25

# Strong references to workers that overstayed their teardown, so they are not
# garbage collected mid-unwind.
_abandoned_workers: set[asyncio.Task[None]] = set()


class WorkerCancelled(Exception):
    """The worker was cancelled before the agent run finished."""


class RunAborted(Exception):
    """The agent run ended without finishing, failing or being cancelled."""


@dataclass(frozen=True)
class _WorkerFailed:
    """The agent run raised; the caller re-raises ``error``."""

    error: Exception


@dataclass(frozen=True)
class _WorkerEnded:
    """The worker task is done. Read only when no other marker came first."""

    worker: asyncio.Task[None]


class _Marker:
    """A queue item that is not an event."""


_WORKER_DONE = _Marker()
_CANCELLED = _Marker()

_QueueItem = dict[str, object] | _WorkerFailed | _WorkerEnded | _Marker


async def stream_in_worker(
    events: AsyncGenerator[dict[str, object], None],
    teardown_timeout: float,
    cancel: asyncio.Event | None = None,
) -> AsyncGenerator[dict[str, object], None]:
    """Yield ``events`` in order until they end or ``cancel`` is set.

    ``events`` runs in a worker task, which copies the current context, so the
    run's spans still nest under the turn's span. On a cancel the worker is
    cancelled and awaited for at most ``teardown_timeout`` seconds in all; a
    worker still running after most of that is cancelled once more, and one
    that outlives the timeout is abandoned. Events the worker produced before
    it ended are still yielded, so the client sees everything the event mapper
    has already counted as streamed. Closing this generator early, as a client
    disconnect does, tears the worker down the same way.

    Raises:
        WorkerCancelled: ``cancel`` was set before the run finished,
            including before it started.
        RunAborted: The worker ended without a result, for example on a stray
            ``CancelledError`` or a ``BaseException``.
        Exception: Whatever the agent run raised.
    """
    if cancel is not None and cancel.is_set():
        await events.aclose()
        raise WorkerCancelled
    queue: asyncio.Queue[_QueueItem] = asyncio.Queue()
    worker = _Worker(events, queue, cancel, teardown_timeout)
    try:
        while True:
            item = await queue.get()
            if item is _CANCELLED:
                break
            if item is _WORKER_DONE:
                return
            if isinstance(item, _WorkerFailed):
                raise item.error
            if isinstance(item, _WorkerEnded):
                raise _aborted(item.worker)
            if isinstance(item, dict):
                yield item
        await worker.tear_down()
        for leftover in _events_left_in(queue):
            yield leftover
        raise WorkerCancelled
    finally:
        try:
            await worker.tear_down()
        except asyncio.CancelledError:
            worker.give_up()
            raise
        _events_left_in(queue)


class _Worker:
    """The task that drives the agent run, and its bounded teardown.

    Every teardown call shares one deadline, so tearing down again after a
    cancel, or after a disconnect landed mid-teardown, never waits longer.
    """

    def __init__(
        self,
        events: AsyncGenerator[dict[str, object], None],
        queue: asyncio.Queue[_QueueItem],
        cancel: asyncio.Event | None,
        teardown_timeout: float,
    ) -> None:
        self._task = asyncio.create_task(_forward(events, queue))
        # Without this, a worker that ends on a BaseException queues nothing
        # and the reader waits forever.
        self._task.add_done_callback(lambda task: queue.put_nowait(_WorkerEnded(task)))
        self._watcher = (
            None
            if cancel is None
            else asyncio.create_task(self._watch_cancel(cancel, queue))
        )
        self._teardown_timeout = teardown_timeout
        self._cancel_count = 0
        self._deadline: float | None = None

    async def tear_down(self) -> None:
        """Cancel the worker and wait for it, then abandon it past the deadline."""
        if self._watcher is not None:
            self._watcher.cancel()
        if self._task.done():
            return
        loop = asyncio.get_running_loop()
        if self._deadline is None:
            self._deadline = loop.time() + self._teardown_timeout
        self._cancel_up_to(1)
        second_cancel_at = self._deadline - (
            self._teardown_timeout * _SECOND_CANCEL_SHARE
        )
        if await self._ended_by(second_cancel_at):
            return
        self._cancel_up_to(2)
        if await self._ended_by(self._deadline):
            return
        self._abandon()

    def give_up(self) -> None:
        """Cancel the worker once more and abandon it, without waiting.

        For when the wait itself was cancelled, as the SSE transport does once
        its own teardown limit runs out after a disconnect.
        """
        self._cancel_up_to(2)
        if not self._task.done():
            self._abandon()

    async def _watch_cancel(
        self, cancel: asyncio.Event, queue: asyncio.Queue[_QueueItem]
    ) -> None:
        """Cancel the worker as soon as a cancel is requested, then tell the reader.

        The cancel marker queues behind the events already produced, so the
        reader yields those first. If the run finished first, its done marker
        is read first and the cancel changes nothing.
        """
        await cancel.wait()
        self._cancel_up_to(1)
        queue.put_nowait(_CANCELLED)

    def _cancel_up_to(self, cancel_count: int) -> None:
        """Cancel the worker until it has been cancelled ``cancel_count`` times."""
        while self._cancel_count < cancel_count:
            self._cancel_count += 1
            self._task.cancel()

    async def _ended_by(self, deadline: float) -> bool:
        """Wait for the worker until ``deadline``; return whether it ended."""
        remaining = deadline - asyncio.get_running_loop().time()
        if remaining > 0 and not self._task.done():
            await asyncio.wait({self._task}, timeout=remaining)
        return self._task.done()

    def _abandon(self) -> None:
        """Let the request go on without the worker, keeping it referenced."""
        if self._task in _abandoned_workers:
            return
        structlogger.warning(
            "copilot_v2.run.teardown_timed_out",
            teardown_timeout=self._teardown_timeout,
        )
        _abandoned_workers.add(self._task)
        self._task.add_done_callback(_on_abandoned_worker_done)


async def _forward(
    events: AsyncGenerator[dict[str, object], None],
    queue: asyncio.Queue[_QueueItem],
) -> None:
    """Drive ``events`` to the end in this task and queue what it yields."""
    try:
        async with aclosing(events) as items:
            async for item in items:
                queue.put_nowait(item)
    except Exception as exc:
        queue.put_nowait(_WorkerFailed(exc))
    else:
        queue.put_nowait(_WORKER_DONE)


def _on_abandoned_worker_done(worker: asyncio.Task[None]) -> None:
    _abandoned_workers.discard(worker)
    structlogger.info("copilot_v2.run.abandoned_worker_finished")


def _aborted(worker: asyncio.Task[None]) -> RunAborted:
    """Describe how the worker ended when it queued no result of its own."""
    if worker.cancelled():
        return RunAborted("The agent run was cancelled before it finished.")
    error = RunAborted("The agent run ended before it finished.")
    error.__cause__ = worker.exception()
    return error


def _events_left_in(queue: asyncio.Queue[_QueueItem]) -> list[dict[str, object]]:
    """Take the events still queued, logging a run failure and dropping markers.

    A run that failed while it was torn down has no caller left to raise to.
    """
    leftovers: list[dict[str, object]] = []
    while not queue.empty():
        item = queue.get_nowait()
        if isinstance(item, dict):
            leftovers.append(item)
        elif isinstance(item, _WorkerFailed):
            structlogger.warning(
                "copilot_v2.run.teardown_failed",
                error_type=type(item.error).__name__,
            )
    return leftovers
