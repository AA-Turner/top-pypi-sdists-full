import asyncio
import json

import httpx

from elementary_runtime.coordinator.api import CloudApi
from elementary_runtime.coordinator.errors import ApiRequestError
from elementary_runtime.coordinator.orchestrator.loops.result_submission import (
    ResultSubmissionLoop,
)
from elementary_runtime.coordinator.orchestrator.outbox import ResultOutbox
from elementary_runtime.coordinator.orchestrator.tracker import LeaseState, TaskTracker
from elementary_runtime.protocol.enums import ErrorCode, ExceptionOperation
from elementary_runtime.protocol.http import Headers, Paths
from elementary_runtime.protocol.tasks.run_sql import RunSqlResult

from ...factory import Factory
from .._support import (
    RecordingTelemetry,
    http_config,
    orchestrator_config,
    run_sql_result,
    run_sql_task,
)


def _loop(
    client: httpx.AsyncClient,
    outbox: ResultOutbox,
    tracker: TaskTracker,
    telemetry: RecordingTelemetry | None = None,
) -> ResultSubmissionLoop:
    config = orchestrator_config()
    return ResultSubmissionLoop(
        api=CloudApi(http_config(), client),
        outbox=outbox,
        tracker=tracker,
        batch_size=config.result_batch_size,
        backoff=config.backoff,
        telemetry=RecordingTelemetry() if telemetry is None else telemetry,
    )


async def test_retries_a_retryable_submit_then_releases_the_task() -> None:
    task = run_sql_task()
    outbox = ResultOutbox()
    tracker = TaskTracker()
    tracker.track(task)
    outbox.put(run_sql_result(task))
    calls = {"count": 0}

    def handler(request: httpx.Request) -> httpx.Response:
        assert request.url.path.endswith(Paths.SUBMIT_RESULTS)
        calls["count"] += 1
        if calls["count"] == 1:
            return httpx.Response(
                503,
                headers={Headers.RETRY_AFTER: "0"},
                json=Factory.error_body(retryable=True),
            )
        return httpx.Response(200, json=Factory.submit_response())

    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
        running = asyncio.create_task(_loop(client, outbox, tracker).run())
        for _ in range(50):
            if calls["count"] >= 2 and len(outbox) == 0:
                break
            await asyncio.sleep(0.01)
        running.cancel()
        await asyncio.gather(running, return_exceptions=True)
    assert calls["count"] == 2
    assert len(outbox) == 0
    assert len(tracker) == 0


async def test_transport_error_resubmits_the_same_batch() -> None:
    task = run_sql_task()
    outbox = ResultOutbox()
    tracker = TaskTracker()
    tracker.track(task)
    outbox.put(run_sql_result(task))
    calls = {"count": 0}

    def handler(request: httpx.Request) -> httpx.Response:
        assert request.url.path.endswith(Paths.SUBMIT_RESULTS)
        calls["count"] += 1
        if calls["count"] == 1:
            raise httpx.ConnectError("connect failed")
        return httpx.Response(200, json=Factory.submit_response())

    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
        running = asyncio.create_task(_loop(client, outbox, tracker).run())
        for _ in range(50):
            if calls["count"] >= 2 and len(outbox) == 0:
                break
            await asyncio.sleep(0.01)
        running.cancel()
        await asyncio.gather(running, return_exceptions=True)
    assert calls["count"] == 2
    assert len(outbox) == 0
    assert len(tracker) == 0


async def test_unacknowledged_result_stays_until_a_later_response() -> None:
    task = run_sql_task()
    outbox = ResultOutbox()
    tracker = TaskTracker()
    tracker.track(task)
    outbox.put(run_sql_result(task))
    calls = {"count": 0}

    def handler(request: httpx.Request) -> httpx.Response:
        assert request.url.path.endswith(Paths.SUBMIT_RESULTS)
        calls["count"] += 1
        if calls["count"] == 1:
            return httpx.Response(200, json={"results": []})
        return httpx.Response(200, json=Factory.submit_response())

    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
        running = asyncio.create_task(_loop(client, outbox, tracker).run())
        for _ in range(50):
            if calls["count"] >= 2 and len(outbox) == 0:
                break
            await asyncio.sleep(0.01)
        running.cancel()
        await asyncio.gather(running, return_exceptions=True)
    assert calls["count"] == 2
    assert len(outbox) == 0
    assert len(tracker) == 0


async def test_non_retryable_error_drops_the_named_task() -> None:
    task = run_sql_task()
    outbox = ResultOutbox()
    tracker = TaskTracker()
    tracker.track(task)
    outbox.put(RunSqlResult.model_validate(Factory.run_sql_result()))
    telemetry = RecordingTelemetry()

    def handler(request: httpx.Request) -> httpx.Response:
        del request
        return httpx.Response(
            422,
            json=Factory.error_body(
                code=ErrorCode.INVALID_RESULT.value,
                retryable=False,
                details={"task_ids": [Factory.TASK_ID]},
            ),
        )

    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
        running = asyncio.create_task(_loop(client, outbox, tracker, telemetry).run())
        for _ in range(50):
            if len(outbox) == 0:
                break
            await asyncio.sleep(0.01)
        running.cancel()
        await asyncio.gather(running, return_exceptions=True)
    assert len(outbox) == 0
    assert len(tracker) == 0
    assert telemetry.exceptions == [
        (ApiRequestError, ExceptionOperation.SUBMIT_RESULTS, None, False)
    ]


async def test_non_retryable_error_drops_only_the_named_tasks() -> None:
    kept = run_sql_task(task_id="task-kept", delivery_id="delivery-kept")
    first = run_sql_task()
    second = run_sql_task(task_id="task-2", delivery_id="delivery-2")
    outbox = ResultOutbox()
    tracker = TaskTracker()
    for task in (kept, first, second):
        tracker.track(task)
        outbox.put(run_sql_result(task))
    telemetry = RecordingTelemetry()
    submitted: list[list[str]] = []

    def handler(request: httpx.Request) -> httpx.Response:
        body = json.loads(request.content)
        submitted.append([item["task_id"] for item in body["results"]])
        if len(submitted) == 1:
            return httpx.Response(
                422,
                json=Factory.error_body(
                    code=ErrorCode.INVALID_RESULT.value,
                    retryable=False,
                    details={
                        "task_ids": [Factory.TASK_ID, "task-2", "task-missing"],
                    },
                ),
            )
        return httpx.Response(
            200,
            json={"results": [{"task_id": "task-kept", "status": "accepted"}]},
        )

    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
        running = asyncio.create_task(_loop(client, outbox, tracker, telemetry).run())
        for _ in range(50):
            if len(submitted) >= 2 and len(outbox) == 0:
                break
            await asyncio.sleep(0.01)
        running.cancel()
        await asyncio.gather(running, return_exceptions=True)
    assert submitted == [
        ["task-kept", Factory.TASK_ID, "task-2"],
        ["task-kept"],
    ]
    assert len(outbox) == 0
    assert len(tracker) == 0
    assert telemetry.exceptions == [
        (ApiRequestError, ExceptionOperation.SUBMIT_RESULTS, None, False),
        (ApiRequestError, ExceptionOperation.SUBMIT_RESULTS, None, False),
    ]


async def test_revoked_result_is_dropped_without_a_submit() -> None:
    task = run_sql_task()
    outbox = ResultOutbox()
    tracker = TaskTracker()
    tracker.track(task)
    tracked = tracker.get(task.task_id)
    assert tracked is not None
    tracked.state = LeaseState.REVOKED
    outbox.put(run_sql_result(task))
    calls = {"count": 0}

    def handler(request: httpx.Request) -> httpx.Response:
        del request
        calls["count"] += 1
        return httpx.Response(200, json=Factory.submit_response())

    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
        running = asyncio.create_task(_loop(client, outbox, tracker).run())
        for _ in range(50):
            if len(outbox) == 0:
                break
            await asyncio.sleep(0.01)
        running.cancel()
        await asyncio.gather(running, return_exceptions=True)
    assert calls["count"] == 0
    assert len(tracker) == 0
