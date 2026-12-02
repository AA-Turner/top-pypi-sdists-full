"""Stable data contract shared by native coordination and vendor runtimes.

These types describe lifecycle and provenance only.  They grant no tool,
memory, filesystem or network access; the effective-policy and context-export
layers compile those separately for each attempt.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, datetime
from enum import StrEnum
from typing import Any


class ExecutionStatus(StrEnum):
    QUEUED = "queued"
    RUNNING = "running"
    WAITING_APPROVAL = "waiting_approval"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"
    INTERRUPTED = "interrupted"


class ExecutionEventKind(StrEnum):
    STARTED = "started"
    OUTPUT_DELTA = "output_delta"
    MODEL_REROUTED = "model_rerouted"
    TOOL_REQUESTED = "tool_requested"
    APPROVAL_REQUIRED = "approval_required"
    CHECKPOINTED = "checkpointed"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"
    TRANSPORT_LOST = "transport_lost"


class BillingKind(StrEnum):
    SUBSCRIPTION = "subscription"
    API = "api"
    FREE = "free"
    UNKNOWN = "unknown"


class VerificationState(StrEnum):
    PASSED = "passed"
    FAILED = "failed"
    NOT_RUN = "not_run"
    UNKNOWN = "unknown"


@dataclass(frozen=True)
class RuntimeCapabilities:
    backend: str
    version: str = ""
    start: bool = False
    resume: bool = False
    interrupt: bool = False
    approvals: bool = False
    scoped_tools: bool = False
    read_only: bool = True
    editing: bool = False
    billing: BillingKind = BillingKind.UNKNOWN
    sandbox_profile: str = "unavailable"
    evidence: str = ""
    supported_operations: tuple[str, ...] = ()


@dataclass(frozen=True)
class ExecutionProvenance:
    backend: str
    runtime_id: str
    account_ref: str = ""
    model: str = ""
    billing: BillingKind = BillingKind.UNKNOWN
    machine: str = ""
    runtime_version: str = ""
    profile: str = ""
    model_source: str = ""


@dataclass(frozen=True)
class ExecutionUsage:
    """Provider-reported token use for this attempt; never a cash estimate."""

    input_tokens: int
    cached_input_tokens: int
    output_tokens: int
    reasoning_output_tokens: int
    total_tokens: int
    source: str = "provider_reported"


@dataclass(frozen=True)
class ExecutionRequest:
    execution_id: str
    attempt_id: str
    idempotency_key: str
    principal_id: str
    project_id: str
    instruction: str
    context_snapshot_ref: str
    policy_revision: str
    allowed_operations: tuple[str, ...] = ()
    parent_call_id: str = ""
    metadata: dict[str, Any] = field(default_factory=dict)
    # Ephemeral, already-authorized context. The lifecycle store persists only
    # context_snapshot_ref; the immutable payload lives in the snapshot table.
    context_payload: tuple[tuple[str, str, str], ...] = ()


@dataclass(frozen=True)
class ExecutionEvent:
    event_id: str
    execution_id: str
    attempt_id: str
    sequence: int
    kind: ExecutionEventKind
    created_at: str = field(default_factory=lambda: datetime.now(UTC).isoformat())
    payload: dict[str, Any] = field(default_factory=dict)
    reason_code: str = ""


@dataclass(frozen=True)
class ExecutionResult:
    execution_id: str
    attempt_id: str
    status: ExecutionStatus
    provenance: ExecutionProvenance
    output_text: str = ""
    checkpoint_ref: str = ""
    artifact_refs: tuple[str, ...] = ()
    verification: VerificationState = VerificationState.UNKNOWN
    reason_code: str = ""
    provider_cost: float | None = None
    usage: ExecutionUsage | None = None

