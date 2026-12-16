"""Standalone model waiting over the Session's committed Core input state."""

from collections.abc import Callable
from dataclasses import dataclass
from typing import Annotated

from pydantic import Field

from ...core import protocol as core_protocol
from ..model import RuntimeModel
from ..tools.execution import tool_execution_result_to_core_event
from ..tools.models import ToolExecutionSucceeded
from .actions.executor import ActionExecutor, ActionLiveOutputPublisher
from .actions.models import ActionAbandonmentResult, ActionExecutionResult
from .conditions import SessionConditionWaiter
from .state import PendingAction


@dataclass(frozen=True, slots=True)
class ModelWaitPolicy:
    """Operator-owned maximum for one standalone wait, fixed per Runtime instance."""

    max_timeout_ms: int = 3_600_000

    def __post_init__(self) -> None:
        if self.max_timeout_ms < 1:
            raise ValueError("Maximum model wait must be positive")


DEFAULT_MODEL_WAIT_POLICY = ModelWaitPolicy()


class ModelWaitActionExecutor:
    """Execute read-only Session waits; delegate all other Host effects unchanged."""

    def __init__(
        self,
        delegate: ActionExecutor,
        waiter: SessionConditionWaiter,
        *,
        has_pending_input: Callable[[], bool],
        time_unix_ms: Callable[[], int],
    ) -> None:
        self._delegate = delegate
        self._waiter = waiter
        self._has_pending_input = has_pending_input
        self._time_unix_ms = time_unix_ms

    async def execute(
        self, pending: PendingAction, live_output: ActionLiveOutputPublisher
    ) -> ActionExecutionResult:
        action = pending.action
        if (
            not isinstance(action, core_protocol.RuntimeBuiltinToolCallAction)
            or action.call.name != core_protocol.SELF_WAIT_TOOL_NAME
        ):
            return await self._delegate.execute(pending, live_output)
        request = WaitRequest.model_validate(action.call.arguments)
        available = await self._waiter.wait_for_condition(
            self._has_pending_input,
            timeout_seconds=max(0, request.deadline_unix_ms - self._time_unix_ms()) / 1000,
        )
        result = ToolExecutionSucceeded(
            output={"reason": "input_available" if available else "timeout"}
        )
        return ActionExecutionResult(
            action_id=action.action_id, command=tool_execution_result_to_core_event(action, result)
        )

    async def abandon(self, pending: PendingAction) -> ActionAbandonmentResult | None:
        if is_model_wait(pending):
            return
        return await self._delegate.abandon(pending)


def is_model_wait(pending: PendingAction) -> bool:
    return (
        isinstance(pending.action, core_protocol.RuntimeBuiltinToolCallAction)
        and pending.action.call.name == core_protocol.SELF_WAIT_TOOL_NAME
    )


class WaitRequest(RuntimeModel):
    timeout_ms: Annotated[int, Field(gt=0, strict=True)]
    deadline_unix_ms: Annotated[int, Field(ge=0, strict=True)]
