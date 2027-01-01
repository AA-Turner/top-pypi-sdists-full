import logging
from datetime import timedelta

import pandas as pd
import pytest
from sqlalchemy.exc import DBAPIError

from elementary_runtime.execution.sql import (
    ELEMENTARY_CLOUD_TEST_ID,
    ELEMENTARY_TASK_ID,
)
from elementary_runtime.execution.worker.limits import SqlQueryLimits
from elementary_runtime.execution.worker.query_executor import SqlQueryExecutor
from elementary_runtime.protocol.limits import MAX_ERROR_MESSAGE_LENGTH
from elementary_runtime.protocol.tasks.sql_query import SqlExecutionStatus
from elementary_runtime.warehouses.exceptions import (
    WarehouseAuthenticationError,
    WarehousePermissionError,
    WarehouseQueryTimeoutError,
)

from ..factory import Factory, ScriptedClient

_TAGS = {
    ELEMENTARY_TASK_ID: Factory.TASK_ID,
    ELEMENTARY_CLOUD_TEST_ID: Factory.SOURCE_ID,
}


def test_zero_sample_limit_runs_only_the_count() -> None:
    client = ScriptedClient([pd.DataFrame({"count": [4]})])
    payload = SqlQueryExecutor().execute(
        client,
        Factory.SQL,
        limits=Factory.limits(sample_row_limit=0),
        tags=_TAGS,
    )
    assert payload.execution_status is SqlExecutionStatus.COMPLETED
    assert payload.row_count == 4
    assert payload.sample is None
    assert len(client.queries) == 1
    assert "count(*)" in client.queries[0][0]
    assert "limit " not in client.queries[0][0]
    assert client.queries[0][1] == timedelta(seconds=30)


def test_sample_and_count_come_from_one_query() -> None:
    client = ScriptedClient(
        [pd.DataFrame({"id": [1, 2], "elementary_row_count": [2, 2]})]
    )
    payload = SqlQueryExecutor().execute(
        client,
        Factory.SQL,
        limits=Factory.limits(sample_row_limit=10),
        tags=_TAGS,
    )
    assert payload.row_count == 2
    assert payload.sample is not None
    assert [row["id"] for row in payload.sample.rows] == [1, 2]
    assert "elementary_row_count" not in payload.sample.rows[0]
    assert len(client.queries) == 1
    assert "count(*) over ()" in client.queries[0][0]
    assert "limit 10" in client.queries[0][0]


def test_window_count_is_the_full_result_size() -> None:
    client = ScriptedClient(
        [pd.DataFrame({"id": [1, 2], "elementary_row_count": [40, 40]})]
    )
    payload = SqlQueryExecutor().execute(
        client,
        Factory.SQL,
        limits=Factory.limits(sample_row_limit=2),
        tags=_TAGS,
    )
    assert payload.row_count == 40
    assert payload.sample is not None
    assert [row["id"] for row in payload.sample.rows] == [1, 2]
    assert len(client.queries) == 1
    assert "limit 2" in client.queries[0][0]


def test_empty_result_has_zero_row_count_and_keeps_headers() -> None:
    client = ScriptedClient([pd.DataFrame(columns=["id", "elementary_row_count"])])
    payload = SqlQueryExecutor().execute(
        client,
        Factory.SQL,
        limits=Factory.limits(),
        tags=_TAGS,
    )
    assert payload.row_count == 0
    assert payload.sample is not None
    assert [header.id for header in payload.sample.headers] == ["id"]
    assert payload.sample.rows == []
    assert len(client.queries) == 1


def test_row_count_column_match_ignores_case() -> None:
    client = ScriptedClient([pd.DataFrame({"id": [1], "ELEMENTARY_ROW_COUNT": [40]})])
    payload = SqlQueryExecutor().execute(
        client,
        Factory.SQL,
        limits=Factory.limits(sample_row_limit=1),
        tags=_TAGS,
    )
    assert payload.row_count == 40
    assert payload.sample is not None
    assert payload.sample.rows == [{"id": 1}]


def test_duplicate_row_count_column_is_rejected() -> None:
    client = ScriptedClient(
        [
            pd.DataFrame(
                [[7, 40]],
                columns=["elementary_row_count", "elementary_row_count"],
            )
        ]
    )
    with pytest.raises(ValueError, match="exactly one row count column"):
        SqlQueryExecutor().execute(
            client,
            Factory.SQL,
            limits=Factory.limits(sample_row_limit=1),
            tags=_TAGS,
        )


def test_effective_limit_is_the_limit_passed_in() -> None:
    client = ScriptedClient([pd.DataFrame({"id": [1], "elementary_row_count": [1]})])
    SqlQueryExecutor().execute(
        client,
        Factory.SQL,
        limits=Factory.limits(sample_row_limit=1),
        tags=_TAGS,
    )
    assert "limit 1" in client.queries[0][0]


def test_tags_are_present_on_every_query() -> None:
    client = ScriptedClient([pd.DataFrame({"id": [1], "elementary_row_count": [2]})])
    SqlQueryExecutor().execute(
        client,
        Factory.SQL,
        limits=Factory.limits(sample_row_limit=1),
        tags=_TAGS,
    )
    for query, timeout in client.queries:
        assert f"elementary_task_id: {Factory.TASK_ID}" in query
        assert f"elementary_cloud_test_id: {Factory.SOURCE_ID}" in query
        assert timeout == timedelta(seconds=30)


def test_validation_failure_does_not_query() -> None:
    client = ScriptedClient()
    payload = SqlQueryExecutor().execute(
        client,
        "drop table customers",
        limits=Factory.limits(),
        tags=_TAGS,
    )
    assert payload.execution_status is SqlExecutionStatus.SQL_VALIDATION_FAILED
    assert payload.error is not None
    assert "customers" not in payload.error.message
    assert client.queries == []


def test_timeout_not_supported_does_not_query() -> None:
    client = ScriptedClient(supports_timeout=False)
    payload = SqlQueryExecutor().execute(
        client,
        Factory.SQL,
        limits=Factory.limits(),
        tags=_TAGS,
    )
    assert payload.execution_status is SqlExecutionStatus.TIMEOUT_NOT_SUPPORTED
    assert payload.error is not None
    assert "snowflake" in payload.error.message
    assert client.queries == []


def test_permission_error_is_redacted() -> None:
    client = ScriptedClient([WarehousePermissionError(Factory.SECRET_SQL)])
    payload = SqlQueryExecutor().execute(
        client,
        Factory.SQL,
        limits=Factory.limits(),
        tags=_TAGS,
    )
    assert payload.execution_status is SqlExecutionStatus.PERMISSION_DENIED
    assert payload.row_count is None
    assert payload.sample is None
    assert payload.error is not None
    assert "secret_marker" not in payload.error.message


def test_timeout_error_is_redacted() -> None:
    client = ScriptedClient(
        [WarehouseQueryTimeoutError(f"timeout of 12 seconds {Factory.SECRET_SQL}")]
    )
    payload = SqlQueryExecutor().execute(
        client,
        Factory.SQL,
        limits=Factory.limits(),
        tags=_TAGS,
    )
    assert payload.execution_status is SqlExecutionStatus.QUERY_TIMEOUT
    assert payload.error is not None
    assert "secret_marker" not in payload.error.message
    assert "12 seconds" in payload.error.message


def test_query_error_is_redacted() -> None:
    client = ScriptedClient(
        [DBAPIError(Factory.SECRET_SQL, {}, Exception(Factory.SECRET_SQL))]
    )
    payload = SqlQueryExecutor().execute(
        client,
        Factory.SQL,
        limits=Factory.limits(),
        tags=_TAGS,
    )
    assert payload.execution_status is SqlExecutionStatus.QUERY_ERROR
    assert payload.error is not None
    assert payload.error.message == "Query failed (DBAPIError)."
    assert "secret_marker" not in payload.error.message


def test_invalidated_connection_is_reraised() -> None:
    error = DBAPIError(
        Factory.SECRET_SQL,
        {},
        Exception("secret_marker"),
        connection_invalidated=True,
    )
    client = ScriptedClient([error])
    with pytest.raises(DBAPIError):
        SqlQueryExecutor().execute(
            client,
            Factory.SQL,
            limits=Factory.limits(),
            tags=_TAGS,
        )


def test_unclassified_error_is_reraised() -> None:
    client = ScriptedClient([WarehouseAuthenticationError(Factory.SECRET_SQL)])
    with pytest.raises(WarehouseAuthenticationError):
        SqlQueryExecutor().execute(
            client,
            Factory.SQL,
            limits=Factory.limits(),
            tags=_TAGS,
        )


def test_sql_is_not_logged(caplog: pytest.LogCaptureFixture) -> None:
    caplog.set_level(logging.INFO)
    client = ScriptedClient([pd.DataFrame({"id": [1], "elementary_row_count": [1]})])
    SqlQueryExecutor().execute(
        client,
        Factory.SECRET_SQL,
        limits=Factory.limits(),
        tags=_TAGS,
    )
    assert "secret_marker" not in caplog.text


class _VerboseExecutor(SqlQueryExecutor):
    def format_error(
        self,
        status: SqlExecutionStatus,
        error: Exception,
        limits: SqlQueryLimits,
    ) -> str:
        return "X" * (MAX_ERROR_MESSAGE_LENGTH + 25)


class _BlankExecutor(SqlQueryExecutor):
    def format_error(
        self,
        status: SqlExecutionStatus,
        error: Exception,
        limits: SqlQueryLimits,
    ) -> str:
        return "   "


def test_blank_format_error_uses_fallback_message() -> None:
    client = ScriptedClient([WarehousePermissionError(Factory.SECRET_SQL)])
    payload = _BlankExecutor().execute(
        client,
        Factory.SQL,
        limits=Factory.limits(),
        tags=_TAGS,
    )
    assert payload.error is not None
    assert payload.error.message == "Query failed."


def test_format_error_override_is_capped() -> None:
    client = ScriptedClient([WarehousePermissionError(Factory.SECRET_SQL)])
    payload = _VerboseExecutor().execute(
        client,
        Factory.SQL,
        limits=Factory.limits(),
        tags=_TAGS,
    )
    assert payload.error is not None
    assert payload.error.message == "X" * MAX_ERROR_MESSAGE_LENGTH
    assert "secret_marker" not in payload.error.message
