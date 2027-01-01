import asyncio

import httpx
import pytest

from elementary_runtime.coordinator.api import CloudApi
from elementary_runtime.coordinator.errors import ApiRequestError, ApiTransportError
from elementary_runtime.coordinator.orchestrator.loops.heartbeat import HeartbeatLoop
from elementary_runtime.coordinator.orchestrator.tracker import LeaseState, TaskTracker
from elementary_runtime.protocol.enums import ErrorCode, ExceptionOperation
from elementary_runtime.protocol.http import Paths

from ...factory import Factory
from .._support import (
    RecordingTelemetry,
    http_config,
    orchestrator_config,
    run_sql_task,
)


async def test_loop_sends_active_tasks_and_applies_the_response() -> None:
    tracker = TaskTracker()
    task = run_sql_task()
    tracker.track(task)
    seen: list[bytes] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request.content)
        assert request.url.path.endswith(Paths.HEARTBEAT_TASKS)
        return httpx.Response(200, json=Factory.heartbeat_response("stale"))

    config = orchestrator_config(heartbeat_interval_seconds=0.01)
    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
        loop = asyncio.create_task(
            HeartbeatLoop(
                api=CloudApi(http_config(), client),
                tracker=tracker,
                interval_seconds=config.heartbeat_interval_seconds,
                backoff=config.backoff,
                telemetry=RecordingTelemetry(),
            ).run()
        )
        for _ in range(50):
            if seen:
                break
            await asyncio.sleep(0.01)
        loop.cancel()
        await asyncio.gather(loop, return_exceptions=True)
    assert seen
    tracked = tracker.get(task.task_id)
    assert tracked is not None
    assert tracked.state is LeaseState.STALE


async def test_transport_error_is_retried_and_reported() -> None:
    tracker = TaskTracker()
    task = run_sql_task()
    tracker.track(task)
    calls = {"count": 0}
    telemetry = RecordingTelemetry()

    def handler(request: httpx.Request) -> httpx.Response:
        del request
        calls["count"] += 1
        if calls["count"] == 1:
            raise httpx.ConnectError("connect failed")
        return httpx.Response(200, json=Factory.heartbeat_response("stale"))

    config = orchestrator_config(heartbeat_interval_seconds=0.01)
    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
        loop = asyncio.create_task(
            HeartbeatLoop(
                api=CloudApi(http_config(), client),
                tracker=tracker,
                interval_seconds=config.heartbeat_interval_seconds,
                backoff=config.backoff,
                telemetry=telemetry,
            ).run()
        )
        for _ in range(50):
            tracked = tracker.get(task.task_id)
            if (
                calls["count"] >= 2
                and tracked is not None
                and tracked.state is LeaseState.STALE
            ):
                break
            await asyncio.sleep(0.01)
        loop.cancel()
        await asyncio.gather(loop, return_exceptions=True)
    assert calls["count"] >= 2
    tracked = tracker.get(task.task_id)
    assert tracked is not None
    assert tracked.state is LeaseState.STALE
    assert telemetry.exceptions == [
        (ApiTransportError, ExceptionOperation.HEARTBEAT, None, None)
    ]


async def test_non_retryable_error_propagates() -> None:
    tracker = TaskTracker()
    tracker.track(run_sql_task())

    def handler(request: httpx.Request) -> httpx.Response:
        del request
        return httpx.Response(
            401,
            json=Factory.error_body(
                code=ErrorCode.INVALID_TOKEN.value, retryable=False
            ),
        )

    config = orchestrator_config(heartbeat_interval_seconds=0.01)
    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
        with pytest.raises(ApiRequestError) as caught:
            await HeartbeatLoop(
                api=CloudApi(http_config(), client),
                tracker=tracker,
                interval_seconds=config.heartbeat_interval_seconds,
                backoff=config.backoff,
                telemetry=RecordingTelemetry(),
            ).run()
    assert caught.value.retryable is False
