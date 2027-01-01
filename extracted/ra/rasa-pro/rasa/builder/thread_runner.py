"""Finish a worker-thread call even when the awaiting task is cancelled."""

import asyncio
from contextlib import asynccontextmanager
from typing import Any, AsyncIterator, Callable, TypeVar

T = TypeVar("T")


@asynccontextmanager
async def complete_to_thread(
    func: Callable[..., T],
    /,
    *args: Any,
    **kwargs: Any,
) -> AsyncIterator[T]:
    """Run ``func`` on a worker thread and yield its result.

    ``asyncio.to_thread`` leaves the worker running when the awaiting task is
    cancelled. This waits until ``func`` returns before yielding. After the
    caller handles that result, ``CancelledError`` is re-raised so the
    cancellation is not swallowed and so caller cleanup runs only once the
    thread has finished.

    Args:
        func: Blocking callable, invoked as ``func(*args, **kwargs)``.
        *args: Positional arguments forwarded to ``func``.
        **kwargs: Keyword arguments forwarded to ``func``.

    Yields:
        The value returned by ``func``.

    Raises:
        asyncio.CancelledError: If this task was cancelled while ``func`` was
            running, after the caller has handled the result. Exceptions from
            ``func`` propagate unchanged when the task was not cancelled.
    """
    worker: asyncio.Task[T] = asyncio.create_task(
        asyncio.to_thread(func, *args, **kwargs)
    )
    task = asyncio.current_task()
    cancelled = False
    try:
        try:
            result = await asyncio.shield(worker)
        except asyncio.CancelledError:
            cancelled = True
            result = await _wait_for_worker(worker)
        else:
            # The worker can finish before this await suspends, so the
            # cancellation is still pending and has not been raised yet.
            if task is not None and task.cancelling():
                cancelled = True
        yield result
    finally:
        if cancelled:
            raise asyncio.CancelledError()


async def _wait_for_worker(worker: asyncio.Task[T]) -> T:
    """Return the worker result after draining sticky cancellation.

    Python 3.11+ keeps a cancellation count. A later await raises
    ``CancelledError`` immediately while that count is non-zero, which would
    abandon the worker before it finishes. The count is cleared only for this
    wait; the caller re-raises ``CancelledError`` afterwards.
    """
    task = asyncio.current_task()
    while True:
        if task is not None:
            while task.uncancel():
                pass
        if worker.done():
            return worker.result()
        try:
            return await asyncio.shield(worker)
        except asyncio.CancelledError:
            continue
