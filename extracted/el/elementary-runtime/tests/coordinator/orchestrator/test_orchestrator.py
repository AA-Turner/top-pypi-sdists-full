import json

import httpx
import pandas as pd
import pytest

from elementary_runtime.config.connections import WarehouseConnection
from elementary_runtime.coordinator.errors import ApiRequestError
from elementary_runtime.coordinator.orchestrator.orchestrator import Orchestrator
from elementary_runtime.protocol.enums import ErrorCode, RuntimeStopReason
from elementary_runtime.protocol.http import Paths
from elementary_runtime.warehouses.clients.base import (
    BaseConnectionParams,
    WarehouseClient,
)
from elementary_runtime.warehouses.factory import WarehouseClientFactory
from elementary_runtime.warehouses.registry import WarehouseClientRegistry

from ..factory import Factory
from ._support import RecordingTelemetry, runtime_config


class _Params(BaseConnectionParams):
    @property
    def database_name(self) -> str:
        return "ANALYTICS"

    @property
    def schema_name(self) -> str | None:
        return None


class _Client(WarehouseClient):
    def __init__(self) -> None:
        super().__init__(_Params())

    @property
    def warehouse(self) -> str:
        return "snowflake"

    @property
    def concurrency_supported(self) -> bool:
        return False

    def run_query(self, *args: object, **kwargs: object) -> pd.DataFrame:
        del args, kwargs
        frame: pd.DataFrame = pd.DataFrame()
        return frame


class _Factory(WarehouseClientFactory):
    def create(self, connection: WarehouseConnection) -> WarehouseClient:
        del connection
        return _Client()


def _open(
    handler: object,
) -> tuple[Orchestrator, WarehouseClientRegistry, httpx.AsyncClient]:
    config = runtime_config(1)
    client = httpx.AsyncClient(
        transport=httpx.MockTransport(handler)  # type: ignore[arg-type]
    )
    warehouses = WarehouseClientRegistry(config.connections, factory=_Factory())
    return (
        Orchestrator(
            config,
            Factory.INSTANCE_ID,
            http_client=client,
            warehouses=warehouses,
            telemetry=RecordingTelemetry(),
        ),
        warehouses,
        client,
    )


async def test_run_registers_healthy_connections() -> None:
    registered: list[dict[str, object]] = []

    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path.endswith(Paths.REGISTER_INSTANCE):
            registered.append(json.loads(request.content))
            orchestrator.request_stop()
            return httpx.Response(204)
        return httpx.Response(200, json=Factory.heartbeat_response())

    orchestrator, warehouses, client = _open(handler)
    try:
        reason = await orchestrator.run()
    finally:
        warehouses.close()
        await client.aclose()
    assert reason is RuntimeStopReason.GRACEFUL
    connection = registered[0]["connections"][0]  # type: ignore[index]
    assert connection["health"] == "healthy"
    identity = connection["observed_warehouse_identity"]
    assert identity["warehouse_type"] == "snowflake"
    assert identity["database"] == "ANALYTICS"
    assert "run_sql.v1" in registered[0]["supported_task_types"]  # type: ignore[operator]


async def test_fatal_401_stops_the_orchestrator() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        del request
        return httpx.Response(
            401,
            json=Factory.error_body(
                code=ErrorCode.INVALID_TOKEN.value, retryable=False
            ),
        )

    orchestrator, warehouses, client = _open(handler)
    try:
        with pytest.raises(ApiRequestError) as caught:
            await orchestrator.run()
    finally:
        warehouses.close()
        await client.aclose()
    assert caught.value.code is ErrorCode.INVALID_TOKEN


async def test_stop_during_registration_returns_graceful() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        del request
        orchestrator.request_stop()
        return httpx.Response(503, json=Factory.error_body(retryable=True))

    orchestrator, warehouses, client = _open(handler)
    try:
        reason = await orchestrator.run()
    finally:
        warehouses.close()
        await client.aclose()
    assert reason is RuntimeStopReason.GRACEFUL
