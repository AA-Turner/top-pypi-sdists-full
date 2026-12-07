"""Activities on one worker's own task queue that fail, rather than wait forever, once that worker
is gone.

Only the worker that owns a sticky task queue polls it, so after that worker stops an activity
scheduled there is never picked up. A schedule-to-start timeout turns that wait into a failure.

TODO: the Workflows SDK takes no ``schedule_to_start_timeout`` for a sticky activity, so this
module schedules the decorated activity through Temporal itself, with the decorator's own options:
its timeouts and retry policy. It does not carry what the decorator keeps nowhere this module can
read, such as a ``cancellation_type``, nor pack keyword arguments. The bound is a worker setting, so
a per-activity decorator option cannot replace this module. Once the Workflows SDK takes the bound
where it routes a session's activities,
``run_sticky_worker_session(session, schedule_to_start_timeout=...)``, in a release we require,
pass it there and delete this module.
"""

import contextlib
from collections.abc import Awaitable, Callable, Iterator
from contextvars import ContextVar
from dataclasses import dataclass
from datetime import timedelta
from typing import Any

import temporalio.common
import temporalio.workflow
from mistralai.workflows.core.activity import context_var_task_queue
from mistralai.workflows.core.config.config import config
from mistralai.workflows.core.execution.local_activity import is_local_activity_enabled
from mistralai.workflows.core.utils.contextvars import unwrap_contextual_result
from temporalio.exceptions import ActivityError, TimeoutError, TimeoutType

SEALED_FORM_ATTRIBUTE = "_harness_sealed_activity"
"""Set on a ``sealable_activity``'s dispatcher: it is no activity, but picks its plain or sealed
form."""

OwnerAlive = Callable[[str], Awaitable[bool]]
"""Asked with a sticky task queue whose call no worker picked up in time: whether the worker that
owns it is still running, only too busy, so the call should wait again."""


@dataclass(frozen=True)
class _PickupBound:
    timeout: timedelta
    owner_alive: OwnerAlive | None


_PICKUP_BOUND: ContextVar[_PickupBound | None] = ContextVar(
    "vibe_harness_sticky_pickup_bound", default=None
)


async def execute_sticky_activity(
    activity: Any,
    *args: Any,
    task_queue: str,
    schedule_to_start_timeout: timedelta,
) -> Any:
    """Run ``activity``, a ``@workflows.activity``, on ``task_queue`` from a Workflow, and fail
    with a schedule-to-start timeout when no worker picks it up within
    ``schedule_to_start_timeout``.

    For a ``sealable_activity``, pass the plain or the sealed form the Session needs, with sealed
    arguments for the sealed one: the dispatcher itself is refused, since scheduling it here would
    send the plain form's payloads in clear.

    The decorator's start-to-close and heartbeat timeouts and its retry policy apply unchanged.
    Temporal never retries a schedule-to-start timeout, so it ends the call whatever the retry
    policy.
    """

    if hasattr(activity, SEALED_FORM_ATTRIBUTE):
        raise TypeError("pass the plain or sealed form of a sealable activity, not its dispatcher")
    if getattr(activity, "__has_kwargs__", False):
        # The decorator packs the arguments of such an activity; scheduling them here would not.
        raise TypeError("a sticky activity with a pickup bound cannot take **kwargs")
    params = activity.__wf_activity_params__
    max_attempts = params["retry_policy_max_attempts"]
    backoff = params["retry_policy_backoff_coefficient"]
    heartbeat_seconds = params["heartbeat_timeout_seconds"]
    result = await temporalio.workflow.execute_activity(
        # The Temporal activity the decorator registered: its type hints decode the result.
        activity.__wrapped__,
        args=args,
        task_queue=task_queue,
        schedule_to_start_timeout=schedule_to_start_timeout,
        start_to_close_timeout=timedelta(seconds=params["start_to_close_timeout_seconds"]),
        heartbeat_timeout=(
            timedelta(seconds=heartbeat_seconds) if heartbeat_seconds is not None else None
        ),
        retry_policy=temporalio.common.RetryPolicy(
            maximum_attempts=(
                max_attempts
                if max_attempts is not None
                else config.worker.retry_policy_max_attempts
            ),
            backoff_coefficient=(
                backoff if backoff is not None else config.worker.retry_policy_backoff_coefficient
            ),
        ),
    )
    _, result = unwrap_contextual_result(result)
    return result


@contextlib.contextmanager
def bounding_sticky_pickup(
    timeout: timedelta, *, owner_alive: OwnerAlive | None = None
) -> Iterator[None]:
    """Bound the wait for pickup of every sticky activity ``call_activity`` runs in this scope.

    When the bound passes, ``owner_alive`` decides whether the call waits again: a worker whose
    activity slots are all busy picks nothing up either, though it still holds the sandbox.
    """

    token = _PICKUP_BOUND.set(_PickupBound(timeout, owner_alive))
    try:
        yield
    finally:
        _PICKUP_BOUND.reset(token)


async def call_activity(activity: Any, *args: Any, **kwargs: Any) -> Any:
    """Await ``activity(*args, **kwargs)``, a ``@workflows.activity``; a sticky one called inside
    ``bounding_sticky_pickup`` and a sticky worker session is scheduled with that bound instead."""

    bound = _PICKUP_BOUND.get()
    task_queue = context_var_task_queue.get()
    if (
        bound is None
        # Set only inside a sticky worker session in a Workflow.
        or task_queue is None
        # Local activities run in the Workflow's own worker: there is no queue to wait on.
        or is_local_activity_enabled()
        or not activity.__wf_activity_params__["sticky_to_worker"]
    ):
        return await activity(*args, **kwargs)
    if kwargs:
        # The decorator packs keyword arguments; scheduling them here would bypass that.
        raise TypeError("a sticky activity with a pickup bound takes positional arguments only")
    while True:
        try:
            return await execute_sticky_activity(
                activity, *args, task_queue=task_queue, schedule_to_start_timeout=bound.timeout
            )
        except ActivityError as error:
            # The call never started, so scheduling it again is safe even for an at-most-once one.
            if (
                bound.owner_alive is None
                or not is_schedule_to_start_timeout(error)
                or not await bound.owner_alive(task_queue)
            ):
                raise


def is_schedule_to_start_timeout(error: BaseException) -> bool:
    """Whether ``error`` is an activity that no worker picked up in time."""

    return (
        isinstance(error, ActivityError)
        and isinstance(error.cause, TimeoutError)
        and error.cause.type == TimeoutType.SCHEDULE_TO_START
    )


__all__ = [
    "SEALED_FORM_ATTRIBUTE",
    "OwnerAlive",
    "bounding_sticky_pickup",
    "call_activity",
    "execute_sticky_activity",
    "is_schedule_to_start_timeout",
]
