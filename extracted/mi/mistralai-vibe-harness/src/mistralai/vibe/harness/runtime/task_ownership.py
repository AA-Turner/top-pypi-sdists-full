"""Cancellation-safe waiting for tasks whose side effects outlive their caller."""

import asyncio
from collections.abc import Callable
from typing import Any


async def wait_for_owned_task[ResultT](
    task: asyncio.Task[ResultT],
    *,
    failure_note: str,
    on_cancel: Callable[[], None] | None = None,
) -> tuple[ResultT, asyncio.CancelledError | None]:
    """Wait for an owned task to settle without letting caller cancellation stop it."""

    cancellation: asyncio.CancelledError | None = None
    while True:
        try:
            result = await asyncio.shield(task)
        except asyncio.CancelledError as error:
            if task.cancelled():
                if cancellation is None:
                    raise
                cancellation.add_note(f"{failure_note}: {error!r}")
                raise cancellation from error
            if cancellation is None:
                cancellation = error
                if on_cancel is not None:
                    on_cancel()
        except BaseException as error:
            if cancellation is None:
                raise
            cancellation.add_note(f"{failure_note}: {error!r}")
            raise cancellation from error
        else:
            return result, cancellation


async def _cancel_and_wait(task: "asyncio.Future[Any]", *, timeout: float | None = None) -> None:
    """Cancel ``task`` and wait for it to end, for at most ``timeout`` seconds when one is given.

    A failure it ended with is read here, so a task whose caller reads no result is not reported
    as a failure never retrieved; its result stays on ``task``.
    """

    task.cancel()
    await asyncio.wait({task}, timeout=timeout)
    if task.done() and not task.cancelled():
        task.exception()


async def wait_or_cancel(
    task: "asyncio.Future[Any]",
    *,
    timeout: float,
    grace: float | None = None,
    before_cancel: Callable[[bool], None] | None = None,
) -> bool:
    """Wait at most ``timeout`` seconds for ``task``; past it, or on the caller's cancel, cancel it
    and wait for it to end, for at most ``grace`` seconds when one is given.

    Returns whether ``task`` ended within ``timeout``; the caller's cancel is raised.
    ``before_cancel`` is called just before the cancel, told whether ``timeout`` passed.

    The task is waited for rather than cancelled in place under `asyncio.timeout`: in a Workflow,
    a cancelled activity raises `ActivityError`, which `asyncio.timeout` does not turn into
    `TimeoutError`, and the wait is a durable timer.
    """

    timed_out = False
    try:
        done, _ = await asyncio.wait({task}, timeout=timeout)
        timed_out = not done
    finally:
        if not task.done():
            if before_cancel is not None:
                before_cancel(timed_out)
            await _cancel_and_wait(task, timeout=grace)
    return not timed_out


__all__ = ["wait_for_owned_task", "wait_or_cancel"]
