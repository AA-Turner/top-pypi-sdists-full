import pandas as pd

from elementary_runtime.config.sections import LimitsConfig
from elementary_runtime.execution.sql import ELEMENTARY_TASK_ID
from elementary_runtime.execution.worker.handlers import SqlTestHandler
from elementary_runtime.execution.worker.query_executor import SqlQueryExecutor
from elementary_runtime.protocol.enums import TaskType
from elementary_runtime.protocol.tasks.sql_query import SqlExecutionStatus
from elementary_runtime.protocol.tasks.sql_test import (
    CloudTestSource,
    SqlTestTaskPayload,
)

from ...factory import Factory, ScriptedClient


def test_sql_test_includes_the_cloud_test_tag() -> None:
    client = ScriptedClient([pd.DataFrame({"id": [1], "elementary_row_count": [1]})])
    result = SqlTestHandler(
        clients=Factory.registry(client),
        limits=LimitsConfig(),
        executor=SqlQueryExecutor(),
    ).handle(Factory.sql_test_task())
    assert result.task_type is TaskType.SQL_TEST_V1
    assert SqlTestHandler.task_type is TaskType.SQL_TEST_V1
    assert result.task_id == Factory.TASK_ID
    assert result.delivery_id == Factory.DELIVERY_ID
    assert result.payload.execution_status is SqlExecutionStatus.COMPLETED
    assert result.payload.row_count == 1
    query = client.queries[0][0]
    assert f"elementary_task_id: {Factory.TASK_ID}" in query
    assert f"elementary_cloud_test_id: {Factory.SOURCE_ID}" in query


def test_payload_tag_cannot_override_the_task_id() -> None:
    client = ScriptedClient([pd.DataFrame({"id": [1], "elementary_row_count": [1]})])
    task = Factory.sql_test_task(
        payload=SqlTestTaskPayload(
            sql=Factory.SQL,
            query_timeout_seconds=30,
            sample_row_limit=10,
            source=CloudTestSource(type="cloud_test", id=Factory.SOURCE_ID),
            tags={ELEMENTARY_TASK_ID: "override", "cost_center": "finance"},
        )
    )
    SqlTestHandler(
        clients=Factory.registry(client),
        limits=LimitsConfig(),
        executor=SqlQueryExecutor(),
    ).handle(task)
    query = client.queries[0][0]
    assert f"elementary_task_id: {Factory.TASK_ID}" in query
    assert "elementary_task_id: override" not in query
    assert "cost_center: finance" in query
