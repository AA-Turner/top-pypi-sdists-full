from typing import Literal

from elementary_runtime.protocol.base import IdStr, ProtocolModel
from elementary_runtime.protocol.enums import TaskType, TestSourceType
from elementary_runtime.protocol.tasks.envelope import (
    TaskResultEnvelope,
    WarehouseTaskEnvelope,
)
from elementary_runtime.protocol.tasks.sql_query import (
    SqlQueryResultPayload,
    SqlQueryTaskPayload,
)


class CloudTestSource(ProtocolModel):
    type: Literal[TestSourceType.CLOUD_TEST]
    id: IdStr


class SqlTestTaskPayload(SqlQueryTaskPayload):
    source: CloudTestSource


class SqlTestTask(WarehouseTaskEnvelope):
    task_type: Literal[TaskType.SQL_TEST_V1]
    payload: SqlTestTaskPayload


class SqlTestResultPayload(SqlQueryResultPayload):
    pass


class SqlTestResult(TaskResultEnvelope):
    task_type: Literal[TaskType.SQL_TEST_V1]
    payload: SqlTestResultPayload
