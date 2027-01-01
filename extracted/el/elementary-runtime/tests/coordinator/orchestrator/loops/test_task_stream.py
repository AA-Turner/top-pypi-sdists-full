import asyncio
from typing import cast

import pytest

from elementary_runtime.coordinator.consumer.event_consumer import TaskEventsConsumer
from elementary_runtime.coordinator.consumer.event_reader import (
    StreamParseFailure,
    StreamParseReason,
)
from elementary_runtime.coordinator.errors import (
    StreamEventParseError,
    StreamRequestError,
)
from elementary_runtime.coordinator.orchestrator.dispatcher import TaskDispatcher
from elementary_runtime.coordinator.orchestrator.executor import TaskExecutor
from elementary_runtime.coordinator.orchestrator.lifecycle import (
    BackgroundJobs,
    StopSignal,
)
from elementary_runtime.coordinator.orchestrator.loops.task_stream import TaskStreamLoop
from elementary_runtime.coordinator.orchestrator.outbox import ResultOutbox
from elementary_runtime.coordinator.orchestrator.tracker import TaskTracker
from elementary_runtime.coordinator.orchestrator.worker_pool import WorkerPool
from elementary_runtime.protocol.enums import ErrorCode, ExceptionOperation
from elementary_runtime.protocol.tasks.stream import (
    StreamEndEvent,
    StreamErrorEvent,
    TaskEvent,
)

from ...factory import Factory
from .._support import (
    RecordingTelemetry,
    RecordingWorker,
    ScriptedStream,
    orchestrator_config,
    run_sql_task,
)


def _loop(
    stream: ScriptedStream,
    pool: WorkerPool,
    tracker: TaskTracker,
    telemetry: RecordingTelemetry | None = None,
) -> tuple[TaskStreamLoop, BackgroundJobs]:
    stop = StopSignal()
    executions = BackgroundJobs(stop)
    config = orchestrator_config()
    sender = RecordingTelemetry() if telemetry is None else telemetry
    dispatcher = TaskDispatcher(
        supported_task_types=config.supported_task_types,
        tracker=tracker,
        pool=pool,
        executor=TaskExecutor(
            tracker=tracker,
            outbox=ResultOutbox(),
            stop=stop,
            backoff=config.backoff,
            max_attempts=config.max_task_attempts,
            telemetry=sender,
        ),
        background_jobs=executions,
        telemetry=sender,
    )
    loop = TaskStreamLoop(
        consumer=cast(TaskEventsConsumer, stream),
        pool=pool,
        dispatcher=dispatcher,
        backoff=config.backoff,
        telemetry=sender,
    )
    return loop, executions


async def test_reconnects_after_capacity_is_filled() -> None:
    worker = RecordingWorker()
    pool = WorkerPool([worker])
    task = run_sql_task()
    stream = ScriptedStream(
        [
            [
                TaskEvent(event="task", data=task),
                StreamEndEvent(event="stream_end", data={"reason": "capacity_filled"}),
            ],
            [
                StreamEndEvent.model_validate(
                    {"event": "stream_end", "data": {"reason": "max_duration"}}
                )
            ],
        ]
    )
    loop, executions = _loop(stream, pool, TaskTracker())
    running = asyncio.create_task(loop.run())
    for _ in range(50):
        if len(stream.slots) >= 2 and worker.tasks:
            break
        await asyncio.sleep(0.01)
    running.cancel()
    await asyncio.gather(running, return_exceptions=True)
    await executions.wait_all(1)
    assert stream.slots[0] == 1
    assert len(stream.slots) >= 2
    pool.shutdown()


async def test_fatal_stream_error_propagates() -> None:
    pool = WorkerPool([RecordingWorker()])
    stream = ScriptedStream(
        [
            [
                StreamErrorEvent.model_validate(
                    {
                        "event": "error",
                        "data": {
                            "code": ErrorCode.INVALID_TOKEN.value,
                            "message": "nope",
                            "request_id": Factory.REQUEST_ID,
                            "retryable": False,
                            "details": None,
                        },
                    }
                )
            ]
        ]
    )
    loop, _executions = _loop(stream, pool, TaskTracker())
    with pytest.raises(StreamRequestError) as caught:
        await loop.run()
    assert caught.value.code is ErrorCode.INVALID_TOKEN
    pool.shutdown()


async def test_parse_failure_is_reported() -> None:
    pool = WorkerPool([RecordingWorker()])
    telemetry = RecordingTelemetry()
    stream = ScriptedStream(
        [[StreamParseFailure(event="task", reason=StreamParseReason.MALFORMED_JSON)]]
    )
    loop, _executions = _loop(stream, pool, TaskTracker(), telemetry)
    running = asyncio.create_task(loop.run())
    for _ in range(50):
        if telemetry.exceptions:
            break
        await asyncio.sleep(0.01)
    running.cancel()
    await asyncio.gather(running, return_exceptions=True)
    assert telemetry.exceptions == [
        (StreamEventParseError, ExceptionOperation.STREAM_TASKS, None, None)
    ]
    pool.shutdown()
