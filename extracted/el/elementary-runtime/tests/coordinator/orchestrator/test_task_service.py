import asyncio
from collections.abc import Callable
from typing import cast

import httpx

from elementary_runtime.coordinator.api import CloudApi
from elementary_runtime.coordinator.consumer.event_consumer import TaskEventsConsumer
from elementary_runtime.coordinator.orchestrator.config import OrchestratorConfig
from elementary_runtime.coordinator.orchestrator.lifecycle import StopSignal
from elementary_runtime.coordinator.orchestrator.task_service import TaskService
from elementary_runtime.coordinator.orchestrator.worker_pool import WorkerPool
from elementary_runtime.execution.errors import TaskRetryableError
from elementary_runtime.protocol.enums import RuntimeStopReason
from elementary_runtime.protocol.http import Paths
from elementary_runtime.protocol.tasks.stream import TaskEvent

from ..factory import Factory
from ._support import (
    RecordingTelemetry,
    RecordingWorker,
    ScriptedStream,
    http_config,
    orchestrator_config,
    run_sql_task,
)


def _service(
    handler: Callable[[httpx.Request], httpx.Response],
    worker: RecordingWorker,
    *,
    config: OrchestratorConfig | None = None,
) -> tuple[TaskService, StopSignal, WorkerPool, httpx.AsyncClient]:
    client = httpx.AsyncClient(transport=httpx.MockTransport(handler))
    pool = WorkerPool([worker])
    stop = StopSignal()
    service = TaskService(
        config=config or orchestrator_config(),
        api=CloudApi(http_config(), client),
        consumer=cast(
            TaskEventsConsumer,
            ScriptedStream([[TaskEvent(event="task", data=run_sql_task())]]),
        ),
        pool=pool,
        stop=stop,
        telemetry=RecordingTelemetry(),
    )
    return service, stop, pool, client


async def test_serve_submits_the_result() -> None:
    worker = RecordingWorker()
    submitted: list[bytes] = []

    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path.endswith(Paths.SUBMIT_RESULTS):
            submitted.append(request.content)
            return httpx.Response(200, json=Factory.submit_response())
        return httpx.Response(200, json=Factory.heartbeat_response())

    service, stop, pool, client = _service(handler, worker)
    ran = asyncio.create_task(service.serve())
    try:
        for _ in range(50):
            if submitted:
                break
            await asyncio.sleep(0.02)
        assert submitted
        assert Factory.TASK_ID.encode() in submitted[0]
        stop.request_stop()
        reason = await asyncio.wait_for(ran, timeout=2)
    finally:
        if not ran.done():
            ran.cancel()
            await asyncio.gather(ran, return_exceptions=True)
        pool.shutdown()
        await client.aclose()
    assert reason is RuntimeStopReason.GRACEFUL
    assert worker.tasks


async def test_drain_times_out_while_a_task_is_running() -> None:
    worker = RecordingWorker()
    worker.release.clear()

    def handler(request: httpx.Request) -> httpx.Response:
        del request
        return httpx.Response(200, json=Factory.heartbeat_response())

    service, stop, pool, client = _service(
        handler, worker, config=orchestrator_config(drain_timeout_seconds=0.05)
    )
    ran = asyncio.create_task(service.serve())
    try:
        for _ in range(50):
            if worker.tasks:
                break
            await asyncio.sleep(0.02)
        assert worker.tasks
        stop.request_stop()
        reason = await asyncio.wait_for(ran, timeout=2)
    finally:
        worker.release.set()
        if not ran.done():
            ran.cancel()
            await asyncio.gather(ran, return_exceptions=True)
        pool.shutdown()
        await client.aclose()
    assert reason is RuntimeStopReason.DRAIN_TIMEOUT


async def test_retryable_worker_error_is_abandoned() -> None:
    worker = RecordingWorker()
    worker.failures = [TaskRetryableError("temporary"), TaskRetryableError("temporary")]

    def handler(request: httpx.Request) -> httpx.Response:
        del request
        return httpx.Response(200, json=Factory.heartbeat_response())

    service, stop, pool, client = _service(handler, worker)
    ran = asyncio.create_task(service.serve())
    try:
        for _ in range(50):
            if len(worker.tasks) >= 2:
                break
            await asyncio.sleep(0.02)
        assert len(worker.tasks) == 2
        stop.request_stop()
        reason = await asyncio.wait_for(ran, timeout=2)
    finally:
        if not ran.done():
            ran.cancel()
            await asyncio.gather(ran, return_exceptions=True)
        pool.shutdown()
        await client.aclose()
    assert reason is RuntimeStopReason.GRACEFUL


async def test_revoked_task_drops_its_result() -> None:
    worker = RecordingWorker()
    worker.release.clear()
    heartbeats: list[bytes] = []
    submitted: list[bytes] = []

    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path.endswith(Paths.HEARTBEAT_TASKS):
            heartbeats.append(request.content)
            return httpx.Response(200, json=Factory.heartbeat_response("completed"))
        if request.url.path.endswith(Paths.SUBMIT_RESULTS):
            submitted.append(request.content)
        return httpx.Response(200, json=Factory.submit_response())

    service, stop, pool, client = _service(
        handler,
        worker,
        config=orchestrator_config(heartbeat_interval_seconds=0.01),
    )
    ran = asyncio.create_task(service.serve())
    try:
        for _ in range(50):
            if heartbeats and worker.tasks:
                break
            await asyncio.sleep(0.02)
        assert heartbeats
        worker.release.set()
        await asyncio.sleep(0.05)
        assert submitted == []
        stop.request_stop()
        reason = await asyncio.wait_for(ran, timeout=2)
    finally:
        worker.release.set()
        if not ran.done():
            ran.cancel()
            await asyncio.gather(ran, return_exceptions=True)
        pool.shutdown()
        await client.aclose()
    assert reason is RuntimeStopReason.GRACEFUL
    assert submitted == []


async def test_stale_task_is_not_retried() -> None:
    worker = RecordingWorker()
    worker.release.clear()
    worker.failures = [TaskRetryableError("temporary"), TaskRetryableError("temporary")]
    heartbeats: list[bytes] = []

    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path.endswith(Paths.HEARTBEAT_TASKS):
            heartbeats.append(request.content)
            return httpx.Response(200, json=Factory.heartbeat_response("stale"))
        return httpx.Response(200, json=Factory.submit_response())

    service, stop, pool, client = _service(
        handler,
        worker,
        config=orchestrator_config(
            heartbeat_interval_seconds=0.01, max_task_attempts=3
        ),
    )
    ran = asyncio.create_task(service.serve())
    try:
        for _ in range(50):
            if heartbeats and worker.tasks:
                break
            await asyncio.sleep(0.02)
        assert heartbeats
        worker.release.set()
        await asyncio.sleep(0.05)
        assert len(worker.tasks) == 1
        stop.request_stop()
        reason = await asyncio.wait_for(ran, timeout=2)
    finally:
        worker.release.set()
        if not ran.done():
            ran.cancel()
            await asyncio.gather(ran, return_exceptions=True)
        pool.shutdown()
        await client.aclose()
    assert reason is RuntimeStopReason.GRACEFUL
