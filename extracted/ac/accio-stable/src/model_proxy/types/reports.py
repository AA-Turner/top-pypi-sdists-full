"""Deeply immutable facts for callers; no business Turn decisions."""

from dataclasses import dataclass, field

from model_proxy.types.protocol import LLMCallProtocol


@dataclass(frozen=True)
class ExceptionDiagnostic:
    component: str
    operation: str
    exception_type: str
    exception_message: str = field(repr=False)
    traceback: str = field(repr=False)


@dataclass(frozen=True)
class ErrorReport:
    source: str
    code: str
    message: str
    status: int
    phase: str | None = None
    diagnostics: ExceptionDiagnostic | None = field(default=None, repr=False)

    def summary(self) -> dict:
        """Keep audit/telemetry metadata separate from private exception diagnostics."""
        return {key: value for key, value in vars(self).items() if key != "diagnostics"}


@dataclass(frozen=True)
class UsageReport:
    prompt_tokens: int | None = None
    completion_tokens: int | None = None
    total_tokens: int | None = None
    complete: bool = False


@dataclass(frozen=True)
class AttemptReport:
    """Terminal facts frozen before a retry resets the request-level accumulator."""

    attempt: int
    outcome: str
    upstream_complete: bool
    finish_reasons: tuple[tuple[int, str], ...]
    errors: tuple[ErrorReport, ...]


@dataclass(frozen=True)
class RequestReport:  # pylint: disable=too-many-instance-attributes
    request_id: str
    step: int | None
    protocol: LLMCallProtocol | str
    streaming: bool
    outcome: str
    cleanup: str
    upstream_status: int | None
    upstream_request_id: str | None
    upstream_complete: bool
    finish_reasons: tuple[tuple[int, str], ...]
    usage: UsageReport
    errors: tuple[ErrorReport, ...]
    cleanup_errors: tuple[ErrorReport, ...]
    upstream_attempts: int = 0
    upstream_attempt_errors: tuple[ErrorReport, ...] = ()
    attempt_reports: tuple[AttemptReport, ...] = ()
    # Delivery has started, so the proxy cannot replay this attempt.
    sse_interrupted: bool = False


@dataclass(frozen=True)
class TurnScopeReport:
    scope_id: str
    turn_id: str
    admission_open: bool
    admitted: int
    inflight: int
    rejections: tuple[tuple[str, int], ...]
    requests: tuple[RequestReport, ...]
    drained: bool
