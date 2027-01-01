from collections.abc import Sequence
from datetime import timedelta
from typing import Any

import pandas as pd
from sqlalchemy.sql import Selectable
from sqlalchemy.sql.elements import TextClause

from elementary_runtime.config.connections import WarehouseConnection
from elementary_runtime.config.runtime import RuntimeConfig
from elementary_runtime.execution.worker.limits import SqlQueryLimits
from elementary_runtime.protocol.enums import TaskType
from elementary_runtime.protocol.tasks.run_sql import RunSqlTask, RunSqlTaskPayload
from elementary_runtime.protocol.tasks.sql_test import (
    CloudTestSource,
    SqlTestTask,
    SqlTestTaskPayload,
)
from elementary_runtime.warehouses.clients.base import (
    BaseConnectionParams,
    WarehouseClient,
)
from elementary_runtime.warehouses.factory import WarehouseClientFactory
from elementary_runtime.warehouses.registry import WarehouseClientRegistry


class Factory:
    CONNECTION_ID = "connection-id"
    TASK_ID = "task-id"
    DELIVERY_ID = "delivery-id"
    SOURCE_ID = "cloud-test-id"
    TOKEN = "runtime-token"
    SQL = "select 1 as id"
    SECRET_SQL = "select secret_marker from customers"

    @classmethod
    def limits(cls, **overrides: Any) -> SqlQueryLimits:
        values: dict[str, Any] = {
            "query_timeout_seconds": 30,
            "sample_row_limit": 10,
            "max_result_bytes": 1_000_000,
        }
        values.update(overrides)
        return SqlQueryLimits(**values)

    @classmethod
    def run_sql_task(cls, **overrides: Any) -> RunSqlTask:
        task = RunSqlTask(
            task_id=cls.TASK_ID,
            delivery_id=cls.DELIVERY_ID,
            warehouse_connection_id=cls.CONNECTION_ID,
            task_type=TaskType.RUN_SQL_V1,
            payload=RunSqlTaskPayload(
                sql=cls.SQL,
                query_timeout_seconds=30,
                sample_row_limit=10,
            ),
        )
        if not overrides:
            return task
        return task.model_copy(update=overrides)

    @classmethod
    def sql_test_task(cls, **overrides: Any) -> SqlTestTask:
        task = SqlTestTask(
            task_id=cls.TASK_ID,
            delivery_id=cls.DELIVERY_ID,
            warehouse_connection_id=cls.CONNECTION_ID,
            task_type=TaskType.SQL_TEST_V1,
            payload=SqlTestTaskPayload(
                sql=cls.SQL,
                query_timeout_seconds=30,
                sample_row_limit=10,
                source=CloudTestSource(type="cloud_test", id=cls.SOURCE_ID),
            ),
        )
        if not overrides:
            return task
        return task.model_copy(update=overrides)

    @classmethod
    def registry(cls, client: WarehouseClient) -> WarehouseClientRegistry:
        config = RuntimeConfig.from_dict(
            {
                "version": 1,
                "cloud": {"token": cls.TOKEN},
                "connections": [
                    {
                        "warehouse_connection_id": cls.CONNECTION_ID,
                        "type": "snowflake",
                        "account": "ab12345.eu-central-1",
                        "user": "elementary_runtime",
                        "password": "warehouse-password",
                        "role": "ELEMENTARY_RUNTIME",
                        "warehouse": "ELEMENTARY_WH",
                        "database": "ANALYTICS",
                    }
                ],
            }
        )
        return WarehouseClientRegistry(
            config.connections,
            factory=_FixedClientFactory(client),
        )


class ScriptedParams(BaseConnectionParams):
    @property
    def database_name(self) -> str | None:
        return None

    @property
    def schema_name(self) -> str | None:
        return None


class ScriptedClient(WarehouseClient):
    def __init__(
        self,
        results: Sequence[pd.DataFrame | Exception] = (),
        *,
        supports_timeout: bool = True,
        warehouse_name: str = "snowflake",
    ) -> None:
        super().__init__(ScriptedParams())
        self._results = list(results)
        self._supports_timeout = supports_timeout
        self._warehouse_name = warehouse_name
        self.queries: list[tuple[str, timedelta | None]] = []

    @property
    def warehouse(self) -> str:
        return self._warehouse_name

    @property
    def concurrency_supported(self) -> bool:
        return False

    @property
    def supports_statement_timeout(self) -> bool:
        return self._supports_timeout

    def run_query(
        self,
        query: str | Selectable | TextClause,
        params: dict[str, Any] | None = None,
        timeout: timedelta | None = None,
        elementary_query_type: str | None = None,
    ) -> pd.DataFrame:
        self.queries.append((str(query), timeout))
        if not self._results:
            raise AssertionError("no scripted query result")
        result = self._results.pop(0)
        if isinstance(result, Exception):
            raise result
        return result


class _FixedClientFactory(WarehouseClientFactory):
    def __init__(self, client: WarehouseClient) -> None:
        super().__init__()
        self._client = client

    def create(self, connection: WarehouseConnection) -> WarehouseClient:
        return self._client
