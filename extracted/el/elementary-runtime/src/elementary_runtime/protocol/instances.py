from typing import Annotated, Self

from pydantic import AfterValidator, Field, model_validator

from elementary_runtime.common.validators import require_unique, require_unique_attr
from elementary_runtime.protocol.base import (
    DisplayName,
    IdStr,
    NonEmptyStr,
    ProtocolModel,
)
from elementary_runtime.protocol.enums import (
    ConnectionErrorCode,
    ConnectionHealth,
    TaskType,
)
from elementary_runtime.protocol.limits import MAX_CONNECTIONS_PER_REGISTER


class ObservedWarehouseIdentity(ProtocolModel):
    warehouse_type: NonEmptyStr
    logical_identifier: NonEmptyStr | None = None
    database: NonEmptyStr | None = None


class ConnectionReport(ProtocolModel):
    warehouse_connection_id: IdStr
    health: ConnectionHealth
    observed_warehouse_identity: ObservedWarehouseIdentity | None
    error_code: ConnectionErrorCode | None

    @model_validator(mode="after")
    def error_code_matches_health(self) -> Self:
        if self.health is ConnectionHealth.UNHEALTHY:
            if self.error_code is None:
                raise ValueError("error_code is required when health is unhealthy")
        elif self.error_code is not None:
            raise ValueError("error_code must be null when health is not unhealthy")
        return self


class RegisterInstanceRequest(ProtocolModel):
    display_name: DisplayName | None
    agent_version: NonEmptyStr
    supported_task_types: Annotated[list[TaskType], AfterValidator(require_unique)]
    connections: Annotated[
        list[ConnectionReport],
        Field(max_length=MAX_CONNECTIONS_PER_REGISTER),
        AfterValidator(require_unique_attr("warehouse_connection_id")),
    ]
