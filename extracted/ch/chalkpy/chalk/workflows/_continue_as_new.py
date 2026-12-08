from __future__ import annotations

from typing import Any, Mapping, NoReturn

from chalk.workflows._context import current_orchestrator


def continue_as_new(input: Mapping[str, Any] | None = None) -> NoReturn:
    """Restart the running `@workflow` as a new run with `input`, from inside it.

    The orchestrator records every step of a run in the run's history, and a history has a
    size limit. A workflow that runs indefinitely (a loop that processes messages, a schedule
    that runs for months) calls this from time to time to carry its state into a fresh run
    with an empty history. The new run keeps the workflow id, so messages sent to the id
    still reach it, and a caller waiting for the result gets the final run's result.

    Messages the workflow received but has not yet taken with `wait_for_message` carry over
    to the new run, in order.

    Await every task and child before calling it: a task still running is cancelled, and so
    is a child started with `start_child`.

    This call does not return: the current run ends here. A workflow called from another
    as a plain coroutine runs inline as part of its caller, so this restarts the caller.

    Parameters
    ----------
    input
        The new run's keyword arguments, by name, as for `ChalkClient.trigger_workflow`.
        Must be JSON-serializable. `None` starts the new run with no arguments.

    Examples
    --------
    >>> from chalk.workflows import continue_as_new, continue_as_new_suggested, wait_for_message, workflow
    >>> @workflow
    ... async def running_total(total: int = 0) -> None:
    ...     while not continue_as_new_suggested():
    ...         message = await wait_for_message("add")
    ...         total += message.payload
    ...     continue_as_new({"total": total})
    """
    orchestrator = current_orchestrator()
    if orchestrator is None:
        raise RuntimeError("continue_as_new can only be called inside a @workflow")
    orchestrator.continue_as_new(dict(input) if input is not None else {})


def continue_as_new_suggested() -> bool:
    """Return whether the running `@workflow`'s history is large enough that it should call
    `continue_as_new` soon, from inside it.

    The orchestrator suggests it well before the history reaches its limit. Always `False` in
    a workflow run directly in this process.
    """
    orchestrator = current_orchestrator()
    if orchestrator is None:
        raise RuntimeError("continue_as_new_suggested can only be called inside a @workflow")
    return orchestrator.continue_as_new_suggested()
