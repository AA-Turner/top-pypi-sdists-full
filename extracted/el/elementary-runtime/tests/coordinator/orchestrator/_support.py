import threading
from collections.abc import AsyncIterator

from pydantic import SecretStr

from elementary_runtime.config.runtime import RuntimeConfig
from elementary_runtime.config.sections import LimitsConfig
from elementary_runtime.coordinator.backoff import BackoffPolicy
from elementary_runtime.coordinator.consumer.event_reader import StreamParseFailure
from elementary_runtime.coordinator.http import HttpConfig
from elementary_runtime.coordinator.orchestrator.config import OrchestratorConfig
from elementary_runtime.coordinator.telemetry import TelemetryClient, TelemetrySender
from elementary_runtime.execution.worker.task_worker import TaskWorker
from elementary_runtime.protocol.enums import ExceptionComponent, ExceptionOperation
from elementary_runtime.protocol.tasks.registry import Task, TaskResult
from elementary_runtime.protocol.tasks.run_sql import RunSqlResult, RunSqlTask
from elementary_runtime.protocol.tasks.stream import StreamEvent

from ..factory import Factory


def runtime_config(max_concurrent_tasks: int = 2) -> RuntimeConfig:
    return RuntimeConfig.from_dict(
        {
            "version": 1,
            "cloud": {"token": Factory.TOKEN, "api_url": Factory.API_URL},
            "instance": {"display_name": "runtime-1"},
            "concurrency": {
                "max_concurrent_tasks": max_concurrent_tasks,
                "heartbeat_interval_seconds": 30,
            },
            "connections": [
                {
                    "warehouse_connection_id": Factory.CONNECTION_ID,
                    "type": "snowflake",
                    "account": "ab12345.eu-central-1",
                    "user": "elementary_runtime",
                    "password": "snowflake-password",
                    "role": "ELEMENTARY_RUNTIME",
                    "warehouse": "ELEMENTARY_WH",
                    "database": "ANALYTICS",
                }
            ],
        }
    )


def http_config() -> HttpConfig:
    return HttpConfig(
        api_url=Factory.API_URL,
        token=SecretStr(Factory.TOKEN),
        instance_id=Factory.INSTANCE_ID,
    )


def orchestrator_config(
    *,
    max_concurrent_tasks: int = 1,
    heartbeat_interval_seconds: float = 30,
    drain_timeout_seconds: float = 1,
    max_task_attempts: int = 2,
    backoff: BackoffPolicy | None = None,
) -> OrchestratorConfig:
    return OrchestratorConfig(
        max_concurrent_tasks=max_concurrent_tasks,
        heartbeat_interval_seconds=heartbeat_interval_seconds,
        limits=LimitsConfig(),
        drain_timeout_seconds=drain_timeout_seconds,
        max_task_attempts=max_task_attempts,
        backoff=BackoffPolicy(base_seconds=0, max_seconds=0)
        if backoff is None
        else backoff,
    )


def run_sql_task(**overrides: object) -> RunSqlTask:
    return RunSqlTask.model_validate(Factory.run_sql_task(**overrides))


def run_sql_result(task: RunSqlTask) -> RunSqlResult:
    return RunSqlResult.model_validate(
        Factory.run_sql_result(task_id=task.task_id, delivery_id=task.delivery_id)
    )


class RecordingTelemetry(TelemetrySender):
    def __init__(self) -> None:
        super().__init__(TelemetryClient(http_config()))
        self.exceptions: list[
            tuple[type[BaseException], ExceptionOperation, str | None, bool | None]
        ] = []

    def record_exception(
        self,
        exc: BaseException,
        *,
        component: ExceptionComponent,
        operation: ExceptionOperation,
        error_code: str | None = None,
        retryable: bool | None = None,
    ) -> None:
        self.exceptions.append((type(exc), operation, error_code, retryable))


class RecordingWorker(TaskWorker):
    def __init__(self) -> None:
        self.tasks: list[Task] = []
        self.release = threading.Event()
        self.release.set()
        self.failures: list[BaseException] = []

    def run(self, task: Task) -> TaskResult:
        self.tasks.append(task)
        failure = self.failures.pop(0) if self.failures else None
        self.release.wait()
        if failure is not None:
            raise failure
        assert isinstance(task, RunSqlTask)
        return run_sql_result(task)


class ScriptedStream:
    def __init__(
        self, scripts: list[list[StreamEvent | StreamParseFailure | BaseException]]
    ) -> None:
        self.scripts = scripts
        self.slots: list[int] = []

    def consume(
        self, available_slots: int
    ) -> AsyncIterator[StreamEvent | StreamParseFailure]:
        self.slots.append(available_slots)
        events = self.scripts.pop(0) if self.scripts else []

        async def iterate() -> AsyncIterator[StreamEvent | StreamParseFailure]:
            for event in events:
                if isinstance(event, BaseException):
                    raise event
                yield event

        return iterate()
