"""Model Proxy error codes and their default HTTP status contract."""

from enum import Enum
from dataclasses import dataclass, field


class ErrorSource(str, Enum):
    PROVIDER = "provider"
    MODEL_PROXY = "model-proxy"


@dataclass(frozen=True)
class UpstreamErrorDetails:
    """Bounded wire evidence, separate from safe execution reports and logs."""

    status: int
    body: bytes = field(repr=False)


class ErrorCode(str, Enum):
    REQUEST_ERROR = "request_error"
    CONFLICT = "conflict"
    MAX_STEPS_EXCEEDED = "max_steps_exceeded"
    CONTEXT_OVERFLOW = "context_overflow"
    SERVICE_UNAVAILABLE = "service_unavailable"
    BACKEND_TIMEOUT = "backend_timeout"
    BACKEND_ERROR = "backend_error"
    GENERATION_PREEMPTED = "generation_preempted"
    PARTIAL_ROLLOUT_STALENESS_EXCEEDED = "partial_rollout_staleness_exceeded"
    TRAJECTORY_VERSION_CHANGED = "trajectory_version_changed"
    CLEANUP_FAILED = "cleanup_failed"

    @property
    def status(self) -> int:
        return _DEFAULT_STATUS[self]


_DEFAULT_STATUS = {
    ErrorCode.REQUEST_ERROR: 400,
    ErrorCode.CONFLICT: 409,
    ErrorCode.MAX_STEPS_EXCEEDED: 429,
    ErrorCode.CONTEXT_OVERFLOW: 413,
    ErrorCode.SERVICE_UNAVAILABLE: 503,
    ErrorCode.BACKEND_TIMEOUT: 504,
    ErrorCode.BACKEND_ERROR: 502,
    ErrorCode.GENERATION_PREEMPTED: 502,
    ErrorCode.PARTIAL_ROLLOUT_STALENESS_EXCEEDED: 502,
    ErrorCode.TRAJECTORY_VERSION_CHANGED: 502,
    ErrorCode.CLEANUP_FAILED: 502,
}
