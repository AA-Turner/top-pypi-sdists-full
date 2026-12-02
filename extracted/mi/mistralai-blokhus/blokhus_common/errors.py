from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field

from blokhus_common.models import GuestErrorReason, SandboxFailureReason, SandboxPhase
from blokhus_common.wire import LegacyName, WireModel


class SandboxNotFound(WireModel):
    model_config = ConfigDict(
        frozen=True, json_schema_serialization_defaults_required=True
    )
    code: Literal["sandbox_not_found"] = "sandbox_not_found"
    sandbox_id: Annotated[str, LegacyName("sandboxId")] = ""


class SidecarStartFailed(WireModel):
    """A sidecar VM or its service could not start."""

    model_config = ConfigDict(
        frozen=True, json_schema_serialization_defaults_required=True
    )
    code: Literal["sidecar_start_failed"] = "sidecar_start_failed"
    sandbox_id: Annotated[str, LegacyName("sandboxId")]
    sidecar: str
    message: str


class SandboxStartFailure(WireModel):
    model_config = ConfigDict(frozen=True)
    sandbox_id: str
    failure_reason: SandboxFailureReason
    message: str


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
    request_id: str | None = Field(default=None, exclude_if=lambda value: value is None)
    failures: list[SandboxStartFailure] | None = Field(
        default=None, exclude_if=lambda value: value is None
    )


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
