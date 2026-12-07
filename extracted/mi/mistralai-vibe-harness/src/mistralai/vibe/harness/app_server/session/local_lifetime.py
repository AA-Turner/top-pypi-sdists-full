"""Await explicitly owned local cleanup even when its caller is cancelled."""

import asyncio


async def finish_local_cleanup[T](task: asyncio.Task[T]) -> T:
    cancellation: asyncio.CancelledError | None = None
    while True:
        try:
            await asyncio.shield(task)
        except asyncio.CancelledError as error:
            if task.cancelled():
                if cancellation is None:
                    raise
                cancellation.add_note(f"Local cleanup also failed: {error!r}")
                break
            if cancellation is None:
                cancellation = error
        except BaseException as error:
            if cancellation is None:
                raise
            cancellation.add_note(f"Local cleanup also failed: {error!r}")
            break
        else:
            break
    if cancellation is not None:
        raise cancellation
    return task.result()
