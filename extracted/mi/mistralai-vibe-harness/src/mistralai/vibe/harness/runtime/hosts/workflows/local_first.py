"""Run an activity first as one short local attempt, and as the activity when that attempt fails."""

from collections.abc import Awaitable, Callable
from datetime import timedelta

import mistralai.workflows as workflows
import temporalio.exceptions

from ...logging import get_logger

logger = get_logger(__name__)

# Ends a local attempt once it has started: about the 99th percentile of the slowest lookup, the
# caller (staging traces, 24 h: caller 866 ms, completion headers 193 ms, catalogue 164 ms), so
# about one caller lookup in 100 falls back. The attempt keeps the Workflow task open, so no Update
# result (a send's verdict, a stop, a steer) waits longer than this for one attempt, once it has
# started.
# A stuck lookup costs this much, then runs as before.
LOCAL_ATTEMPT_TIMEOUT = timedelta(milliseconds=850)


async def run_locally_first[**P, T](
    local: Callable[P, Awaitable[T]],
    activity: Callable[P, Awaitable[T]],
    *args: P.args,
    **kwargs: P.kwargs,
) -> T:
    """`local` as a local activity, then `activity` when that attempt fails or times out.

    A local activity runs in the worker that runs the Workflow task, so it costs no Temporal
    round trip. `local` makes one short attempt (`retry_policy_max_attempts=1`,
    `start_to_close_timeout=LOCAL_ATTEMPT_TIMEOUT`); `activity`, with its retries, then decides
    the outcome as it did before. A cancel is never retried. A refusal runs twice, once locally
    and once as the activity; both lookups only read, so that costs one extra call.
    """

    try:
        with workflows.run_activities_locally():
            return await local(*args, **kwargs)
    except (
        temporalio.exceptions.ApplicationError,
        temporalio.exceptions.TimeoutError,
        temporalio.exceptions.ActivityError,
    ) as error:
        # A failed local activity reaches Workflow code as its bare cause.
        if temporalio.exceptions.is_cancelled_exception(error):
            raise
        # The Harness logger drops this line on replay.
        logger.warning(
            "local_attempt_failed",
            activity=getattr(activity, "__name__", None),
            error_type=type(error).__name__,
        )
        return await activity(*args, **kwargs)


__all__ = ["LOCAL_ATTEMPT_TIMEOUT", "run_locally_first"]
