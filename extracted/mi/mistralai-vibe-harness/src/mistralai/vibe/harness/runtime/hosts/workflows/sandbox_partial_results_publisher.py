"""Publish a running sandbox tool call's partial results on its result entry, from its activity."""

from collections.abc import AsyncIterator, Callable
from contextlib import asynccontextmanager

from ...capabilities import ActionResultReporter
from ...sandbox import (
    SandboxPartialResults,
    command_partial_results_target,
)
from .completion import is_first_activity_attempt
from .session_events import WorkflowSessionEventPublisher, WorkflowToolResultTarget


def command_tool_result_target() -> WorkflowToolResultTarget | None:
    """The result entry the sandbox command that runs now shows its partial results on, if any."""

    target = command_partial_results_target()
    return target if isinstance(target, WorkflowToolResultTarget) else None


@asynccontextmanager
async def open_partial_results(
    target: WorkflowToolResultTarget | None, *, redact: Callable[[str], str]
) -> AsyncIterator[SandboxPartialResults | None]:
    """The call's partial results for the block that runs its command, in its activity.

    ``redact`` masks secrets in each field of the result so far, as the backend masks them in
    the final result: the partial results reach clients before the final result is redacted.

    ``None`` without a target, on a retried attempt, which would show the result again, and
    when the publisher does not open. Once the block returns, the updates not yet sent go out;
    when it raises, as on a cancellation, they are dropped.
    """

    if target is None or not is_first_activity_attempt():
        yield None
        return
    reporter = ActionResultReporter.open(
        lambda: WorkflowSessionEventPublisher.for_tool_result_target(target)
    )
    if reporter is None:
        yield None
        return
    partial_results = SandboxPartialResults(reporter, redact)
    try:
        yield partial_results
    except BaseException:
        await reporter.aclose(send_unsent=False)
        raise
    await reporter.aclose(send_unsent=True)


__all__ = ["command_tool_result_target", "open_partial_results"]
