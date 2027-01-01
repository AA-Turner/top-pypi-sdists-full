from typing import Literal

from elementary_runtime.protocol.enums import TaskType
from elementary_runtime.protocol.tasks.envelope import (
    TaskResultEnvelope,
    WarehouseTaskEnvelope,
)
from elementary_runtime.protocol.tasks.sql_query import (
    SqlQueryResultPayload,
    SqlQueryTaskPayload,
)


class RunSqlTaskPayload(SqlQueryTaskPayload):
    pass


class RunSqlTask(WarehouseTaskEnvelope):
    task_type: Literal[TaskType.RUN_SQL_V1]
    payload: RunSqlTaskPayload


class RunSqlResultPayload(SqlQueryResultPayload):
    pass


class RunSqlResult(TaskResultEnvelope):
    task_type: Literal[TaskType.RUN_SQL_V1]
    payload: RunSqlResultPayload
