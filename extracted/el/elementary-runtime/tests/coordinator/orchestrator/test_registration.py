import httpx
import pytest

from elementary_runtime.coordinator.api import CloudApi
from elementary_runtime.coordinator.backoff import BackoffPolicy
from elementary_runtime.coordinator.errors import ApiRequestError
from elementary_runtime.coordinator.orchestrator.lifecycle import StopSignal
from elementary_runtime.coordinator.orchestrator.registration import (
    register_until_accepted,
)
from elementary_runtime.protocol.enums import ErrorCode
from elementary_runtime.protocol.http import Headers, Paths
from elementary_runtime.protocol.instances import RegisterInstanceRequest

from ..factory import Factory
from ._support import http_config


def _request() -> RegisterInstanceRequest:
    return RegisterInstanceRequest(
        display_name=None,
        agent_version=Factory.AGENT_VERSION,
        supported_task_types=["run_sql.v1"],
        connections=[],
    )


async def test_retries_a_retryable_failure_then_succeeds() -> None:
    calls = {"count": 0}

    def handler(request: httpx.Request) -> httpx.Response:
        assert request.url.path.endswith(Paths.REGISTER_INSTANCE)
        calls["count"] += 1
        if calls["count"] == 1:
            return httpx.Response(
                503,
                headers={Headers.RETRY_AFTER: "0"},
                json=Factory.error_body(retryable=True),
            )
        return httpx.Response(204)

    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
        accepted = await register_until_accepted(
            CloudApi(http_config(), client),
            _request(),
            stop=StopSignal(),
            backoff=BackoffPolicy(base_seconds=0, max_seconds=0),
        )
    assert accepted is True
    assert calls["count"] == 2


async def test_transport_error_then_204_registers() -> None:
    calls = {"count": 0}

    def handler(request: httpx.Request) -> httpx.Response:
        del request
        calls["count"] += 1
        if calls["count"] == 1:
            raise httpx.ConnectError("connect failed")
        return httpx.Response(204)

    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
        accepted = await register_until_accepted(
            CloudApi(http_config(), client),
            _request(),
            stop=StopSignal(),
            backoff=BackoffPolicy(base_seconds=0, max_seconds=0),
        )
    assert accepted is True
    assert calls["count"] == 2


async def test_stop_during_backoff_returns_false() -> None:
    stop = StopSignal()

    def handler(request: httpx.Request) -> httpx.Response:
        del request
        stop.request_stop()
        return httpx.Response(
            503,
            headers={Headers.RETRY_AFTER: "30"},
            json=Factory.error_body(retryable=True),
        )

    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
        accepted = await register_until_accepted(
            CloudApi(http_config(), client),
            _request(),
            stop=stop,
            backoff=BackoffPolicy(base_seconds=1, max_seconds=30),
        )
    assert accepted is False


async def test_non_retryable_failure_propagates() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        del request
        return httpx.Response(
            401,
            json=Factory.error_body(
                code=ErrorCode.INVALID_TOKEN.value, retryable=False
            ),
        )

    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
        with pytest.raises(ApiRequestError) as caught:
            await register_until_accepted(
                CloudApi(http_config(), client),
                _request(),
                stop=StopSignal(),
                backoff=BackoffPolicy(),
            )
    assert caught.value.code is ErrorCode.INVALID_TOKEN
