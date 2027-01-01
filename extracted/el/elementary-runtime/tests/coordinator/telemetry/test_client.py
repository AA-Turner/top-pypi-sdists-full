from typing import Any

import httpx
import pytest

from elementary_runtime.config.sections import CloudConfig
from elementary_runtime.coordinator.errors import TelemetryRequestError
from elementary_runtime.coordinator.http import HttpConfig
from elementary_runtime.coordinator.telemetry.client import TelemetryClient
from elementary_runtime.protocol.enums import ErrorCode
from elementary_runtime.protocol.http import Headers, Paths
from elementary_runtime.protocol.telemetry import RuntimeStartedEvent

from ..factory import Factory


def _build_http_config(api_url: str = Factory.API_URL) -> HttpConfig:
    cloud = CloudConfig.model_validate({"token": Factory.TOKEN, "api_url": api_url})
    return HttpConfig.from_cloud_config(cloud, Factory.INSTANCE_ID)


def _started_event(**overrides: Any) -> RuntimeStartedEvent:
    return RuntimeStartedEvent.model_validate(
        Factory.runtime_started_event(**overrides)
    )


async def test_send_posts_telemetry_headers_and_body() -> None:
    captured: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        captured.append(request)
        return httpx.Response(200, json={"accepted_event_ids": [Factory.EVENT_ID]})

    transport = httpx.MockTransport(handler)
    async with httpx.AsyncClient(transport=transport) as client:
        telemetry = TelemetryClient(_build_http_config(), client=client)
        response = await telemetry.send([_started_event()])
    assert response.accepted_event_ids == [Factory.EVENT_ID]
    assert len(captured) == 1
    request = captured[0]
    assert request.method == "POST"
    assert request.url.path.endswith(Paths.TELEMETRY)
    assert request.headers[Headers.INSTANCE_ID] == Factory.INSTANCE_ID
    assert request.headers["authorization"] == f"Bearer {Factory.TOKEN}"
    assert request.headers[Headers.REQUEST_ID]
    body = request.read()
    assert Factory.EVENT_ID.encode() in body
    assert Factory.TOKEN.encode() not in body


async def test_send_generates_request_id_per_call() -> None:
    request_ids: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        request_ids.append(request.headers[Headers.REQUEST_ID])
        return httpx.Response(200, json={"accepted_event_ids": [Factory.EVENT_ID]})

    transport = httpx.MockTransport(handler)
    async with httpx.AsyncClient(transport=transport) as client:
        telemetry = TelemetryClient(_build_http_config(), client=client)
        await telemetry.send([_started_event()])
        await telemetry.send([_started_event()])
    assert len(request_ids) == 2
    assert request_ids[0] != request_ids[1]


async def test_send_propagates_retry_after_on_429() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            429,
            headers={Headers.RETRY_AFTER: "30"},
            json=Factory.error_response(),
        )

    transport = httpx.MockTransport(handler)
    with pytest.raises(TelemetryRequestError) as caught:
        async with httpx.AsyncClient(transport=transport) as client:
            telemetry = TelemetryClient(_build_http_config(), client=client)
            await telemetry.send([_started_event()])
    error = caught.value
    assert error.status_code == 429
    assert error.retry_after == "30"
    assert error.code is ErrorCode.RATE_LIMITED
    assert error.request_id == Factory.REQUEST_ID
    assert error.retryable is True
    assert Factory.TOKEN not in str(error)
    assert Factory.TOKEN not in repr(error)


async def test_send_marks_422_as_not_retryable() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            422,
            json=Factory.error_response(
                code="invalid_telemetry_event",
                message="invalid event",
                retryable=False,
            ),
        )

    transport = httpx.MockTransport(handler)
    with pytest.raises(TelemetryRequestError) as caught:
        async with httpx.AsyncClient(transport=transport) as client:
            telemetry = TelemetryClient(_build_http_config(), client=client)
            await telemetry.send([_started_event()])
    error = caught.value
    assert error.status_code == 422
    assert error.code is ErrorCode.INVALID_TELEMETRY_EVENT
    assert error.retryable is False


async def test_send_treats_503_without_body_as_retryable() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(503)

    transport = httpx.MockTransport(handler)
    with pytest.raises(TelemetryRequestError) as caught:
        async with httpx.AsyncClient(transport=transport) as client:
            telemetry = TelemetryClient(_build_http_config(), client=client)
            await telemetry.send([_started_event()])
    assert caught.value.status_code == 503
    assert caught.value.retryable is True
    assert caught.value.code is None


async def test_send_does_not_leak_sql_from_error_body() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            400,
            json=Factory.error_response(
                code="invalid_request",
                message=Factory.SQL,
                retryable=False,
            ),
        )

    transport = httpx.MockTransport(handler)
    with pytest.raises(TelemetryRequestError) as caught:
        async with httpx.AsyncClient(transport=transport) as client:
            telemetry = TelemetryClient(_build_http_config(), client=client)
            await telemetry.send([_started_event()])
    assert Factory.SQL not in str(caught.value)
    assert Factory.SQL not in repr(caught.value)
