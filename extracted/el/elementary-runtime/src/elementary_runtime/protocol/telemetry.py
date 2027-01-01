from typing import Annotated, Literal, Self

from pydantic import AfterValidator, Field, model_validator

from elementary_runtime.common.validators import require_unique, require_unique_attr
from elementary_runtime.protocol.base import (
    IdStr,
    NonEmptyStr,
    ProtocolModel,
    UtcDatetime,
)
from elementary_runtime.protocol.enums import (
    ExceptionComponent,
    ExceptionOperation,
    RuntimeStopReason,
    TaskExecutionOutcome,
    TaskType,
    TelemetryEventType,
)
from elementary_runtime.protocol.limits import (
    MAX_EXCEPTION_FRAMES,
    MAX_TELEMETRY_EVENTS,
)


class TelemetryEventBase(ProtocolModel):
    event_id: IdStr
    occurred_at: UtcDatetime


class RuntimeStartedFields(ProtocolModel):
    agent_version: NonEmptyStr


class RuntimeStartedEvent(TelemetryEventBase):
    type: Literal[TelemetryEventType.RUNTIME_STARTED]
    fields: RuntimeStartedFields


class RuntimeStoppedFields(ProtocolModel):
    reason: RuntimeStopReason


class RuntimeStoppedEvent(TelemetryEventBase):
    type: Literal[TelemetryEventType.RUNTIME_STOPPED]
    fields: RuntimeStoppedFields


class TaskExecutionSummaryFields(ProtocolModel):
    task_type: TaskType
    outcome: TaskExecutionOutcome
    duration_seconds: Annotated[float, Field(ge=0.0)]


class TaskExecutionSummaryEvent(TelemetryEventBase):
    type: Literal[TelemetryEventType.TASK_EXECUTION_SUMMARY]
    fields: TaskExecutionSummaryFields


class ExceptionFrame(ProtocolModel):
    module: NonEmptyStr
    function: NonEmptyStr
    line_number: Annotated[int, Field(ge=1)] | None


class RuntimeExceptionFields(ProtocolModel):
    component: ExceptionComponent
    operation: ExceptionOperation
    exception_type: NonEmptyStr
    error_code: NonEmptyStr
    retryable: bool
    fingerprint: NonEmptyStr
    frames: Annotated[list[ExceptionFrame], Field(max_length=MAX_EXCEPTION_FRAMES)]
    count: Annotated[int, Field(ge=1)] = 1
    started_at: UtcDatetime | None = None

    @model_validator(mode="after")
    def _check_count_has_a_start(self) -> Self:
        if self.count > 1 and self.started_at is None:
            raise ValueError("started_at is required when count is greater than 1")
        return self


class RuntimeExceptionEvent(TelemetryEventBase):
    type: Literal[TelemetryEventType.RUNTIME_EXCEPTION]
    fields: RuntimeExceptionFields


TelemetryEvent = Annotated[
    RuntimeStartedEvent
    | RuntimeStoppedEvent
    | TaskExecutionSummaryEvent
    | RuntimeExceptionEvent,
    Field(discriminator="type"),
]


class TelemetryRequest(ProtocolModel):
    events: Annotated[
        list[TelemetryEvent],
        Field(max_length=MAX_TELEMETRY_EVENTS),
        AfterValidator(require_unique_attr("event_id")),
    ]


class TelemetryResponse(ProtocolModel):
    accepted_event_ids: Annotated[list[IdStr], AfterValidator(require_unique)]
