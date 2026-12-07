"""Cancellation-safe waiting for tasks whose side effects outlive their caller."""

import asyncio


async def wait_for_owned_task[ResultT](
    task: asyncio.Task[ResultT],
    *,
    failure_note: str,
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
        except BaseException as error:
            if cancellation is None:
                raise
            cancellation.add_note(f"{failure_note}: {error!r}")
            raise cancellation from error
        else:
            return result, cancellation


__all__ = ["wait_for_owned_task"]
