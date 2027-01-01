from dataclasses import dataclass, field
from typing import Self

from elementary_runtime.config.runtime import RuntimeConfig
from elementary_runtime.config.sections import LimitsConfig
from elementary_runtime.coordinator.backoff import BackoffPolicy
from elementary_runtime.protocol.enums import TaskType
from elementary_runtime.protocol.limits import MAX_RESULTS_PER_BATCH
from elementary_runtime.protocol.tasks.registry import TASK_MODELS

SUPPORTED_TASK_TYPES = tuple(TASK_MODELS)

DEFAULT_DRAIN_TIMEOUT_SECONDS = 30.0
DEFAULT_CONNECTION_CHECK_TIMEOUT_SECONDS = 30.0
DEFAULT_MAX_TASK_ATTEMPTS = 3
DEFAULT_STATUS_LOG_INTERVAL_SECONDS = 60.0


@dataclass(frozen=True)
class OrchestratorConfig:
    max_concurrent_tasks: int
    heartbeat_interval_seconds: float
    limits: LimitsConfig
    supported_task_types: tuple[TaskType, ...] = SUPPORTED_TASK_TYPES
    drain_timeout_seconds: float = DEFAULT_DRAIN_TIMEOUT_SECONDS
    connection_check_timeout_seconds: float = DEFAULT_CONNECTION_CHECK_TIMEOUT_SECONDS
    backoff: BackoffPolicy = field(default_factory=BackoffPolicy)
    result_batch_size: int = MAX_RESULTS_PER_BATCH
    max_task_attempts: int = DEFAULT_MAX_TASK_ATTEMPTS
    status_log_interval_seconds: float = DEFAULT_STATUS_LOG_INTERVAL_SECONDS

    @classmethod
    def from_runtime_config(cls, config: RuntimeConfig) -> Self:
        return cls(
            max_concurrent_tasks=config.concurrency.max_concurrent_tasks,
            heartbeat_interval_seconds=float(
                config.concurrency.heartbeat_interval_seconds
            ),
            limits=config.limits,
        )
