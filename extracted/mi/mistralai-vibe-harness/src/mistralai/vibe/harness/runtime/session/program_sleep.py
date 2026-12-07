"""Pacing sleep for programmatic calls, using the hosting Session's timer."""

from typing import Annotated

from pydantic import Field, ValidationError

from ...core import protocol as core_protocol
from ..model import RuntimeModel
from ..tools.models import ToolExecutionResult, ToolExecutionSucceeded, build_tool_execution_failure
from .conditions import SessionConditionWaiter


class SleepToolHandler:
    """Wait for the requested duration; input notifications do not end pacing sleep."""

    def __init__(self, waiter: SessionConditionWaiter, *, max_sleep_ms: int) -> None:
        self._waiter = waiter
        self._max_sleep_ms = max_sleep_ms

    async def execute(
        self, action: core_protocol.RuntimeBuiltinToolCallAction
    ) -> ToolExecutionResult:
        if action.call.name != "self.sleep":
            raise ValueError(f"Sleep handler cannot execute {action.call.name}")
        try:
            request = SleepRequest.model_validate(action.call.arguments)
        except ValidationError:
            return build_tool_execution_failure(
                "Sleep seconds must be a finite positive number.", code="invalid_arguments"
            )
        if request.seconds > self._max_sleep_ms / 1000:
            return build_tool_execution_failure(
                "Sleep exceeds the Runtime's per-call limit.",
                code="invalid_arguments",
                details={"max_sleep_ms": self._max_sleep_ms},
            )
        await self._waiter.wait_for_condition(lambda: False, timeout_seconds=request.seconds)
        return ToolExecutionSucceeded(output={"seconds": request.seconds})


class SleepRequest(RuntimeModel):
    seconds: Annotated[float, Field(gt=0, allow_inf_nan=False, strict=True)]
