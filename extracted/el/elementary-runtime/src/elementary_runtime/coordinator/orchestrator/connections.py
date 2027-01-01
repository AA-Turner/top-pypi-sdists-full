import asyncio
import logging

from sqlalchemy.exc import SQLAlchemyError

from elementary_runtime.common.timeouts import TIMEOUT_ERRORS
from elementary_runtime.protocol.enums import ConnectionErrorCode, ConnectionHealth
from elementary_runtime.protocol.instances import (
    ConnectionReport,
    ObservedWarehouseIdentity,
)
from elementary_runtime.warehouses.clients.base import WarehouseClient
from elementary_runtime.warehouses.exceptions import (
    WarehouseAuthenticationError,
    WarehouseConnectivityError,
    WarehouseDriverNotInstalledError,
    WarehouseError,
    WarehousePermissionError,
    WarehouseQueryTimeoutError,
)
from elementary_runtime.warehouses.registry import WarehouseClientRegistry

logger = logging.getLogger(__name__)

_CHECK_SQL = "SELECT 1"

_ERROR_CODES: dict[type[WarehouseError], ConnectionErrorCode] = {
    WarehouseAuthenticationError: ConnectionErrorCode.AUTHENTICATION_FAILED,
    WarehouseConnectivityError: ConnectionErrorCode.NETWORK_UNREACHABLE,
    WarehousePermissionError: ConnectionErrorCode.PERMISSION_DENIED,
    WarehouseQueryTimeoutError: ConnectionErrorCode.QUERY_TIMEOUT,
}


def _get_error_code(error: Exception) -> ConnectionErrorCode:
    for error_type, code in _ERROR_CODES.items():
        if isinstance(error, error_type):
            return code
    return ConnectionErrorCode.QUERY_FAILED


def _build_unhealthy_report(
    warehouse_connection_id: str, error_code: ConnectionErrorCode
) -> ConnectionReport:
    return ConnectionReport(
        warehouse_connection_id=warehouse_connection_id,
        health=ConnectionHealth.UNHEALTHY,
        observed_warehouse_identity=None,
        error_code=error_code,
    )


def _build_healthy_report(
    client: WarehouseClient, warehouse_connection_id: str
) -> ConnectionReport:
    database = client.database_name or None
    return ConnectionReport(
        warehouse_connection_id=warehouse_connection_id,
        health=ConnectionHealth.HEALTHY,
        observed_warehouse_identity=ObservedWarehouseIdentity(
            warehouse_type=client.warehouse,
            database=database,
        ),
        error_code=None,
    )


async def _check_connection(
    clients: WarehouseClientRegistry,
    warehouse_connection_id: str,
    timeout: float,
) -> ConnectionReport:
    try:
        client = clients.get(warehouse_connection_id)
        await asyncio.wait_for(
            asyncio.to_thread(client.run_query, _CHECK_SQL),
            timeout=timeout,
        )
        report = _build_healthy_report(client, warehouse_connection_id)
    except TIMEOUT_ERRORS:
        report = _build_unhealthy_report(
            warehouse_connection_id, ConnectionErrorCode.QUERY_TIMEOUT
        )
    except WarehouseDriverNotInstalledError as e:
        logger.error(
            "Missing drivers for warehouse %s, please install the necessary extra [%s]",
            e.warehouse,
            e.extra,
        )
        report = _build_unhealthy_report(
            warehouse_connection_id, ConnectionErrorCode.QUERY_FAILED
        )
    except (WarehouseError, SQLAlchemyError) as error:
        logger.exception("Unexpected error while connecting to warehouse.")
        report = _build_unhealthy_report(
            warehouse_connection_id, _get_error_code(error)
        )
    logger.info(
        "warehouse connection check finished",
        extra={
            "warehouse_connection_id": warehouse_connection_id,
            "health": report.health.value,
            "error_code": (
                None if report.error_code is None else report.error_code.value
            ),
        },
    )
    return report


async def check_connections(
    clients: WarehouseClientRegistry,
    timeout: float,
) -> list[ConnectionReport]:
    connection_ids = clients.list_connection_ids()
    logger.info(
        "warehouse connection checks started",
        extra={"count": len(connection_ids)},
    )
    reports = list(
        await asyncio.gather(
            *(
                _check_connection(clients, connection_id, timeout)
                for connection_id in connection_ids
            )
        )
    )
    unhealthy = sum(report.health is ConnectionHealth.UNHEALTHY for report in reports)
    logger.info(
        "warehouse connection checks finished",
        extra={"count": len(reports), "unhealthy": unhealthy},
    )
    return reports
