import logging
from collections.abc import Mapping
from datetime import timedelta

import pandas as pd
from sqlalchemy.exc import DBAPIError

from elementary_runtime.execution.errors import SqlValidationError
from elementary_runtime.execution.redaction.messages import format_redacted_sql_error
from elementary_runtime.execution.sql import (
    ELEMENTARY_ROW_COUNT,
    build_count,
    build_counted_sample,
    validate_sql,
)
from elementary_runtime.execution.worker.errors import classify_warehouse_error
from elementary_runtime.execution.worker.limits import SqlQueryLimits
from elementary_runtime.execution.worker.sampling import encode_sample
from elementary_runtime.protocol.errors import TaskErrorDetail
from elementary_runtime.protocol.limits import MAX_ERROR_MESSAGE_LENGTH
from elementary_runtime.protocol.tasks.sql_query import (
    ResultSample,
    SqlExecutionStatus,
    SqlQueryResultPayload,
)
from elementary_runtime.warehouses.clients.base import WarehouseClient
from elementary_runtime.warehouses.exceptions import (
    WarehousePermissionError,
    WarehouseQueryTimeoutError,
    WarehouseStatementTimeoutUnsupportedError,
)

logger = logging.getLogger(__name__)

_FALLBACK_ERROR_MESSAGE = "Query failed."


class SqlQueryExecutor:
    def execute(
        self,
        client: WarehouseClient,
        sql: str,
        *,
        limits: SqlQueryLimits,
        tags: Mapping[str, str],
    ) -> SqlQueryResultPayload:
        payload = self._execute(client, sql, limits=limits, tags=tags)
        logger.info(
            "sql query execution finished",
            extra={"execution_status": payload.execution_status.value},
        )
        return payload

    def format_error(
        self,
        status: SqlExecutionStatus,
        error: Exception,
        limits: SqlQueryLimits,
    ) -> str:
        return format_redacted_sql_error(status, error, limits.query_timeout_seconds)

    def _execute(
        self,
        client: WarehouseClient,
        sql: str,
        *,
        limits: SqlQueryLimits,
        tags: Mapping[str, str],
    ) -> SqlQueryResultPayload:
        try:
            validate_sql(sql, client.warehouse)
        except SqlValidationError as error:
            return self._build_error_payload(
                SqlExecutionStatus.SQL_VALIDATION_FAILED,
                error,
                limits,
            )
        if not client.supports_statement_timeout:
            return self._build_error_payload(
                SqlExecutionStatus.TIMEOUT_NOT_SUPPORTED,
                WarehouseStatementTimeoutUnsupportedError(client.warehouse),
                limits,
            )
        try:
            return self._run_query(client, sql, limits=limits, tags=tags)
        except (
            WarehouseQueryTimeoutError,
            WarehousePermissionError,
            DBAPIError,
        ) as error:
            status = classify_warehouse_error(error)
            if status is None:
                raise
            return self._build_error_payload(status, error, limits)

    def _run_query(
        self,
        client: WarehouseClient,
        sql: str,
        *,
        limits: SqlQueryLimits,
        tags: Mapping[str, str],
    ) -> SqlQueryResultPayload:
        timeout = timedelta(seconds=limits.query_timeout_seconds)
        sample_row_limit = limits.sample_row_limit
        if sample_row_limit == 0:
            return _build_completed_payload(
                _read_count(client, sql, timeout=timeout, tags=tags),
                None,
            )
        df = client.run_query(
            build_counted_sample(sql, limit=sample_row_limit, tags=tags),
            timeout=timeout,
        )
        sample_df, row_count = _extract_row_count(df)
        return _build_completed_payload(
            row_count,
            encode_sample(sample_df, max_result_bytes=limits.max_result_bytes),
        )

    def _build_error_payload(
        self,
        status: SqlExecutionStatus,
        error: Exception,
        limits: SqlQueryLimits,
    ) -> SqlQueryResultPayload:
        message = self.format_error(status, error, limits).strip()
        if not message:
            message = _FALLBACK_ERROR_MESSAGE
        return SqlQueryResultPayload(
            execution_status=status,
            row_count=None,
            sample=None,
            error=TaskErrorDetail(message=message[:MAX_ERROR_MESSAGE_LENGTH]),
        )


def _extract_row_count(df: pd.DataFrame) -> tuple[pd.DataFrame, int]:
    matches = [
        column
        for column in df.columns
        if isinstance(column, str) and column.lower() == ELEMENTARY_ROW_COUNT
    ]
    if len(matches) != 1:
        raise ValueError("expected exactly one row count column")
    column = matches[0]
    row_count = 0 if df.empty else int(df[column].to_numpy()[0])
    sample_df = df.drop(columns=column)
    if not isinstance(sample_df, pd.DataFrame):
        raise TypeError("column drop must be a dataframe")
    return sample_df, row_count


def _read_count(
    client: WarehouseClient,
    sql: str,
    *,
    timeout: timedelta,
    tags: Mapping[str, str],
) -> int:
    df = client.run_query(build_count(sql, tags=tags), timeout=timeout)
    count = df.to_numpy()[0, 0]
    return int(count)


def _build_completed_payload(
    row_count: int,
    sample: ResultSample | None,
) -> SqlQueryResultPayload:
    return SqlQueryResultPayload(
        execution_status=SqlExecutionStatus.COMPLETED,
        row_count=row_count,
        sample=sample,
        error=None,
    )
