from typing import Annotated

from pydantic import AfterValidator, Field

from elementary_runtime.common.validators import require_unique
from elementary_runtime.protocol.base import (
    ErrorMessage,
    IdStr,
    NonEmptyStr,
    ProtocolModel,
)
from elementary_runtime.protocol.enums import ErrorCode
from elementary_runtime.protocol.limits import MAX_HEARTBEAT_TASKS


class TaskErrorDetail(ProtocolModel):
    message: ErrorMessage


class ErrorDetails(ProtocolModel):
    field: NonEmptyStr | None = None
    task_ids: Annotated[
        list[IdStr],
        Field(default_factory=list, max_length=MAX_HEARTBEAT_TASKS),
        AfterValidator(require_unique),
    ]


class ErrorBody(ProtocolModel):
    code: ErrorCode
    message: ErrorMessage
    request_id: IdStr
    retryable: bool
    details: ErrorDetails | None


class ErrorResponse(ProtocolModel):
    error: ErrorBody
