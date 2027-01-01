import time
from abc import ABC, abstractmethod
from typing import Generic, TypeVar

from elementary_runtime.config.sections import LimitsConfig
from elementary_runtime.execution.worker.handlers.base import TaskHandler
from elementary_runtime.execution.worker.limits import SqlQueryLimits
from elementary_runtime.execution.worker.query_executor import SqlQueryExecutor
from elementary_runtime.protocol.tasks.run_sql import RunSqlResult, RunSqlTask
from elementary_runtime.protocol.tasks.sql_query import SqlQueryResultPayload
from elementary_runtime.protocol.tasks.sql_test import (
    SqlTestResult,
    SqlTestTask,
)
from elementary_runtime.warehouses.registry import BaseWarehouseClientRegistry

SqlTaskT = TypeVar("SqlTaskT", bound=SqlTestTask | RunSqlTask)
SqlResultT = TypeVar("SqlResultT", bound=SqlTestResult | RunSqlResult)


class SqlQueryTaskHandler(
    TaskHandler[SqlTaskT, SqlResultT],
    ABC,
    Generic[SqlTaskT, SqlResultT],
):
    def __init__(
        self,
        *,
        clients: BaseWarehouseClientRegistry,
        limits: LimitsConfig,
        executor: SqlQueryExecutor,
    ) -> None:
        self._clients = clients
        self._limits = limits
        self._executor = executor

    def handle(self, task: SqlTaskT) -> SqlResultT:
        started = time.monotonic()
        client = self._clients.get(task.warehouse_connection_id)
        query_limits = SqlQueryLimits.from_task(task.payload, self._limits)
        tags = self._get_tags(task)
        for key, value in task.payload.tags.items():
            if key not in tags:
                tags[key] = value
        payload = self._executor.execute(
            client,
            task.payload.sql,
            limits=query_limits,
            tags=tags,
        )
        duration_seconds = time.monotonic() - started
        return self._build_result(task, payload, duration_seconds)

    @abstractmethod
    def _get_tags(self, task: SqlTaskT) -> dict[str, str]: ...

    @abstractmethod
    def _build_result(
        self,
        task: SqlTaskT,
        payload: SqlQueryResultPayload,
        duration_seconds: float,
    ) -> SqlResultT: ...
