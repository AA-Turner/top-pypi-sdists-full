"""Activity heartbeats, so the server notices a lost worker before the activity's deadline."""

import asyncio
import contextlib
from collections.abc import AsyncIterator
from datetime import timedelta

import mistralai.workflows as workflows
import temporalio.activity

from ...logging import get_logger

logger = get_logger(__name__)

ACTIVITY_HEARTBEAT_TIMEOUT = timedelta(seconds=60)
"""The heartbeat timeout of the activities that can run long: sandbox commands and direct tools.

Without heartbeats, the server learns that a worker was lost mid-activity only at the
activity's start-to-close timeout, 20 to 30 minutes later, and the Turn waits that long.
With them, it learns within this timeout. The Temporal worker sends a heartbeat at most
every 0.8 times this timeout, so 60 seconds leaves 12 seconds of slack on a loaded worker.
A worker whose event loop stays blocked for longer misses its heartbeats, and the server
ends the running activity as lost."""


@contextlib.asynccontextmanager
async def heartbeat_while_running() -> AsyncIterator[None]:
    """Heartbeat while the body runs.

    A timer is enough: the body is bounded by its own timeout, and the beat stops only when
    the worker does. Outside an activity, or in one without a heartbeat timeout, there is
    nothing to report to.
    """

    if not temporalio.activity.in_activity():
        yield
        return
    heartbeat_timeout = temporalio.activity.info().heartbeat_timeout
    if not heartbeat_timeout:
        yield
        return
    interval = heartbeat_timeout.total_seconds() / 3

    async def beat() -> None:
        logged = False
        while True:
            # One failed heartbeat must not stop the others: the server would then time out
            # a healthy activity, and the error would replace the activity's result.
            try:
                workflows.activity_heartbeat()
            except Exception as error:  # noqa: BLE001
                # Warn once: a heartbeat that keeps failing would log every interval.
                if not logged:
                    logger.warning(
                        "Activity heartbeat failed; the next ones are still sent",
                        error_type=type(error).__name__,
                        exc_info=error,
                    )
                    logged = True
            await asyncio.sleep(interval)

    beating = asyncio.create_task(beat())
    try:
        yield
    finally:
        beating.cancel()
        with contextlib.suppress(asyncio.CancelledError):
            await beating


__all__ = ["ACTIVITY_HEARTBEAT_TIMEOUT", "heartbeat_while_running"]
