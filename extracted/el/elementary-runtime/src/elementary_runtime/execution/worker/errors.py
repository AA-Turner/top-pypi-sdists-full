from sqlalchemy.exc import DBAPIError

from elementary_runtime.protocol.tasks.sql_query import SqlExecutionStatus
from elementary_runtime.warehouses.exceptions import (
    WarehousePermissionError,
    WarehouseQueryTimeoutError,
)


def classify_warehouse_error(error: Exception) -> SqlExecutionStatus | None:
    if isinstance(error, WarehouseQueryTimeoutError):
        return SqlExecutionStatus.QUERY_TIMEOUT
    if isinstance(error, WarehousePermissionError):
        return SqlExecutionStatus.PERMISSION_DENIED
    if isinstance(error, DBAPIError) and not error.connection_invalidated:
        return SqlExecutionStatus.QUERY_ERROR
    return None
