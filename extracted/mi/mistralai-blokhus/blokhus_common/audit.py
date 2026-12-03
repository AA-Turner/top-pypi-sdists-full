import uuid
from enum import StrEnum
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field

type UInt32 = Annotated[int, Field(ge=0, le=4_294_967_295)]
type UInt64 = Annotated[int, Field(ge=0, le=2**64 - 1)]


class AuditKind(StrEnum):
    EXEC = "exec"
    COMMAND = "command"
    COMMAND_CANCEL = "command_cancel"
    TERMINAL = "terminal"
    TERMINAL_SCRIPT = "terminal_script"
    PROCESS_SIGNAL = "process_signal"
    PROCESS_INPUT = "process_input"


class AuditEvent(BaseModel):
    """One API call that ran, controlled, or streamed data to something in a VM.

    `command` is redacted before it is stored: secret placeholders, values of
    secret-looking environment variables, URL credentials, and common token
    formats are masked, then it is capped at 16 KiB (`command_bytes` is the
    size the caller sent). Environment values are never stored, only
    `env_keys`. `pid` is the guest process-table id, the same as `pid` in
    `logs/processes`; it is null until the guest reports it. An event without
    `ended_ms` is still running, or the API stopped before it ended.
    """

    model_config = ConfigDict(frozen=True)

    event_id: uuid.UUID
    kind: AuditKind
    assignment_id: str
    pid: UInt32 | None = None
    command_id: str | None = None
    principal: str
    request_id: str
    origin: str
    via: str
    command: str
    command_bytes: UInt64
    cwd: str
    user: str
    env_keys: list[str]
    started_ms: int
    ended_ms: int | None = None
    outcome: str
    exit_code: int | None = None
    bytes_in: UInt64 = 0
    bytes_out: UInt64 = 0


class AuditPage(BaseModel):
    events: list[AuditEvent]
    next_cursor: str | None
