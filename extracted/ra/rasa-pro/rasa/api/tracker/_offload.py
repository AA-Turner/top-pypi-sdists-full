"""Run blocking tracker store calls on a dedicated thread pool.

The built-in tracker stores use synchronous database clients. Called from a
coroutine, such a call blocks the event loop, so one slow database call delays
every other conversation served by the process. :class:`ThreadOffloader` runs
the call on a worker thread instead and lets the loop serve other work.

Two properties let a caller treat the call like one made on the event loop:

* The worker runs in a copy of the caller's context, so ContextVars bound by
  the caller (for example by
  :func:`~rasa.api.tracker._storage_context.pending_save`) are visible.
* The awaiting coroutine never returns or raises while the worker still runs.
  A store call is awaited while its conversation lock is held; returning early
  would release the lock while the worker could still write, and the next
  message of that conversation could then read or write out of order.

A call can have a start timeout. If it is still waiting for a worker thread
when that time has passed, it is abandoned: it never runs, and its caller gets
:class:`~rasa.api.tracker._exceptions.TrackerStoreTimeout` at once. Without
this, calls would wait without limit while every worker thread is held by a
database that does not answer. A call that has started is never abandoned.

After :meth:`ThreadOffloader.shutdown` no call starts any more. A call that
was waiting for a worker thread fails with
:class:`~rasa.api.tracker._exceptions.TrackerStoreClosedError`, like a call
made afterwards. Calls that are running finish, and the offloader then runs
the ``on_idle`` callback of the shutdown, which is where its owner releases
what the calls used.
"""

from __future__ import annotations

import asyncio
import contextvars
import threading
from concurrent.futures import ThreadPoolExecutor
from typing import Callable, List, NoReturn, Optional, TypeVar

import structlog

from rasa.api.tracker._exceptions import TrackerStoreClosedError, TrackerStoreTimeout

structlogger = structlog.get_logger(__name__)

T = TypeVar("T")

_SHUT_DOWN_MESSAGE = (
    "The tracker store is closed. The call was not run: nothing was read or written."
)


class ThreadOffloader:
    """Run blocking callables on a bounded pool of named worker threads."""

    def __init__(self, max_workers: int, thread_name_prefix: str) -> None:
        """Create the thread pool.

        Args:
            max_workers: Number of worker threads; calls beyond it queue.
            thread_name_prefix: Prefix of the worker thread names.

        Raises:
            ValueError: If ``max_workers`` is smaller than 1.
        """
        if max_workers < 1:
            raise ValueError(f"max_workers must be at least 1, got {max_workers}.")
        self.max_workers = max_workers
        self._executor = ThreadPoolExecutor(
            max_workers=max_workers, thread_name_prefix=thread_name_prefix
        )
        # Guards the three attributes below. Submitting and shutting down
        # happen under it, so no call is submitted to a stopped executor.
        self._lock = threading.Lock()
        self._is_shut_down = False
        self._unfinished_call_count = 0
        self._on_idle_callbacks: List[Callable[[], None]] = []

    async def run(
        self, call: Callable[[], T], start_timeout: Optional[float] = None
    ) -> T:
        """Run ``call`` on a worker thread in a copy of the caller's context.

        Once ``call`` has started, returns or raises only after it has
        finished, also when the awaiting task is cancelled; see
        :func:`wait_until_done`.

        A call that is still waiting for a worker thread after
        ``start_timeout`` seconds is abandoned and never runs. Cancelling
        the awaiting task does not abandon a waiting call: it still runs,
        unless its start timeout passes first.

        Args:
            call: The blocking callable.
            start_timeout: Seconds ``call`` may wait for a worker thread.
                ``None`` lets it wait without limit.

        Returns:
            What ``call`` returned.

        Raises:
            TrackerStoreTimeout: If ``call`` waited for a worker thread for
                longer than ``start_timeout``. ``call`` did not run.
            TrackerStoreClosedError: If the offloader was shut down before
                ``call`` started. ``call`` did not run.
            asyncio.CancelledError: If the awaiting task was cancelled.
                Raised after ``call`` has finished, or after it was
                abandoned at its start timeout.
            BaseException: Whatever ``call`` raised, including ``SystemExit``.
        """
        context = contextvars.copy_context()
        with self._lock:
            if self._is_shut_down:
                raise TrackerStoreClosedError(_SHUT_DOWN_MESSAGE)
            worker_future = self._executor.submit(
                context.run, self._run_unless_shut_down, call
            )
            self._unfinished_call_count += 1
        future = asyncio.wrap_future(worker_future)
        cancelled = False
        if start_timeout is not None:
            cancelled = await _wait_through_cancellations(future, start_timeout)
            if not future.done() and worker_future.cancel():
                self._abandon_call(start_timeout, cancelled)
        cancelled = await _wait_through_cancellations(future) or cancelled
        return _outcome(future, cancelled)

    def shutdown(self, on_idle: Optional[Callable[[], None]] = None) -> None:
        """Stop starting calls, and run ``on_idle`` once none is running.

        Does not wait, so it is safe on the event loop. Calls that are
        running finish. Calls that wait for a worker thread, and calls made
        from now on, raise :class:`TrackerStoreClosedError` without running.
        Safe to call more than once.

        Args:
            on_idle: Called once, when no call runs any more: here if none
                is running, otherwise on the worker thread of the call that
                finishes last, before that call returns to its caller. If
                the last call is one abandoned at its start timeout, on the
                event loop. An error it raises there or on a worker thread
                is logged, not raised.
        """
        with self._lock:
            if not self._is_shut_down:
                self._is_shut_down = True
                self._executor.shutdown(wait=False)
            if on_idle is not None:
                self._on_idle_callbacks.append(on_idle)
            callbacks = self._take_callbacks_if_idle()
        for callback in callbacks:
            callback()

    def _run_unless_shut_down(self, call: Callable[[], T]) -> T:
        """Run ``call`` on its worker thread, unless the offloader was shut down."""
        try:
            if self._is_shut_down:
                raise TrackerStoreClosedError(_SHUT_DOWN_MESSAGE)
            return call()
        finally:
            self._call_finished()

    def _abandon_call(
        self, start_timeout: float, caller_was_cancelled: bool
    ) -> NoReturn:
        """Report a call that got no worker thread within its start timeout.

        The caller has cancelled the call's worker future, so no worker
        thread will run it and :meth:`_run_unless_shut_down` will not count
        it as finished. This method does that.

        Raises:
            asyncio.CancelledError: If the caller was cancelled.
            TrackerStoreClosedError: If the offloader was shut down. Like on
                a worker thread, this outranks the timeout.
            TrackerStoreTimeout: Otherwise.
        """
        is_shut_down = self._is_shut_down
        self._call_finished()
        structlogger.warning(
            "tracker_store.offload.start_timed_out",
            event_info=(
                "A tracker store call waited for a worker thread longer than "
                "its timeout and was not run. Every worker thread was busy, "
                "which happens when the database is slow or does not answer."
            ),
            timeout_seconds=start_timeout,
            max_workers=self.max_workers,
        )
        if caller_was_cancelled:
            raise asyncio.CancelledError
        if is_shut_down:
            raise TrackerStoreClosedError(_SHUT_DOWN_MESSAGE)
        raise TrackerStoreTimeout(
            "Tracker store call waited for a worker thread longer than its "
            f"timeout of {start_timeout} seconds. The call was not run: "
            "nothing was read or written."
        )

    def _call_finished(self) -> None:
        with self._lock:
            self._unfinished_call_count -= 1
            callbacks = self._take_callbacks_if_idle()
        for callback in callbacks:
            try:
                callback()
            except Exception:
                # Raising here would replace the outcome of the call that
                # just finished on this worker thread, or the error of the
                # call that was just abandoned.
                structlogger.exception(
                    "tracker_store.offload.on_idle_failed",
                    event_info=(
                        "Releasing the resources of a closed tracker store "
                        "failed after its last call finished."
                    ),
                )

    def _take_callbacks_if_idle(self) -> List[Callable[[], None]]:
        """Return the ``on_idle`` callbacks that are due. Needs the lock."""
        if not self._is_shut_down or self._unfinished_call_count:
            return []
        callbacks, self._on_idle_callbacks = self._on_idle_callbacks, []
        return callbacks


async def wait_until_done(future: "asyncio.Future[T]") -> T:
    """Await ``future`` to completion, deferring cancellation until it is done.

    Cancelling the awaiting task does not cancel ``future``: its work keeps
    running on its thread. This coroutine waits through any number of
    cancellations and raises :class:`asyncio.CancelledError` once ``future``
    is done, discarding its outcome. An error that is not an
    :class:`Exception`, such as ``SystemExit``, asks the process to stop, so
    it is raised in place of the cancellation.

    Args:
        future: Future of work that runs outside the event loop.

    Returns:
        The result of ``future``.

    Raises:
        asyncio.CancelledError: If the awaiting task was cancelled.
        BaseException: The exception ``future`` finished with. After a
            cancellation, only one that is not an :class:`Exception`.
    """
    return _outcome(future, await _wait_through_cancellations(future))


async def _wait_through_cancellations(
    future: "asyncio.Future[T]", timeout: Optional[float] = None
) -> bool:
    """Wait until ``future`` is done, or for ``timeout`` seconds if that is less.

    Returns:
        Whether the awaiting task was cancelled during the wait.
    """
    loop = asyncio.get_running_loop()
    deadline = None if timeout is None else loop.time() + timeout
    cancelled = False
    while not future.done():
        seconds_left = None if deadline is None else deadline - loop.time()
        if seconds_left is not None and seconds_left <= 0:
            break
        try:
            await asyncio.wait((future,), timeout=seconds_left)
        except asyncio.CancelledError:
            cancelled = True
    return cancelled


def _outcome(future: "asyncio.Future[T]", caller_was_cancelled: bool) -> T:
    """Return the result of the done ``future``, or raise what its caller gets."""
    if caller_was_cancelled:
        _log_discarded_outcome(future)
        raise asyncio.CancelledError
    return future.result()


def _log_discarded_outcome(future: "asyncio.Future[T]") -> None:
    """Log an error the cancelled caller will not see, and mark it retrieved.

    Raises:
        BaseException: The error of ``future`` if it is not an
            :class:`Exception` (``SystemExit``, ``KeyboardInterrupt``). The
            caller must not swallow a request to stop the process.
    """
    if future.cancelled():
        return
    error = future.exception()
    if error is None:
        return
    if not isinstance(error, Exception):
        structlogger.error(
            "tracker_store.offload.exit_after_cancellation",
            event_info=(
                "A tracker store call asked the process to stop after its "
                "caller was cancelled. The request is raised in place of the "
                "cancellation."
            ),
            error_type=type(error).__name__,
        )
        raise error
    structlogger.warning(
        "tracker_store.offload.error_after_cancellation",
        event_info=(
            "A tracker store call failed after its caller was cancelled. "
            "The caller sees the cancellation instead of this error."
        ),
        error_type=type(error).__name__,
    )
