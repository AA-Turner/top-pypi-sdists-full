from typing import Annotated

from pydantic import AfterValidator, Field

from elementary_runtime.common.validators import require_unique_attr
from elementary_runtime.protocol.base import IdStr, ProtocolModel
from elementary_runtime.protocol.enums import SubmittedResultStatus
from elementary_runtime.protocol.limits import MAX_RESULTS_PER_BATCH
from elementary_runtime.protocol.tasks.registry import TaskResult


class SubmitResultsRequest(ProtocolModel):
    results: Annotated[
        list[TaskResult],
        Field(max_length=MAX_RESULTS_PER_BATCH),
        AfterValidator(require_unique_attr("task_id")),
    ]


class SubmittedResult(ProtocolModel):
    task_id: IdStr
    status: SubmittedResultStatus


class SubmitResultsResponse(ProtocolModel):
    results: Annotated[
        list[SubmittedResult],
        Field(max_length=MAX_RESULTS_PER_BATCH),
        AfterValidator(require_unique_attr("task_id")),
    ]
