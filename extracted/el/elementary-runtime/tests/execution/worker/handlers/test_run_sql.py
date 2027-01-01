import time

import pandas as pd
import pytest

from elementary_runtime.config.sections import LimitsConfig
from elementary_runtime.execution.sql import (
    ELEMENTARY_TASK_ID,
    build_counted_sample,
)
from elementary_runtime.execution.worker.handlers import RunSqlHandler
from elementary_runtime.execution.worker.query_executor import SqlQueryExecutor
from elementary_runtime.protocol.enums import TaskType
from elementary_runtime.protocol.tasks.run_sql import RunSqlTaskPayload
from elementary_runtime.protocol.tasks.sql_query import SqlExecutionStatus
from elementary_runtime.warehouses.clients.base import WarehouseClient
from elementary_runtime.warehouses.exceptions import UnknownWarehouseConnectionError
from elementary_runtime.warehouses.registry import BaseWarehouseClientRegistry

from ...factory import Factory, ScriptedClient


def _handler(
    client: ScriptedClient,
    limits: LimitsConfig | None = None,
) -> RunSqlHandler:
    return RunSqlHandler(
        clients=Factory.registry(client),
        limits=LimitsConfig() if limits is None else limits,
        executor=SqlQueryExecutor(),
    )


def test_run_sql_returns_a_tagged_result(monkeypatch: pytest.MonkeyPatch) -> None:
    times = iter([10.0, 12.5])
    monkeypatch.setattr(time, "monotonic", lambda: next(times))
    client = ScriptedClient([pd.DataFrame({"id": [1], "elementary_row_count": [1]})])
    result = _handler(client).handle(Factory.run_sql_task())
    assert result.task_type is TaskType.RUN_SQL_V1
    assert RunSqlHandler.task_type is TaskType.RUN_SQL_V1
    assert result.task_id == Factory.TASK_ID
    assert result.delivery_id == Factory.DELIVERY_ID
    assert result.duration_seconds == 2.5
    assert result.payload.execution_status is SqlExecutionStatus.COMPLETED
    assert result.payload.row_count == 1
    assert len(client.queries) == 1
    assert f"elementary_task_id: {Factory.TASK_ID}" in client.queries[0][0]
    assert "elementary_cloud_test_id" not in client.queries[0][0]


def test_payload_tags_follow_the_task_id() -> None:
    client = ScriptedClient([pd.DataFrame({"id": [1], "elementary_row_count": [1]})])
    task = Factory.run_sql_task(
        payload=RunSqlTaskPayload(
            sql=Factory.SQL,
            query_timeout_seconds=30,
            sample_row_limit=10,
            tags={"cost_center": "finance"},
        )
    )
    _handler(client).handle(task)
    query = client.queries[0][0]
    assert query.index(f"elementary_task_id: {Factory.TASK_ID}") < query.index(
        "cost_center: finance"
    )


def test_task_sample_limit_is_capped_by_config() -> None:
    client = ScriptedClient([pd.DataFrame({"id": [1], "elementary_row_count": [9]})])
    task = Factory.run_sql_task(
        payload=RunSqlTaskPayload(
            sql=Factory.SQL,
            query_timeout_seconds=30,
            sample_row_limit=10,
        )
    )
    result = _handler(client, LimitsConfig(max_sample_rows_returned=1)).handle(task)
    assert len(client.queries) == 1
    assert "limit 1" in client.queries[0][0]
    assert "count(*) over ()" in client.queries[0][0]
    assert result.payload.row_count == 9
    assert result.payload.sample is not None
    assert len(result.payload.sample.rows) == 1


def test_unknown_connection_propagates() -> None:
    task = Factory.run_sql_task(warehouse_connection_id="missing-connection")
    with pytest.raises(UnknownWarehouseConnectionError):
        _handler(ScriptedClient()).handle(task)


class _SingleClientRegistry(BaseWarehouseClientRegistry):
    def __init__(self, client: WarehouseClient) -> None:
        self._client = client

    def get(self, warehouse_connection_id: str) -> WarehouseClient:
        return self._client


def test_handler_accepts_any_registry_implementation() -> None:
    client = ScriptedClient([pd.DataFrame({"id": [1], "elementary_row_count": [1]})])
    handler = RunSqlHandler(
        clients=_SingleClientRegistry(client),
        limits=LimitsConfig(),
        executor=SqlQueryExecutor(),
    )
    result = handler.handle(Factory.run_sql_task())
    assert result.payload.execution_status is SqlExecutionStatus.COMPLETED
    assert client.queries[0][0] == build_counted_sample(
        Factory.SQL, limit=10, tags={ELEMENTARY_TASK_ID: Factory.TASK_ID}
    )
