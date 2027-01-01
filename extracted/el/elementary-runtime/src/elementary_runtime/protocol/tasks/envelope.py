from typing import Annotated

from pydantic import Field

from elementary_runtime.protocol.base import IdStr, ProtocolModel


class TaskEnvelope(ProtocolModel):
    task_id: IdStr
    delivery_id: IdStr


class WarehouseTaskEnvelope(TaskEnvelope):
    warehouse_connection_id: IdStr


class TaskResultEnvelope(ProtocolModel):
    task_id: IdStr
    delivery_id: IdStr
    duration_seconds: Annotated[float, Field(ge=0.0)]
