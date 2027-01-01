from typing import Annotated

from pydantic import AfterValidator, Field

from elementary_runtime.common.validators import require_unique_attr
from elementary_runtime.protocol.base import IdStr, ProtocolModel
from elementary_runtime.protocol.enums import HeartbeatStatus
from elementary_runtime.protocol.limits import MAX_HEARTBEAT_TASKS


class TaskHeartbeat(ProtocolModel):
    task_id: IdStr
    delivery_id: IdStr


class HeartbeatTasksRequest(ProtocolModel):
    tasks: Annotated[
        list[TaskHeartbeat],
        Field(max_length=MAX_HEARTBEAT_TASKS),
        AfterValidator(require_unique_attr("task_id")),
    ]


class TaskHeartbeatStatus(ProtocolModel):
    task_id: IdStr
    status: HeartbeatStatus


class HeartbeatTasksResponse(ProtocolModel):
    tasks: Annotated[
        list[TaskHeartbeatStatus],
        Field(max_length=MAX_HEARTBEAT_TASKS),
        AfterValidator(require_unique_attr("task_id")),
    ]
