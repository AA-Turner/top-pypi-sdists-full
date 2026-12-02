from typing import Annotated, Literal
from uuid import UUID

from pydantic import Base64Bytes, BaseModel, ConfigDict, Field

from blokhus_common.models import GuestErrorReason
from blokhus_common.wire import LegacyName, WireModel

COMMAND_HEARTBEAT_SECONDS = 15.0
# The guest runs a sidecar's service as the command with this ID, so live
# output and exit status use the command APIs. Mirrors the guest protocol crate.
SERVICE_COMMAND_ID = "c0c72a05-fc26-573b-b8ce-f4a876a19a73"


class CommandSpec(WireModel):
    model_config = ConfigDict(extra="forbid", frozen=True)
    cmd: str
    timeout_ms: Annotated[int | None, LegacyName("timeoutMs")] = Field(
        default=None, gt=0, le=(1 << 53) - 1
    )
    cwd: str | None = None
    env: dict[str, str] = Field(default_factory=dict)
    user: str | None = Field(
        default=None, min_length=1, exclude_if=lambda value: value is None
    )


class CommandAccepted(BaseModel):
    model_config = ConfigDict(json_schema_serialization_defaults_required=True)
    state: Literal["accepted"] = "accepted"


class CommandRunning(BaseModel):
    model_config = ConfigDict(json_schema_serialization_defaults_required=True)
    state: Literal["running"] = "running"
    pid: int


class CommandCompleted(BaseModel):
    model_config = ConfigDict(json_schema_serialization_defaults_required=True)
    state: Literal["completed"] = "completed"
    pid: int | None
    exit_code: int
    duration_ms: int
    oom_killed: bool = Field(
        default=False,
        description="The kernel's OOM killer killed the command's own process. "
        "A kill of a process that the command started might not be reported.",
    )


class CommandFailed(BaseModel):
    model_config = ConfigDict(json_schema_serialization_defaults_required=True)
    state: Literal["failed"] = "failed"
    pid: int | None
    code: str
    message: str
    http_status: int = Field(ge=400, le=599)
    reason: GuestErrorReason | None = None


CommandStatus = Annotated[
    CommandAccepted | CommandRunning | CommandCompleted | CommandFailed,
    Field(discriminator="state"),
]


class CommandOutput(BaseModel):
    model_config = ConfigDict(json_schema_serialization_defaults_required=True)
    state: Literal["output"] = "output"
    stream: Literal["stdout", "stderr"]
    offset: int = Field(ge=0)
    data: Base64Bytes
    truncated: bool


CommandEvent = Annotated[
    CommandAccepted | CommandRunning | CommandCompleted | CommandFailed | CommandOutput,
    Field(discriminator="state"),
]


class CommandResult(BaseModel):
    """Command status and output read from byte offsets."""

    command_id: UUID = Field(
        description="Use with `sandbox_command_output` or `sandbox_command_cancel`."
    )
    status: CommandStatus
    stdout: str
    stderr: str
    stdout_offset: int = Field(
        description="The byte offset after `stdout`. Use it to read more output."
    )
    stderr_offset: int = Field(
        description="The byte offset after `stderr`. Use it to read more output."
    )
    more_output: bool = Field(
        description="The output reached `max_output_bytes`. Read more from the offsets."
    )
    output_dropped: bool = Field(
        description="The sandbox discarded output that the command wrote too fast."
    )
