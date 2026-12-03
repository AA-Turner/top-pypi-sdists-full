from types import MappingProxyType
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

from blokhus_common.models import (
    FailureCause,
    GuestErrorReason,
    SandboxFailureReason,
    SandboxPhase,
    read_failure_cause,
    read_guest_error_reason,
)
from blokhus_common.wire import WireModel


class SandboxNotFound(WireModel):
    legacy_names = MappingProxyType({"sandbox_id": "sandboxId"})

    model_config = ConfigDict(
        frozen=True, json_schema_serialization_defaults_required=True
    )
    code: Literal["sandbox_not_found"] = "sandbox_not_found"
    sandbox_id: str = ""


class SidecarStartFailed(WireModel):
    """A sidecar VM or its service could not start."""

    legacy_names = MappingProxyType({"sandbox_id": "sandboxId"})

    model_config = ConfigDict(
        frozen=True, json_schema_serialization_defaults_required=True
    )
    code: Literal["sidecar_start_failed"] = "sidecar_start_failed"
    sandbox_id: str
    sidecar: str
    message: str
    reason: Literal["sidecar_service_exited", "sidecar_exec_failed"] | None = Field(
        default=None, exclude_if=lambda value: value is None
    )
    exit_code: int | None = Field(default=None, exclude_if=lambda value: value is None)


def _read_newer_reason(value: str | None) -> SandboxFailureReason | None:
    return None if value is None else SandboxFailureReason.read(value)


class SandboxStartFailure(WireModel):
    model_config = ConfigDict(frozen=True)
    sandbox_id: str
    failure_reason: SandboxFailureReason
    message: str

    _read_failure_reason = field_validator("failure_reason", mode="before")(
        _read_newer_reason
    )


class HeldQueue(BaseModel):
    """Why a `held_queue_full` 429 refused a create: the principal holds `held`
    queued starts in `pool`, over its `cap`, which follows its recent placements."""

    model_config = ConfigDict(frozen=True)
    principal: str
    pool: str
    held: int
    cap: int
    placements_per_minute: float


class ApiError(BaseModel):
    model_config = ConfigDict(
        frozen=True, json_schema_serialization_defaults_required=True
    )
    code: Literal["api_error"] = "api_error"
    status: int = 0
    message: str = ""
    reason: GuestErrorReason | None = Field(
        default=None, exclude_if=lambda value: value is None
    )
    phase: SandboxPhase | None = Field(
        default=None, exclude_if=lambda value: value is None
    )
    failure_reason: SandboxFailureReason | None = Field(
        default=None, exclude_if=lambda value: value is None
    )
    cause: FailureCause | None = Field(
        default=None, exclude_if=lambda value: value is None
    )
    lost_reason: str | None = Field(
        default=None, exclude_if=lambda value: value is None
    )
    restore_checkpoint_id: str | None = Field(
        default=None, exclude_if=lambda value: value is None
    )
    request_id: str | None = Field(default=None, exclude_if=lambda value: value is None)
    failures: list[SandboxStartFailure] | None = Field(
        default=None, exclude_if=lambda value: value is None
    )
    held_queue: HeldQueue | None = Field(
        default=None, exclude_if=lambda value: value is None
    )

    _read_failure_reason = field_validator("failure_reason", mode="before")(
        _read_newer_reason
    )
    _read_reason = field_validator("reason", mode="before")(read_guest_error_reason)
    _read_cause = field_validator("cause", mode="before")(read_failure_cause)


class PauseCommittedThenResumed(BaseModel):
    """The pause committed `snapshot_id`, and a guest call resumed the sandbox from
    it before the pause call returned. A 409, so SDKs that wait for PAUSED fail
    fast; SDKs that know this code treat it as a successful pause.
    """

    model_config = ConfigDict(
        frozen=True, json_schema_serialization_defaults_required=True
    )
    code: Literal["pause_committed_then_resumed"] = "pause_committed_then_resumed"
    status: int = 409
    message: str = ""
    snapshot_id: str


type ErrorBody = Annotated[
    SandboxNotFound | SidecarStartFailed | PauseCommittedThenResumed | ApiError,
    Field(discriminator="code"),
]
