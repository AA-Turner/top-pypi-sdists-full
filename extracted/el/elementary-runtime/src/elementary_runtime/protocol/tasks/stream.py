from typing import Annotated, Literal

from pydantic import Field

from elementary_runtime.protocol.base import ProtocolModel
from elementary_runtime.protocol.enums import StreamEndReason, StreamEventType
from elementary_runtime.protocol.errors import ErrorBody
from elementary_runtime.protocol.limits import MAX_AVAILABLE_SLOTS
from elementary_runtime.protocol.tasks.registry import Task


class StreamTasksQuery(ProtocolModel):
    available_slots: Annotated[
        int,
        Field(
            ge=1,
            le=MAX_AVAILABLE_SLOTS,
            description="additional tasks the runtime will accept",
        ),
    ]

    def to_params(self) -> dict[str, str]:
        return {"available_slots": str(self.available_slots)}


class TaskEvent(ProtocolModel):
    event: Literal[StreamEventType.TASK]
    data: Task


class StreamEndData(ProtocolModel):
    reason: StreamEndReason


class StreamEndEvent(ProtocolModel):
    event: Literal[StreamEventType.STREAM_END]
    data: StreamEndData


class StreamErrorEvent(ProtocolModel):
    event: Literal[StreamEventType.ERROR]
    data: ErrorBody


StreamEvent = Annotated[
    TaskEvent | StreamEndEvent | StreamErrorEvent,
    Field(discriminator="event"),
]
