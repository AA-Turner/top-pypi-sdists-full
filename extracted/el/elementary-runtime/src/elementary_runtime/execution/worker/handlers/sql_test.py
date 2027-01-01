from typing import ClassVar

from elementary_runtime.execution.sql.wrapping import (
    ELEMENTARY_CLOUD_TEST_ID,
    ELEMENTARY_TASK_ID,
)
from elementary_runtime.execution.worker.handlers.sql_query import SqlQueryTaskHandler
from elementary_runtime.protocol.enums import TaskType
from elementary_runtime.protocol.tasks.sql_query import SqlQueryResultPayload
from elementary_runtime.protocol.tasks.sql_test import (
    SqlTestResult,
    SqlTestResultPayload,
    SqlTestTask,
)


class SqlTestHandler(SqlQueryTaskHandler[SqlTestTask, SqlTestResult]):
    task_type: ClassVar[TaskType] = TaskType.SQL_TEST_V1

    def _get_tags(self, task: SqlTestTask) -> dict[str, str]:
        return {
            ELEMENTARY_TASK_ID: task.task_id,
            ELEMENTARY_CLOUD_TEST_ID: task.payload.source.id,
        }

    def _build_result(
        self,
        task: SqlTestTask,
        payload: SqlQueryResultPayload,
        duration_seconds: float,
    ) -> SqlTestResult:
        return SqlTestResult(
            task_id=task.task_id,
            delivery_id=task.delivery_id,
            duration_seconds=duration_seconds,
            task_type=self.task_type,
            payload=SqlTestResultPayload.model_validate(payload.model_dump()),
        )
