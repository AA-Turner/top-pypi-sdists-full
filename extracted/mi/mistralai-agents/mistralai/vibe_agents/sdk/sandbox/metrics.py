"""Report MistralSandbox creates and command executions to an observer.

A worker supplies one that records runtime metrics. In-process runs keep the default, which records nothing.
Workflow code reports through `SandboxMetrics`; Koyeb activities report through the process-wide
`KoyebSandboxMetrics`, which a worker sets with `set_koyeb_sandbox_metrics`.
"""

import asyncio
from typing import Literal, Protocol

from temporalio.exceptions import CancelledError

from mistralai.vibe.harness.runtime.sandbox import SandboxReplacementReason
from mistralai.vibe_agents.sdk.sandbox.refusal import (
    KOYEB_SANDBOX_DEPLOYMENT_FAILED_ERROR_TYPE,
    MISTRAL_SANDBOX_ACCESS_DENIED_ERROR_TYPE,
    MISTRAL_SANDBOX_QUOTA_EXCEEDED_ERROR_TYPE,
    SANDBOX_CREATE_REFUSED_ERROR_TYPE,
    cause_chain,
    sandbox_create_refusal_error,
)

SandboxKind = Literal["mistral", "blokhus"]
SandboxCreateSource = Literal[
    "fresh",
    "pool",
    "service_pool_warm",
    "service_pool_cold",
    "checkpoint",
    "checkpoint_tag",
    "checkpoint_tag_fallback",
    "unknown",
]
"""``pool``: the pre-provisioned sandbox was claimed. ``service_pool_warm``/``service_pool_cold``: a service pool
claim got a waiting sandbox or created one. ``checkpoint``: the sandbox was created from its Session's checkpoint.
``checkpoint_tag``: from the sandbox's checkpoint tag. ``checkpoint_tag_fallback``: the tag could not be used, so
the sandbox started empty. ``unknown``: the create failed before that was known."""
SandboxCreateOutcome = Literal["success", "failure"]
SandboxCreateReason = Literal["none", "access_denied", "quota_exceeded", "deployment_failed", "refused", "other"]
SandboxExecOutcome = Literal["success", "nonzero_exit", "error"]
"""``error``: the command produced no exit code, e.g. the execution failed."""
SandboxProvisioningOutcome = Literal["ready", "failed_retryable", "failed"]
"""``failed_retryable``: a later sandbox operation may provision it. ``failed``: one will fail the same way."""
SandboxProvisioningStage = Literal["none", "create", "proxy", "setup", "hooks", "workspace", "skills", "timeout"]
"""The stage a failed provisioning run stopped at; ``none`` for a ready one."""

KoyebSandboxPath = Literal["workflow"]
KoyebReadinessOutcome = Literal["ready", "exhausted"]
KoyebProbeKind = Literal["basic", "docker"]
KoyebCreateOutcome = Literal["success", "failure"]
KoyebCreatePhase = Literal[
    "none",
    "sdk_create",
    "gateway_check",
    "wait_ready",
    "wait_ready_timeout",
    "wait_ready_error",
    "readiness_probe",
    "workspace",
    "docker_daemon_start",
    "docker_probe",
    "setup_script",
]
"""The phase a failed create stopped at; ``none`` for a successful one."""
KoyebPhaseOutcome = Literal["completed", "failed"]
KoyebExecOutcome = Literal["success", "expired", "transient", "timeout", "error"]
KoyebExitCodeClass = Literal["zero", "nonzero", "na"]
KoyebDeleteOutcome = Literal["success", "already_deleted", "failed"]
KoyebApiOperation = Literal["resolve_sandbox", "exec", "read_file", "write_files", "extend_ttl"]
KoyebApiErrorKind = Literal["not_found", "server_5xx", "client_4xx"]
UNSPECIFIED_KOYEB_EXEC_OPERATION = "unspecified"

_REFUSAL_REASONS: dict[str, SandboxCreateReason] = {
    MISTRAL_SANDBOX_ACCESS_DENIED_ERROR_TYPE: "access_denied",
    MISTRAL_SANDBOX_QUOTA_EXCEEDED_ERROR_TYPE: "quota_exceeded",
    KOYEB_SANDBOX_DEPLOYMENT_FAILED_ERROR_TYPE: "deployment_failed",
    SANDBOX_CREATE_REFUSED_ERROR_TYPE: "refused",
}


class SandboxMetrics(Protocol):
    """Observe sandbox creates and executions. An implementation never raises."""

    def record_sandbox_create(
        self,
        *,
        sandbox: SandboxKind,
        source: SandboxCreateSource,
        outcome: SandboxCreateOutcome,
        reason: SandboxCreateReason,
        replacement: bool,
        duration_seconds: float,
    ) -> None: ...

    def record_sandbox_exec(
        self, *, sandbox: SandboxKind, outcome: SandboxExecOutcome, duration_seconds: float
    ) -> None: ...


class _NoopSandboxMetrics:
    def record_sandbox_create(
        self,
        *,
        sandbox: SandboxKind,
        source: SandboxCreateSource,
        outcome: SandboxCreateOutcome,
        reason: SandboxCreateReason,
        replacement: bool,
        duration_seconds: float,
    ) -> None:
        pass

    def record_sandbox_exec(
        self, *, sandbox: SandboxKind, outcome: SandboxExecOutcome, duration_seconds: float
    ) -> None:
        pass


NOOP_SANDBOX_METRICS: SandboxMetrics = _NoopSandboxMetrics()


class KoyebSandboxMetrics(Protocol):
    """Observe Koyeb sandbox provider calls from activity code, once per attempt. An implementation never raises."""

    def record_readiness(
        self, *, outcome: KoyebReadinessOutcome, probe_kind: KoyebProbeKind, duration_seconds: float
    ) -> None: ...

    def record_create(
        self,
        *,
        path: KoyebSandboxPath,
        outcome: KoyebCreateOutcome,
        failure_phase: KoyebCreatePhase,
        region: str,
        duration_seconds: float,
    ) -> None: ...

    def record_create_phase(
        self, *, phase: KoyebCreatePhase, outcome: KoyebPhaseOutcome, duration_seconds: float
    ) -> None: ...

    def record_exec(
        self, *, operation: str, outcome: KoyebExecOutcome, exit_code_class: KoyebExitCodeClass, duration_seconds: float
    ) -> None: ...

    def record_exec_remote_duration(self, *, operation: str, duration_seconds: float) -> None: ...

    def record_delete(
        self, *, path: KoyebSandboxPath, outcome: KoyebDeleteOutcome, duration_seconds: float
    ) -> None: ...

    def record_api_error(self, *, operation: KoyebApiOperation, error_kind: KoyebApiErrorKind) -> None: ...


class _NoopKoyebSandboxMetrics:
    def record_readiness(
        self, *, outcome: KoyebReadinessOutcome, probe_kind: KoyebProbeKind, duration_seconds: float
    ) -> None:
        pass

    def record_create(
        self,
        *,
        path: KoyebSandboxPath,
        outcome: KoyebCreateOutcome,
        failure_phase: KoyebCreatePhase,
        region: str,
        duration_seconds: float,
    ) -> None:
        pass

    def record_create_phase(
        self, *, phase: KoyebCreatePhase, outcome: KoyebPhaseOutcome, duration_seconds: float
    ) -> None:
        pass

    def record_exec(
        self, *, operation: str, outcome: KoyebExecOutcome, exit_code_class: KoyebExitCodeClass, duration_seconds: float
    ) -> None:
        pass

    def record_exec_remote_duration(self, *, operation: str, duration_seconds: float) -> None:
        pass

    def record_delete(self, *, path: KoyebSandboxPath, outcome: KoyebDeleteOutcome, duration_seconds: float) -> None:
        pass

    def record_api_error(self, *, operation: KoyebApiOperation, error_kind: KoyebApiErrorKind) -> None:
        pass


NOOP_KOYEB_SANDBOX_METRICS: KoyebSandboxMetrics = _NoopKoyebSandboxMetrics()
_koyeb_sandbox_metrics: KoyebSandboxMetrics = NOOP_KOYEB_SANDBOX_METRICS


def set_koyeb_sandbox_metrics(metrics: KoyebSandboxMetrics) -> None:
    """Report every Koyeb activity this process runs to `metrics`."""

    global _koyeb_sandbox_metrics
    _koyeb_sandbox_metrics = metrics


def koyeb_sandbox_metrics() -> KoyebSandboxMetrics:
    return _koyeb_sandbox_metrics


def sandbox_create_failure_reason(error: BaseException) -> SandboxCreateReason:
    """Classify a failed create by its refusal type, unwrapping Activity errors."""

    refused = sandbox_create_refusal_error(error)
    if refused is None or refused.type is None:
        return "other"
    return _REFUSAL_REASONS[refused.type]


def is_cancellation(error: BaseException) -> bool:
    """Whether `error` is a cancellation, possibly wrapped in an Activity error."""

    return any(isinstance(cause, asyncio.CancelledError | CancelledError) for cause in cause_chain(error))


__all__ = [
    "NOOP_KOYEB_SANDBOX_METRICS",
    "NOOP_SANDBOX_METRICS",
    "UNSPECIFIED_KOYEB_EXEC_OPERATION",
    "KoyebApiErrorKind",
    "KoyebApiOperation",
    "KoyebCreateOutcome",
    "KoyebCreatePhase",
    "KoyebDeleteOutcome",
    "KoyebExecOutcome",
    "KoyebExitCodeClass",
    "KoyebPhaseOutcome",
    "KoyebProbeKind",
    "KoyebReadinessOutcome",
    "KoyebSandboxMetrics",
    "KoyebSandboxPath",
    "SandboxCreateOutcome",
    "SandboxCreateReason",
    "SandboxCreateSource",
    "SandboxExecOutcome",
    "SandboxKind",
    "SandboxMetrics",
    "SandboxReplacementReason",
    "is_cancellation",
    "koyeb_sandbox_metrics",
    "sandbox_create_failure_reason",
    "set_koyeb_sandbox_metrics",
]
