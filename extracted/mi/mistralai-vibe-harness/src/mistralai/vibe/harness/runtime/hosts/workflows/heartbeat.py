"""Activity heartbeats, so the server notices a lost worker before the activity's deadline."""

import asyncio
import contextlib
from collections.abc import AsyncIterator
from datetime import timedelta

import mistralai.workflows as workflows
import temporalio.activity
from temporalio.client import AsyncActivityCancelledError
from temporalio.service import RPCError, RPCStatusCode

from ...logging import get_logger

logger = get_logger(__name__)

# A cancel arrives only in a heartbeat answer, which the worker throttles to 48 s: ask directly.
_CANCEL_CHECK_INTERVAL = timedelta(seconds=1)
_CANCEL_CHECK_RPC_TIMEOUT = timedelta(seconds=5)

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


@contextlib.asynccontextmanager
async def stop_when_cancelled() -> AsyncIterator[None]:
    """Cancel the body within about a second of a cancel request, and end the activity as cancelled.

    It asks the server every second on the worker's own client, so it adds no connection. It also
    stops the body when the server no longer knows the activity, for example after its Workflow
    ended.
    """

    # A local activity has no task on the server to ask about.
    if not temporalio.activity.in_activity() or temporalio.activity.info().is_local:
        yield
        return
    activity = temporalio.activity.client().get_async_activity_handle(
        task_token=temporalio.activity.info().task_token
    )
    body = asyncio.current_task()
    if body is None:
        raise RuntimeError("An async activity runs in an asyncio task")
    stopped = False

    async def check() -> None:
        nonlocal stopped
        logged = False
        while True:
            await asyncio.sleep(_CANCEL_CHECK_INTERVAL.total_seconds())
            try:
                await activity.heartbeat(rpc_timeout=_CANCEL_CHECK_RPC_TIMEOUT)
            except AsyncActivityCancelledError as error:
                # A pause also raises this; the worker's own heartbeat handles it, as before.
                if error.details is None or error.details.cancel_requested:
                    break
            except Exception as error:
                if isinstance(error, RPCError) and error.status == RPCStatusCode.NOT_FOUND:
                    break
                # Keep checking: the worker's own heartbeat still delivers the cancel, only later.
                if not logged:
                    logger.warning(
                        "Checking for a cancel failed, retrying",
                        error_type=type(error).__name__,
                        exc_info=error,
                    )
                    logged = True
        stopped = True
        body.cancel()

    checking = asyncio.create_task(check())
    try:
        yield
    except asyncio.CancelledError:
        if not stopped:
            raise
        # The worker has not seen the cancel and would record a failure, so report the cancel here
        # and tell the worker the activity is completed elsewhere.
        try:
            await activity.report_cancellation()
        except RPCError as error:
            # The server no longer knows the activity; otherwise let the worker record the failure.
            if error.status != RPCStatusCode.NOT_FOUND:
                raise
        # The cancel was ours and is handled here, so later awaits in this task run normally.
        body.uncancel()
        temporalio.activity.raise_complete_async()
    finally:
        checking.cancel()
        with contextlib.suppress(asyncio.CancelledError):
            await checking


__all__ = ["ACTIVITY_HEARTBEAT_TIMEOUT", "heartbeat_while_running", "stop_when_cancelled"]
