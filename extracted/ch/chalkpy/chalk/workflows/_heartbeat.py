from __future__ import annotations

import contextvars
from typing import Any, Protocol, Sequence


class TaskHeartbeat(Protocol):
    """The running task attempt's heartbeat, as the execution backend implements it."""

    def record(self, details: Sequence[Any]) -> None: ...

    def last_details(self) -> Sequence[Any]: ...


# Set by the execution backend for the duration of one task attempt; unset outside a task and in
# workflows run directly in this process.
current_task_heartbeat_var: contextvars.ContextVar[TaskHeartbeat | None] = contextvars.ContextVar(
    "chalk_workflow_task_heartbeat", default=None
)


def heartbeat(*details: Any) -> None:
    """Record progress from inside a `@task`, to resume from if the attempt is retried.

    A task on the workflow orchestrator heartbeats on its own while it runs, so a task does not
    need to call this to stay alive; see `heartbeat_timeout` on `@task`. Call it to save a
    checkpoint: the next attempt of the task, after a failure, a timeout or a lost worker, reads
    the details back with `last_heartbeat_details()`. The automatic heartbeats repeat the most
    recent details, so they never erase a checkpoint.

    Outside a task running on the orchestrator (a workflow run directly in this process, or a
    plain function call) it does nothing.

    Parameters
    ----------
    details
        The checkpoint, e.g. the index of the last item processed. Must be JSON-serializable.

    Examples
    --------
    >>> from chalk.workflows import heartbeat, last_heartbeat_details, task
    >>> @task(retries=3, heartbeat_timeout="30s")
    ... def score_all(user_ids: list[str]) -> int:
    ...     (start,) = last_heartbeat_details() or (0,)
    ...     for i in range(start, len(user_ids)):
    ...         ...  # score user_ids[i]
    ...         heartbeat(i + 1)
    ...     return len(user_ids)
    """
    current = current_task_heartbeat_var.get()
    if current is not None:
        current.record(details)


def last_heartbeat_details() -> tuple[Any, ...]:
    """Return the details of the last `heartbeat(...)` a previous attempt of this task recorded.

    Empty on the first attempt, when no earlier attempt recorded any, and outside a task running
    on the workflow orchestrator.
    """
    current = current_task_heartbeat_var.get()
    if current is None:
        return ()
    return tuple(current.last_details())
