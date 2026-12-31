"""Serializable background-process values shared by Runtime and host ports."""

import hashlib
from typing import Annotated, Literal, Protocol, Self

from pydantic import Field, JsonValue, ValidationError, model_validator

from ..core import protocol as core_protocol
from .model import RuntimeModel

DEFAULT_BACKGROUND_PROCESS_LIMIT = 8
# Finished records kept after Core delivers their terminal notification.
DELIVERED_PROCESS_RECORD_LIMIT = 8
DEFAULT_PROCESS_OUTPUT_PAGE_BYTES = 16_000
BACKGROUND_PROCESS_CHANGE_WAIT_MS = 30_000

type ProcessStatus = Literal["running", "completed", "failed", "stopped", "orphaned"]
type ProcessDisposalTarget = Literal["running_record", "abandoned_start"]
# Mirrors `sandbox_helpers.processes.protocol.ProcessCommandEnvironment` for shell-backed
# `process.*` starts. `ProcessStartRequest.direct` selects the `direct` environment on the
# wire, so the saved `command_environment` enum keeps its shape for older builds.
type ProcessCommandEnvironment = Literal["unix", "git_bash", "powershell"]
# Mirrors `sandbox_helpers.processes.protocol.ProcessStdio`, which explains the modes.
type ProcessStdio = Literal["terminal", "pipes"]
# Mirror `ProcessEnvBase` and `ProcessOwner` in `sandbox_helpers.processes.protocol`.
type ProcessEnvBase = Literal["inherit", "clean"]
type ProcessOwner = Literal["model", "mcp_host"]


# Omitted while `model`, so saved state stays readable by a Runtime without the field.
def _owner_field() -> ProcessOwner:
    return Field(default="model", exclude_if=lambda owner: owner == "model")


type ProcessControlKey = Literal[
    "ctrl_c",
    "ctrl_d",
    "ctrl_z",
    "esc",
    "tab",
    "enter",
    "backspace",
    "up",
    "down",
    "left",
    "right",
]


class ProcessRecord(RuntimeModel):
    process_id: Annotated[str, Field(min_length=1)]
    command: Annotated[str, Field(min_length=1)]
    status: ProcessStatus
    exit_code: int | None = None
    output_path: None = None
    notification_submitted: bool = False
    # When the Runtime first recorded the process; the process server does not report it.
    # An older Runtime rejects a record that carries it.
    started_at_unix_ms: Annotated[int | None, Field(ge=0)] = Field(
        default=None, exclude_if=lambda value: value is None
    )
    description: Annotated[str | None, Field(min_length=1)] = Field(
        default=None, exclude_if=lambda value: value is None
    )

    @property
    def is_terminal(self) -> bool:
        return self.status != "running"

    @model_validator(mode="after")
    def validate_status(self) -> Self:
        if self.status in {"running", "orphaned", "stopped"} and self.exit_code is not None:
            raise ValueError(f"{self.status} process cannot have an exit code")
        if self.status == "completed" and self.exit_code != 0:
            raise ValueError("completed process must have exit code zero")
        if self.notification_submitted and not self.is_terminal:
            raise ValueError("running process cannot have a submitted terminal notification")
        return self


class _ProcessStartArguments(RuntimeModel):
    command: Annotated[str, Field(min_length=1)]
    description: str | None = None
    cwd: str = ""
    env: dict[str, str] = Field(default_factory=dict)


class ProcessStartRequest(RuntimeModel):
    session_id: Annotated[str, Field(min_length=1)]
    action_id: Annotated[str, Field(min_length=1)]
    call_id: Annotated[str, Field(min_length=1)]
    command: Annotated[str, Field(min_length=1)]
    command_environment: ProcessCommandEnvironment
    cwd: str = ""
    env: dict[str, str] = Field(default_factory=dict)
    # Omitted while `terminal`, so saved state stays readable by a Runtime without this field.
    stdio: ProcessStdio = Field(default="terminal", exclude_if=lambda stdio: stdio == "terminal")
    # Omitted at their defaults, for the same reason.
    env_base: ProcessEnvBase = Field(
        default="inherit", exclude_if=lambda env_base: env_base == "inherit"
    )
    owner: ProcessOwner = _owner_field()
    direct: bool = Field(default=False, exclude_if=lambda direct: not direct)
    limit: Annotated[int, Field(ge=1)] = DEFAULT_BACKGROUND_PROCESS_LIMIT

    @property
    def process_id(self) -> str:
        return background_process_id(self.session_id, self.action_id, self.call_id)


class ProcessStartResult(RuntimeModel):
    process_id: Annotated[str, Field(min_length=1)]
    status: ProcessStatus
    exit_code: int | None = None


class ProcessOutputRequest(RuntimeModel):
    session_id: Annotated[str, Field(min_length=1)]
    process_id: Annotated[str, Field(min_length=1)]
    from_: Literal["start", "end"] = "start"
    cursor: Annotated[int, Field(ge=0)] = 0
    wait_ms: Annotated[int, Field(ge=0)] = 0
    max_bytes: Annotated[int, Field(ge=1)] = DEFAULT_PROCESS_OUTPUT_PAGE_BYTES
    owner: ProcessOwner = _owner_field()
    limit: Annotated[int, Field(ge=1)] = DEFAULT_BACKGROUND_PROCESS_LIMIT


class ProcessOutputResult(RuntimeModel):
    process_id: Annotated[str, Field(min_length=1)]
    status: ProcessStatus
    exit_code: int | None = None
    output: str
    # The page's bytes as written. A process server that predates the field omits it.
    output_base64: str | None = Field(default=None, exclude_if=lambda value: value is None)
    output_start_cursor: Annotated[int, Field(ge=0)]
    next_cursor: Annotated[int, Field(ge=0)]
    bytes_available: Annotated[int, Field(ge=0)]
    has_more: bool
    truncated_before: bool
    # The last stderr of a pipes process, apart from `output`. `None` for a terminal process
    # or when the server no longer keeps it.
    stderr_tail: str | None = None


class ProcessWriteRequest(RuntimeModel):
    session_id: Annotated[str, Field(min_length=1)]
    action_id: Annotated[str, Field(min_length=1)]
    call_id: Annotated[str, Field(min_length=1)]
    process_id: Annotated[str, Field(min_length=1)]
    text: str | None = None
    control: Annotated[list[ProcessControlKey] | None, Field(min_length=1)] = None
    bytes_base64: Annotated[str | None, Field(min_length=1)] = None
    owner: ProcessOwner = _owner_field()
    limit: Annotated[int, Field(ge=1)] = DEFAULT_BACKGROUND_PROCESS_LIMIT

    @model_validator(mode="after")
    def validate_payload(self) -> Self:
        if sum(value is not None for value in (self.text, self.control, self.bytes_base64)) != 1:
            raise ValueError("write requires exactly one payload")
        return self


class ProcessWriteResult(RuntimeModel):
    process_id: Annotated[str, Field(min_length=1)]
    status: Literal["running"] = "running"
    bytes_written: Annotated[int, Field(ge=0)]


class ProcessListRequest(RuntimeModel):
    session_id: Annotated[str, Field(min_length=1)]
    start_intent_process_ids: list[Annotated[str, Field(min_length=1)]] = Field(
        default_factory=list
    )
    # Only this owner's records come back.
    owner: ProcessOwner = _owner_field()
    limit: Annotated[int, Field(ge=1)] = DEFAULT_BACKGROUND_PROCESS_LIMIT


class ProcessListResult(RuntimeModel):
    processes: list[ProcessRecord] = Field(default_factory=list)
    unresolved_start_process_ids: list[Annotated[str, Field(min_length=1)]] = Field(
        default_factory=list
    )


class ProcessStopRequest(RuntimeModel):
    session_id: Annotated[str, Field(min_length=1)]
    action_id: Annotated[str, Field(min_length=1)]
    call_id: Annotated[str, Field(min_length=1)]
    process_id: Annotated[str, Field(min_length=1)]
    owner: ProcessOwner = _owner_field()
    limit: Annotated[int, Field(ge=1)] = DEFAULT_BACKGROUND_PROCESS_LIMIT


class ProcessStopResult(RuntimeModel):
    process_id: Annotated[str, Field(min_length=1)]
    status: Literal["completed", "failed", "stopped", "orphaned"]
    exit_code: int | None = None


class ProcessWaitRequest(RuntimeModel):
    session_id: Annotated[str, Field(min_length=1)]
    after_cursor: Annotated[int, Field(ge=0)] = 0
    wait_ms: Annotated[int, Field(ge=0)] = BACKGROUND_PROCESS_CHANGE_WAIT_MS
    limit: Annotated[int, Field(ge=1)] = DEFAULT_BACKGROUND_PROCESS_LIMIT


class ProcessWaitResult(RuntimeModel):
    change_cursor: Annotated[int, Field(ge=0)]


class ProcessDisposeRequest(RuntimeModel):
    session_id: Annotated[str, Field(min_length=1)]
    targets: dict[Annotated[str, Field(min_length=1)], ProcessDisposalTarget]
    limit: Annotated[int, Field(ge=1)] = DEFAULT_BACKGROUND_PROCESS_LIMIT


class ProcessDisposeResult(RuntimeModel):
    processes: list[ProcessStopResult] = Field(default_factory=list)
    shutdown_confirmed: bool


class AbandonedProcessStart(RuntimeModel):
    request: ProcessStartRequest
    # Kept apart from `request`, which goes to a process server that may reject unknown fields.
    description: Annotated[str | None, Field(min_length=1)] = Field(
        default=None, exclude_if=lambda value: value is None
    )

    @property
    def action_id(self) -> str:
        return self.request.action_id

    @property
    def process_id(self) -> str:
        return self.request.process_id


class ProcessStateUpdate(RuntimeModel):
    records: list[ProcessRecord] = Field(default_factory=list)
    started: list[ProcessRecord] = Field(default_factory=list)
    abandoned_starts: list[AbandonedProcessStart] = Field(default_factory=list)
    resolved_start_action_ids: list[str] = Field(default_factory=list)
    change_cursor: Annotated[int | None, Field(ge=0)] = None


class BackgroundProcessOperationError(RuntimeError):
    """A typed helper or transport failure that portable Runtime code can classify."""

    def __init__(
        self,
        code: str,
        message: str,
        *,
        retryable: bool = False,
        details: dict[str, JsonValue] | None = None,
    ) -> None:
        super().__init__(message)
        self.code = code
        self.message = message
        self.retryable = retryable
        self.details = details or {}


LOST_PROCESS_CODES = frozenset({"unknown_process", "foreign_session", "sandbox_lost"})
"""Gateway failures after which the process server no longer runs the process for this Session."""


def orphan(record: ProcessRecord) -> ProcessRecord:
    """``record`` as the Runtime lost it: still known, but with no way to tell how it ended."""
    return record.model_copy(update={"status": "orphaned", "exit_code": None})


class BackgroundProcessOperationCancelledError(RuntimeError):
    """A host operation was cancelled without cancelling the owning Python task."""


class BackgroundProcessGateway(Protocol):
    """Run Session-scoped process operations behind serializable payloads."""

    async def start(self, request: ProcessStartRequest) -> ProcessStartResult: ...

    async def output(self, request: ProcessOutputRequest) -> ProcessOutputResult: ...

    async def write(self, request: ProcessWriteRequest) -> ProcessWriteResult: ...

    async def list(self, request: ProcessListRequest) -> ProcessListResult: ...

    async def stop(self, request: ProcessStopRequest) -> ProcessStopResult: ...

    async def wait_changes(self, request: ProcessWaitRequest) -> ProcessWaitResult: ...

    async def dispose_session(self, request: ProcessDisposeRequest) -> ProcessDisposeResult: ...


def background_process_id(session_id: str, action_id: str, call_id: str) -> str:
    identity = _stable_identity("process", session_id, action_id, call_id)
    session_tag = hashlib.sha256(session_id.encode()).hexdigest()[:12]
    return f"process-{session_tag}-{identity}"


def validate_process_output_page(
    request: ProcessOutputRequest, result: ProcessOutputResult
) -> None:
    """Raise `invalid_process_server_response` when an output page contradicts its request."""
    if result.process_id != request.process_id:
        raise BackgroundProcessOperationError(
            "invalid_process_server_response",
            "process output returned an unexpected process ID",
        )
    invalid_page = not (result.output_start_cursor <= result.next_cursor <= result.bytes_available)
    if request.from_ == "start":
        page_start = max(request.cursor, result.output_start_cursor)
        invalid_page = invalid_page or not (
            page_start <= result.next_cursor <= page_start + request.max_bytes
        )
        invalid_page = invalid_page or result.has_more != (
            result.next_cursor < result.bytes_available
        )
        invalid_page = invalid_page or (result.has_more and result.next_cursor == page_start)
        invalid_page = invalid_page or result.truncated_before != (
            request.cursor < result.output_start_cursor
        )
    else:
        invalid_page = invalid_page or result.next_cursor != result.bytes_available
        invalid_page = invalid_page or (
            not result.has_more
            and result.bytes_available - result.output_start_cursor > request.max_bytes
        )
        invalid_page = invalid_page or result.truncated_before != (result.output_start_cursor > 0)
    if invalid_page:
        raise BackgroundProcessOperationError(
            "invalid_process_server_response",
            "process output returned contradictory cursor metadata",
        )


def build_process_start_request(
    action: core_protocol.RuntimeBuiltinToolCallAction,
    *,
    session_id: str,
    command_environment: core_protocol.CommandEnvironment,
    limit: int,
) -> ProcessStartRequest:
    arguments = _ProcessStartArguments.model_validate(action.call.arguments)
    return ProcessStartRequest(
        session_id=session_id,
        action_id=action.action_id,
        call_id=action.call_id,
        command=arguments.command,
        command_environment=_process_command_environment(command_environment),
        cwd=arguments.cwd,
        env=arguments.env,
        limit=limit,
    )


def process_start_description(action: core_protocol.RuntimeBuiltinToolCallAction) -> str | None:
    description = _ProcessStartArguments.model_validate(action.call.arguments).description
    return description.strip() or None if description is not None else None


def build_abandoned_process_start(
    action: core_protocol.RuntimeBuiltinToolCallAction,
    *,
    session_id: str,
    command_environment: core_protocol.CommandEnvironment,
    limit: int,
    with_description: bool,
) -> AbandonedProcessStart | None:
    if action.call.name != "process.start":
        return None
    try:
        request = build_process_start_request(
            action,
            session_id=session_id,
            command_environment=command_environment,
            limit=limit,
        )
    except ValidationError:
        return None
    description = process_start_description(action) if with_description else None
    return AbandonedProcessStart(request=request, description=description)


def reconcile_process_records(
    *,
    records: dict[str, ProcessRecord],
    abandoned_starts: dict[str, AbandonedProcessStart],
    observed: list[ProcessRecord],
    resolve_missing_starts: bool,
    unresolved_start_process_ids: set[str] | None = None,
    non_quiescent_action_ids: frozenset[str] = frozenset(),
) -> ProcessStateUpdate:
    unresolved_starts = unresolved_start_process_ids or set()
    observed_by_id: dict[str, ProcessRecord] = {}
    for record in observed:
        if record.process_id in observed_by_id:
            raise BackgroundProcessOperationError(
                "invalid_process_server_response",
                "process list returned a duplicate process ID",
            )
        observed_by_id[record.process_id] = record.model_copy(
            update={"notification_submitted": False},
            deep=True,
        )

    updates: list[ProcessRecord] = []
    resolved: list[str] = []
    for current in records.values():
        server_record = observed_by_id.get(current.process_id)
        if current.is_terminal:
            continue
        if server_record is None:
            updates.append(orphan(current))
            continue
        _validate_matching_record(current.command, server_record)
        fields_the_server_never_reports = {"started_at_unix_ms", "description"}
        if server_record.model_dump(exclude=fields_the_server_never_reports) != current.model_dump(
            exclude=fields_the_server_never_reports
        ):
            updates.append(server_record)

    for action_id, abandoned in abandoned_starts.items():
        server_record = observed_by_id.get(abandoned.process_id)
        if server_record is None:
            if (
                resolve_missing_starts
                and abandoned.process_id not in unresolved_starts
                and action_id not in non_quiescent_action_ids
            ):
                resolved.append(action_id)
            continue
        _validate_matching_record(abandoned.request.command, server_record)
        if server_record.process_id not in records:
            updates.append(server_record.model_copy(update={"description": abandoned.description}))
        resolved.append(action_id)

    return ProcessStateUpdate(
        records=updates,
        resolved_start_action_ids=resolved,
    )


def apply_process_state_update(
    records: dict[str, ProcessRecord],
    abandoned_starts: dict[str, AbandonedProcessStart],
    update: ProcessStateUpdate,
    *,
    recorded_at_unix_ms: int | None = None,
) -> tuple[dict[str, ProcessRecord], dict[str, AbandonedProcessStart]]:
    """Merge ``update`` into copies; a record it creates starts at ``recorded_at_unix_ms``."""
    merged_records = {key: value.model_copy(deep=True) for key, value in records.items()}
    merged_starts = {key: value.model_copy(deep=True) for key, value in abandoned_starts.items()}
    for marker in update.abandoned_starts:
        merged_starts.setdefault(marker.action_id, marker.model_copy(deep=True))
    creatable_ids = {record.process_id for record in update.started} | {
        marker.process_id for marker in merged_starts.values()
    }
    for incoming in [*update.started, *update.records]:
        existing = merged_records.get(incoming.process_id)
        if existing is not None and existing.is_terminal:
            continue
        if existing is None and incoming.process_id not in creatable_ids:
            # Only a start or the resolution of an abandoned start creates a record.
            # An update built from an older snapshot can name a record removed after
            # delivery; restoring it would submit its notification again.
            continue
        started_at = existing.started_at_unix_ms if existing is not None else recorded_at_unix_ms
        description = existing.description if existing is not None else incoming.description
        merged_records[incoming.process_id] = incoming.model_copy(
            update={"started_at_unix_ms": started_at, "description": description}, deep=True
        )
    for action_id in update.resolved_start_action_ids:
        merged_starts.pop(action_id, None)
    return merged_records, merged_starts


def _validate_matching_record(command: str, record: ProcessRecord) -> None:
    if record.command != command:
        raise BackgroundProcessOperationError(
            "invalid_process_server_response",
            "process identity refers to a different command",
        )


def _process_command_environment(
    command_environment: core_protocol.CommandEnvironment,
) -> ProcessCommandEnvironment:
    if isinstance(
        command_environment,
        (
            core_protocol.UnixCommandEnvironment,
            core_protocol.GitBashCommandEnvironment,
            core_protocol.PowerShellCommandEnvironment,
        ),
    ):
        return command_environment.mode
    raise ValueError(
        f"background processes do not support the {command_environment.mode} command environment"
    )


def _stable_identity(*parts: str) -> str:
    digest = hashlib.sha256()
    for part in parts:
        digest.update(part.encode())
        digest.update(b"\0")
    return digest.hexdigest()[:24]


__all__ = [
    "AbandonedProcessStart",
    "BACKGROUND_PROCESS_CHANGE_WAIT_MS",
    "BackgroundProcessOperationCancelledError",
    "BackgroundProcessGateway",
    "BackgroundProcessOperationError",
    "DEFAULT_BACKGROUND_PROCESS_LIMIT",
    "DELIVERED_PROCESS_RECORD_LIMIT",
    "DEFAULT_PROCESS_OUTPUT_PAGE_BYTES",
    "LOST_PROCESS_CODES",
    "ProcessControlKey",
    "ProcessCommandEnvironment",
    "ProcessStdio",
    "ProcessDisposalTarget",
    "ProcessDisposeRequest",
    "ProcessDisposeResult",
    "ProcessListRequest",
    "ProcessListResult",
    "ProcessOutputRequest",
    "ProcessOutputResult",
    "ProcessRecord",
    "ProcessStartRequest",
    "ProcessStartResult",
    "ProcessStateUpdate",
    "ProcessStatus",
    "ProcessStopRequest",
    "ProcessStopResult",
    "ProcessWaitRequest",
    "ProcessWaitResult",
    "ProcessWriteRequest",
    "ProcessWriteResult",
    "apply_process_state_update",
    "background_process_id",
    "build_abandoned_process_start",
    "build_process_start_request",
    "process_start_description",
    "orphan",
    "reconcile_process_records",
    "validate_process_output_page",
]
