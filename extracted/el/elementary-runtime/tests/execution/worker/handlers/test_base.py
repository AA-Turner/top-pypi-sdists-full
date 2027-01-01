from elementary_runtime.execution.worker.handlers import (
    RunSqlHandler,
    SqlTestHandler,
)
from elementary_runtime.protocol.enums import TaskType


def test_handlers_cover_every_task_type() -> None:
    assert {SqlTestHandler.task_type, RunSqlHandler.task_type} == set(TaskType)
