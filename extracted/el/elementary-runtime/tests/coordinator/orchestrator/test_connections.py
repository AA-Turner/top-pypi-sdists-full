from typing import cast

from sqlalchemy.exc import OperationalError

from elementary_runtime.coordinator.orchestrator.connections import check_connections
from elementary_runtime.protocol.enums import ConnectionErrorCode, ConnectionHealth
from elementary_runtime.warehouses.exceptions import (
    WarehouseAuthenticationError,
    WarehouseConnectivityError,
    WarehouseDriverNotInstalledError,
    WarehousePermissionError,
    WarehouseQueryTimeoutError,
)
from elementary_runtime.warehouses.registry import WarehouseClientRegistry

from ..factory import Factory


class _Client:
    def __init__(self, error: Exception | None = None) -> None:
        self._error = error
        self.queries: list[str] = []

    @property
    def warehouse(self) -> str:
        return "snowflake"

    @property
    def database_name(self) -> str | None:
        return "ANALYTICS"

    def run_query(self, query: str) -> object:
        self.queries.append(query)
        if self._error is not None:
            raise self._error
        return []


class _Clients:
    def __init__(self, client: _Client | Exception) -> None:
        self._client = client

    def list_connection_ids(self) -> list[str]:
        return [Factory.CONNECTION_ID]

    def get(self, warehouse_connection_id: str) -> _Client:
        if isinstance(self._client, Exception):
            raise self._client
        return self._client


async def test_healthy_connection_reports_identity() -> None:
    client = _Client()
    reports = await check_connections(
        cast(WarehouseClientRegistry, _Clients(client)), timeout=1
    )
    report = reports[0]
    assert client.queries == ["SELECT 1"]
    assert report.health is ConnectionHealth.HEALTHY
    assert report.error_code is None
    assert report.observed_warehouse_identity is not None
    assert report.observed_warehouse_identity.warehouse_type == "snowflake"
    assert report.observed_warehouse_identity.database == "ANALYTICS"


async def test_typed_errors_map_to_connection_codes() -> None:
    cases = [
        (
            WarehouseAuthenticationError("secret"),
            ConnectionErrorCode.AUTHENTICATION_FAILED,
        ),
        (WarehouseConnectivityError("host"), ConnectionErrorCode.NETWORK_UNREACHABLE),
        (WarehousePermissionError("denied"), ConnectionErrorCode.PERMISSION_DENIED),
        (WarehouseQueryTimeoutError("timeout"), ConnectionErrorCode.QUERY_TIMEOUT),
        (
            OperationalError("statement", {}, Exception("secret")),
            ConnectionErrorCode.QUERY_FAILED,
        ),
        (
            WarehouseDriverNotInstalledError("snowflake", "snowflake"),
            ConnectionErrorCode.QUERY_FAILED,
        ),
    ]
    for error, code in cases:
        reports = await check_connections(
            cast(WarehouseClientRegistry, _Clients(error)), timeout=1
        )
        assert reports[0].health is ConnectionHealth.UNHEALTHY
        assert reports[0].error_code is code
        assert "secret" not in str(reports[0])
