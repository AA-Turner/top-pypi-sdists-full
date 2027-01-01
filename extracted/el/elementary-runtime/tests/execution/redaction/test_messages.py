import pytest
from sqlalchemy.exc import DBAPIError

from elementary_runtime.execution.errors import SqlValidationError
from elementary_runtime.execution.redaction.messages import format_redacted_sql_error
from elementary_runtime.protocol.limits import MAX_ERROR_MESSAGE_LENGTH
from elementary_runtime.protocol.tasks.sql_query import SqlExecutionStatus
from elementary_runtime.warehouses.exceptions import (
    WarehouseAuthenticationError,
    WarehouseConnectivityError,
    WarehousePermissionError,
    WarehouseQueryTimeoutError,
    WarehouseStatementTimeoutUnsupportedError,
    WarehouseUnsupportedConfigError,
)

_SECRET = "select secret_marker from customers"
_TIMEOUT_SECONDS = 30


def test_validation_error_uses_safe_message() -> None:
    message = format_redacted_sql_error(
        SqlExecutionStatus.SQL_VALIDATION_FAILED,
        SqlValidationError("SQL query must not be empty."),
        _TIMEOUT_SECONDS,
    )
    assert message == "SQL query must not be empty."
    assert len(message) <= MAX_ERROR_MESSAGE_LENGTH


def test_validation_error_does_not_echo_other_exceptions() -> None:
    message = format_redacted_sql_error(
        SqlExecutionStatus.SQL_VALIDATION_FAILED,
        Exception(_SECRET),
        _TIMEOUT_SECONDS,
    )
    assert _SECRET not in message
    assert message == "Failed to validate the SQL query."


def test_query_error_keeps_exception_type_only() -> None:
    message = format_redacted_sql_error(
        SqlExecutionStatus.QUERY_ERROR,
        DBAPIError(_SECRET, {}, Exception(_SECRET)),
        _TIMEOUT_SECONDS,
    )
    assert message == "Query failed (DBAPIError)."
    assert _SECRET not in message


def test_timeout_mentions_warehouse_and_configured_seconds() -> None:
    message = format_redacted_sql_error(
        SqlExecutionStatus.QUERY_TIMEOUT,
        WarehouseQueryTimeoutError(f"timeout of 12 seconds while running {_SECRET}"),
        _TIMEOUT_SECONDS,
    )
    assert message == (
        "Query exceeded a warehouse timeout of 12 seconds "
        "(configured timeout is 30 seconds)."
    )
    assert _SECRET not in message


def test_timeout_uses_configured_seconds_when_warehouse_seconds_match() -> None:
    message = format_redacted_sql_error(
        SqlExecutionStatus.QUERY_TIMEOUT,
        WarehouseQueryTimeoutError("timeout of 30 seconds"),
        _TIMEOUT_SECONDS,
    )
    assert message == "Query exceeded the configured timeout of 30 seconds."


def test_permission_error_is_fixed_text() -> None:
    message = format_redacted_sql_error(
        SqlExecutionStatus.PERMISSION_DENIED,
        WarehousePermissionError(_SECRET),
        _TIMEOUT_SECONDS,
    )
    assert message == "Query failed because of insufficient permissions."
    assert _SECRET not in message


def test_timeout_unsupported_uses_warehouse_name_only() -> None:
    message = format_redacted_sql_error(
        SqlExecutionStatus.TIMEOUT_NOT_SUPPORTED,
        WarehouseStatementTimeoutUnsupportedError("snowflake"),
        _TIMEOUT_SECONDS,
    )
    assert "snowflake" in message
    assert "statement timeouts are not supported" in message
    assert _SECRET not in format_redacted_sql_error(
        SqlExecutionStatus.TIMEOUT_NOT_SUPPORTED,
        Exception(_SECRET),
        _TIMEOUT_SECONDS,
    )


def test_result_limit_message_does_not_echo_the_exception() -> None:
    message = format_redacted_sql_error(
        SqlExecutionStatus.RESULT_LIMIT_EXCEEDED,
        Exception(_SECRET),
        _TIMEOUT_SECONDS,
    )
    assert message == "Query result exceeded the configured size limit."
    assert _SECRET not in message


@pytest.mark.parametrize(
    "error",
    [
        pytest.param(WarehouseConnectivityError(_SECRET), id="connectivity"),
        pytest.param(WarehouseAuthenticationError(_SECRET), id="authentication"),
        pytest.param(WarehouseUnsupportedConfigError(_SECRET), id="unsupported_config"),
    ],
)
def test_connection_error_keeps_exception_type_only(error: Exception) -> None:
    message = format_redacted_sql_error(
        SqlExecutionStatus.CONNECTION_ERROR,
        error,
        _TIMEOUT_SECONDS,
    )
    assert message == (
        "Query did not run because the warehouse connection failed "
        f"({type(error).__name__})."
    )
    assert _SECRET not in message
    assert len(message) <= MAX_ERROR_MESSAGE_LENGTH


def test_completed_status_has_no_error() -> None:
    with pytest.raises(ValueError, match="no error"):
        format_redacted_sql_error(
            SqlExecutionStatus.COMPLETED,
            Exception(_SECRET),
            _TIMEOUT_SECONDS,
        )
