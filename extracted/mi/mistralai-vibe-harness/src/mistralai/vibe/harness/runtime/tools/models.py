"""Typed success and expected-failure values returned by built-in tools."""

from typing import Annotated, Literal

from pydantic import Field, JsonValue, TypeAdapter

from ...core import protocol as core_protocol
from ..model import RuntimeModel
from ..processes import ProcessStateUpdate

TOOL_EXECUTION_INTERRUPTED_CODE = "tool_execution_interrupted"
"""The code of a tool call that ran without recording its outcome."""


class ToolFailure(RuntimeModel):
    """A host-independent failure that Core and event projection can preserve."""

    code: Annotated[str, Field(min_length=1)]
    message: str
    retryable: bool = False
    details: JsonValue = None


class ToolExecutionSucceeded(RuntimeModel):
    outcome: Literal["succeeded"] = "succeeded"
    output: JsonValue = None
    content: list[core_protocol.ContentBlock] = Field(default_factory=list)
    annotations: dict[str, JsonValue] = Field(default_factory=dict)
    process_state_update: ProcessStateUpdate | None = Field(
        default=None,
        exclude=True,
    )
    duration_ms: Annotated[int, Field(ge=0)] | None = Field(default=None, exclude=True)
    """How long the tool ran where it ran, when its host measured it."""


class ToolExecutionFailed(RuntimeModel):
    outcome: Literal["failed"] = "failed"
    failure: ToolFailure
    output: JsonValue = None
    content: list[core_protocol.ContentBlock] = Field(default_factory=list)
    annotations: dict[str, JsonValue] = Field(default_factory=dict)
    process_state_update: ProcessStateUpdate | None = Field(
        default=None,
        exclude=True,
    )
    duration_ms: Annotated[int, Field(ge=0)] | None = Field(default=None, exclude=True)
    """How long the tool ran where it ran, when its host measured it."""


type ToolExecutionResult = Annotated[
    ToolExecutionSucceeded | ToolExecutionFailed,
    Field(discriminator="outcome"),
]
ToolExecutionResultAdapter = TypeAdapter(ToolExecutionResult)


def build_tool_execution_failure(
    message: str,
    *,
    code: str = "tool_failed",
    retryable: bool = False,
    details: JsonValue = None,
) -> ToolExecutionFailed:
    """Build a typed expected failure at a tool or host boundary."""

    return ToolExecutionFailed(
        failure=ToolFailure(
            code=code,
            message=message,
            retryable=retryable,
            details=details,
        )
    )


__all__ = [
    "TOOL_EXECUTION_INTERRUPTED_CODE",
    "ToolExecutionFailed",
    "ToolExecutionResult",
    "ToolExecutionResultAdapter",
    "ToolExecutionSucceeded",
    "ToolFailure",
    "build_tool_execution_failure",
]
