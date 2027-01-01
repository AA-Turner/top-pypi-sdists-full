from typing import ClassVar

from elementary_runtime.execution.sql.wrapping import ELEMENTARY_TASK_ID
from elementary_runtime.execution.worker.handlers.sql_query import SqlQueryTaskHandler
from elementary_runtime.protocol.enums import TaskType
from elementary_runtime.protocol.tasks.run_sql import (
    RunSqlResult,
    RunSqlResultPayload,
    RunSqlTask,
)
from elementary_runtime.protocol.tasks.sql_query import SqlQueryResultPayload


class RunSqlHandler(SqlQueryTaskHandler[RunSqlTask, RunSqlResult]):
    task_type: ClassVar[TaskType] = TaskType.RUN_SQL_V1

    def _get_tags(self, task: RunSqlTask) -> dict[str, str]:
        return {ELEMENTARY_TASK_ID: task.task_id}

    def _build_result(
        self,
        task: RunSqlTask,
        payload: SqlQueryResultPayload,
        duration_seconds: float,
    ) -> RunSqlResult:
        return RunSqlResult(
            task_id=task.task_id,
            delivery_id=task.delivery_id,
            duration_seconds=duration_seconds,
            task_type=self.task_type,
            payload=RunSqlResultPayload.model_validate(payload.model_dump()),
        )
