from collections.abc import Mapping
from typing import Annotated, NamedTuple

from pydantic import Field

from elementary_runtime.protocol.enums import TaskType
from elementary_runtime.protocol.tasks.envelope import TaskEnvelope, TaskResultEnvelope
from elementary_runtime.protocol.tasks.run_sql import RunSqlResult, RunSqlTask
from elementary_runtime.protocol.tasks.sql_test import (
    SqlTestResult,
    SqlTestTask,
)

Task = Annotated[SqlTestTask | RunSqlTask, Field(discriminator="task_type")]
TaskResult = Annotated[
    SqlTestResult | RunSqlResult,
    Field(discriminator="task_type"),
]


class TaskModels(NamedTuple):
    task: type[TaskEnvelope]
    result: type[TaskResultEnvelope]


TASK_MODELS: Mapping[TaskType, TaskModels] = {
    TaskType.SQL_TEST_V1: TaskModels(
        task=SqlTestTask,
        result=SqlTestResult,
    ),
    TaskType.RUN_SQL_V1: TaskModels(
        task=RunSqlTask,
        result=RunSqlResult,
    ),
}
