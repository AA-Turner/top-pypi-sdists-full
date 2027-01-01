from typing import assert_never

from elementary_runtime.execution.errors import SqlValidationError
from elementary_runtime.protocol.tasks.sql_query import SqlExecutionStatus
from elementary_runtime.warehouses.exceptions import (
    WarehouseQueryTimeoutError,
    WarehouseStatementTimeoutUnsupportedError,
)


def format_redacted_sql_error(
    status: SqlExecutionStatus,
    error: Exception,
    query_timeout_seconds: int,
) -> str:
    if status is SqlExecutionStatus.SQL_VALIDATION_FAILED:
        return _format_validation_error(error)
    if status is SqlExecutionStatus.QUERY_ERROR:
        return f"Query failed ({type(error).__name__})."
    if status is SqlExecutionStatus.QUERY_TIMEOUT:
        return _format_timeout_error(error, query_timeout_seconds)
    if status is SqlExecutionStatus.PERMISSION_DENIED:
        return "Query failed because of insufficient permissions."
    if status is SqlExecutionStatus.TIMEOUT_NOT_SUPPORTED:
        return _format_timeout_unsupported_error(error)
    if status is SqlExecutionStatus.RESULT_LIMIT_EXCEEDED:
        return "Query result exceeded the configured size limit."
    if status is SqlExecutionStatus.CONNECTION_ERROR:
        return (
            "Query did not run because the warehouse connection failed "
            f"({type(error).__name__})."
        )
    if status is SqlExecutionStatus.COMPLETED:
        raise ValueError("completed execution has no error")
    assert_never(status)


def _format_validation_error(error: Exception) -> str:
    if isinstance(error, SqlValidationError):
        return str(error)
    return "Failed to validate the SQL query."


def _format_timeout_error(error: Exception, configured_timeout_seconds: int) -> str:
    warehouse_seconds = (
        error.warehouse_timeout_seconds
        if isinstance(error, WarehouseQueryTimeoutError)
        else None
    )
    if warehouse_seconds is None or warehouse_seconds == configured_timeout_seconds:
        return (
            "Query exceeded the configured timeout of "
            f"{configured_timeout_seconds} seconds."
        )
    return (
        f"Query exceeded a warehouse timeout of {warehouse_seconds} seconds "
        f"(configured timeout is {configured_timeout_seconds} seconds)."
    )


def _format_timeout_unsupported_error(error: Exception) -> str:
    if isinstance(error, WarehouseStatementTimeoutUnsupportedError):
        return str(error)
    return "Statement timeouts are not supported."
