import asyncio
import json
import os
import signal
from typing import Any

import httpx
import pandas as pd
import pytest

from elementary_runtime.cli.run import run_runtime
from elementary_runtime.config.connections import WarehouseConnection
from elementary_runtime.config.runtime import RuntimeConfig
from elementary_runtime.protocol.enums import ExceptionOperation, RuntimeStopReason
from elementary_runtime.protocol.http import Headers, Paths
from elementary_runtime.warehouses.clients.base import (
    BaseConnectionParams,
    WarehouseClient,
)
from elementary_runtime.warehouses.factory import WarehouseClientFactory

from .factory import Factory


class _Params(BaseConnectionParams):
    @property
    def database_name(self) -> str:
        return Factory.DATABASE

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


def test_sigterm_stops_and_emits_lifecycle_telemetry(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    events = _install_cloud(monkeypatch, stop_on_register=True)
    monkeypatch.setattr(
        "elementary_runtime.warehouses.registry.WarehouseClientFactory",
        _Factory,
    )
    config = RuntimeConfig.from_dict(Factory.runtime_config())

    reason = asyncio.run(
        asyncio.wait_for(
            _run(config),
            timeout=5,
        )
    )

    assert reason is RuntimeStopReason.GRACEFUL
    flat = [event for batch in events for event in batch]
    assert [event["type"] for event in flat] == [
        "runtime_started",
        "runtime_stopped",
    ]
    assert flat[1]["fields"]["reason"] == "graceful"


def test_unexpected_failure_is_reported_without_the_message(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    events = _install_cloud(monkeypatch, stop_on_register=False)

    async def fail(self: object) -> RuntimeStopReason:
        del self
        raise RuntimeError("select secret_column from customers")

    monkeypatch.setattr("elementary_runtime.cli.run.Orchestrator.run", fail)
    config = RuntimeConfig.from_dict(Factory.runtime_config())

    with pytest.raises(RuntimeError, match="secret_column"):
        asyncio.run(_run(config))

    flat = [event for batch in events for event in batch]
    rendered = json.dumps(flat)
    assert "secret_column" not in rendered
    exception = next(event for event in flat if event["type"] == "runtime_exception")
    assert exception["fields"]["exception_type"] == "RuntimeError"
    assert exception["fields"]["operation"] == ExceptionOperation.SHUTDOWN.value
    stopped = next(event for event in flat if event["type"] == "runtime_stopped")
    assert stopped["fields"]["reason"] == RuntimeStopReason.FAILED.value


def _install_cloud(
    monkeypatch: pytest.MonkeyPatch, *, stop_on_register: bool
) -> list[list[dict[str, Any]]]:
    events: list[list[dict[str, Any]]] = []
    real_client = httpx.AsyncClient

    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path.endswith(Paths.TELEMETRY):
            body = json.loads(request.content)
            batch = body["events"]
            events.append(batch)
            return httpx.Response(
                200,
                json={"accepted_event_ids": [event["event_id"] for event in batch]},
            )
        if request.url.path.endswith(Paths.REGISTER_INSTANCE):
            assert request.headers[Headers.INSTANCE_ID] == Factory.INSTANCE_ID
            if stop_on_register:
                os.kill(os.getpid(), signal.SIGTERM)
            return httpx.Response(204)
        if request.url.path.endswith(Paths.STREAM_TASKS):
            return httpx.Response(200, text=_stream_end())
        return httpx.Response(200, json={"tasks": []})

    def client(**kwargs: Any) -> httpx.AsyncClient:
        kwargs["transport"] = httpx.MockTransport(handler)
        return real_client(**kwargs)

    monkeypatch.setattr("elementary_runtime.cli.run.httpx.AsyncClient", client)
    return events


async def _run(config: RuntimeConfig) -> RuntimeStopReason:
    return await run_runtime(config, Factory.INSTANCE_ID)


def _stream_end() -> str:
    return 'event: stream_end\ndata: {"reason": "server_shutdown"}\n\n'
