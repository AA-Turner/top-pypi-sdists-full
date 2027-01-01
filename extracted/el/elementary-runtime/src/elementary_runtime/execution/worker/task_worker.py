from typing import assert_never

from elementary_runtime.config.sections import LimitsConfig
from elementary_runtime.execution.worker.handlers.run_sql import RunSqlHandler
from elementary_runtime.execution.worker.handlers.sql_test import (
    SqlTestHandler,
)
from elementary_runtime.execution.worker.query_executor import SqlQueryExecutor
from elementary_runtime.protocol.tasks.registry import Task, TaskResult
from elementary_runtime.protocol.tasks.run_sql import RunSqlTask
from elementary_runtime.protocol.tasks.sql_test import SqlTestTask
from elementary_runtime.warehouses.registry import WarehouseClientRegistry


class TaskWorker:
    def __init__(
        self, *, clients: WarehouseClientRegistry, limits: LimitsConfig
    ) -> None:
        executor = SqlQueryExecutor()
        self._run_sql = RunSqlHandler(clients=clients, limits=limits, executor=executor)
        self._sql_test = SqlTestHandler(
            clients=clients, limits=limits, executor=executor
        )

    def run(self, task: Task) -> TaskResult:
        if isinstance(task, RunSqlTask):
            return self._run_sql.handle(task)
        if isinstance(task, SqlTestTask):
            return self._sql_test.handle(task)
        assert_never(task)
