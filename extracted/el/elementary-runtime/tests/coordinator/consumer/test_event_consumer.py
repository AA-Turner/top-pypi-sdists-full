import asyncio

import httpx
import pytest

from elementary_runtime.config.sections import CloudConfig
from elementary_runtime.coordinator.consumer.event_consumer import (
    SSE_ACCEPT,
    TaskEventsConsumer,
)
from elementary_runtime.coordinator.errors import ApiTransportError, StreamRequestError
from elementary_runtime.coordinator.http import HttpConfig
from elementary_runtime.protocol.enums import ErrorCode, StreamEventType
from elementary_runtime.protocol.http import Headers, Paths
from elementary_runtime.protocol.tasks.stream import StreamEndEvent, TaskEvent

from ..factory import Factory


def _build_cloud_config(api_url: str = Factory.API_URL) -> CloudConfig:
    return CloudConfig.model_validate({"token": Factory.TOKEN, "api_url": api_url})


def _build_http_config(api_url: str = Factory.API_URL) -> HttpConfig:
    return HttpConfig.from_cloud_config(
        _build_cloud_config(api_url), Factory.INSTANCE_ID
    )


async def test_consume_sends_sse_headers_and_query() -> None:
    captured: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        captured.append(request)
        return httpx.Response(200, text=Factory.task_event_text())

    transport = httpx.MockTransport(handler)
    async with httpx.AsyncClient(transport=transport) as client:
        consumer = TaskEventsConsumer(_build_http_config(), client=client)
        events = [event async for event in consumer.consume(4)]
    assert len(events) == 1
    assert isinstance(events[0], TaskEvent)
    assert events[0].event is StreamEventType.TASK
    assert len(captured) == 1
    request = captured[0]
    assert request.method == "GET"
    assert request.url.path.endswith(Paths.STREAM_TASKS)
    assert request.url.params["available_slots"] == "4"
    assert request.headers["accept"] == SSE_ACCEPT
    assert request.headers[Headers.INSTANCE_ID] == Factory.INSTANCE_ID
    assert request.headers["authorization"] == f"Bearer {Factory.TOKEN}"
    assert request.headers[Headers.REQUEST_ID]


async def test_consume_generates_request_id_per_call() -> None:
    request_ids: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        request_ids.append(request.headers[Headers.REQUEST_ID])
        return httpx.Response(200, text=Factory.stream_end_text())

    transport = httpx.MockTransport(handler)
    async with httpx.AsyncClient(transport=transport) as client:
        consumer = TaskEventsConsumer(_build_http_config(), client=client)
        async for _event in consumer.consume(1):
            pass
        async for _event in consumer.consume(1):
            pass
    assert len(request_ids) == 2
    assert request_ids[0] != request_ids[1]


async def test_consume_propagates_retry_after_on_429() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            429,
            headers={Headers.RETRY_AFTER: "30"},
            json={
                "error": {
                    "code": "rate_limited",
                    "message": "slow down",
                    "request_id": Factory.REQUEST_ID,
                    "retryable": True,
                    "details": None,
                }
            },
        )

    transport = httpx.MockTransport(handler)
    with pytest.raises(StreamRequestError) as caught:
        async with httpx.AsyncClient(transport=transport) as client:
            consumer = TaskEventsConsumer(_build_http_config(), client=client)
            async for _event in consumer.consume(1):
                pass
    error = caught.value
    assert error.status_code == 429
    assert error.retry_after == "30"
    assert error.code is ErrorCode.RATE_LIMITED
    assert error.request_id == Factory.REQUEST_ID
    assert error.retryable is True
    assert Factory.TOKEN not in str(error)
    assert Factory.TOKEN not in repr(error)


async def test_consume_does_not_leak_sql_from_error_body() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            400,
            json={
                "error": {
                    "code": "invalid_request",
                    "message": Factory.SQL,
                    "request_id": Factory.REQUEST_ID,
                    "retryable": False,
                    "details": None,
                }
            },
        )

    transport = httpx.MockTransport(handler)
    with pytest.raises(StreamRequestError) as caught:
        async with httpx.AsyncClient(transport=transport) as client:
            consumer = TaskEventsConsumer(_build_http_config(), client=client)
            async for _event in consumer.consume(1):
                pass
    assert Factory.SQL not in str(caught.value)
    assert Factory.SQL not in repr(caught.value)
    assert caught.value.request_id == Factory.REQUEST_ID
    assert caught.value.code is ErrorCode.INVALID_REQUEST


async def test_consume_converts_transport_errors() -> None:
    marker = "https://secret.example/private"

    def handler(request: httpx.Request) -> httpx.Response:
        del request
        raise httpx.ConnectError(marker)

    transport = httpx.MockTransport(handler)
    with pytest.raises(ApiTransportError) as caught:
        async with httpx.AsyncClient(transport=transport) as client:
            consumer = TaskEventsConsumer(_build_http_config(), client=client)
            async for _event in consumer.consume(1):
                pass
    assert caught.value.retryable is True
    assert marker not in str(caught.value)
    assert caught.value.__cause__ is None


async def test_consume_delivers_events_before_response_closes() -> None:
    first_event_received = asyncio.Event()

    async def handler(
        reader: asyncio.StreamReader, writer: asyncio.StreamWriter
    ) -> None:
        await reader.readuntil(b"\r\n\r\n")
        writer.write(
            b"HTTP/1.1 200 OK\r\n"
            b"Content-Type: text/event-stream\r\n"
            b"Transfer-Encoding: chunked\r\n\r\n"
        )
        await writer.drain()

        def write_chunk(payload: bytes) -> None:
            writer.write(f"{len(payload):x}\r\n".encode() + payload + b"\r\n")

        write_chunk(Factory.task_event_text().encode())
        await writer.drain()
        await first_event_received.wait()
        write_chunk(Factory.stream_end_text().encode())
        writer.write(b"0\r\n\r\n")
        await writer.drain()
        writer.close()
        await writer.wait_closed()

    server = await asyncio.start_server(handler, "127.0.0.1", 0)
    sockets = server.sockets
    assert sockets is not None
    port = sockets[0].getsockname()[1]
    consumer = TaskEventsConsumer(_build_http_config(f"http://127.0.0.1:{port}"))
    events = consumer.consume(2)
    try:
        first = await asyncio.wait_for(anext(events), timeout=2)
        assert isinstance(first, TaskEvent)
        first_event_received.set()
        second = await asyncio.wait_for(anext(events), timeout=2)
        assert isinstance(second, StreamEndEvent)
    finally:
        first_event_received.set()
        await events.aclose()
        server.close()
        await server.wait_closed()
