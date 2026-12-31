"""Host-independent validation and execution for Core background-process tools."""

from typing import Annotated, Literal

from pydantic import Field, ValidationError, model_validator

from ...core import protocol as core_protocol
from ..model import RuntimeModel
from ..processes import (
    DEFAULT_BACKGROUND_PROCESS_LIMIT,
    DEFAULT_PROCESS_OUTPUT_PAGE_BYTES,
    AbandonedProcessStart,
    BackgroundProcessGateway,
    BackgroundProcessOperationError,
    ProcessControlKey,
    ProcessListRequest,
    ProcessOutputRequest,
    ProcessRecord,
    ProcessStateUpdate,
    ProcessStatus,
    ProcessStopRequest,
    ProcessWriteRequest,
    apply_process_state_update,
    build_process_start_request,
    orphan,
    process_start_description,
    reconcile_process_records,
    validate_process_output_page,
)
from .handler import BuiltinToolHandler
from .models import (
    ToolExecutionFailed,
    ToolExecutionResult,
    ToolExecutionSucceeded,
    build_tool_execution_failure,
)
from .sandbox import BashCommandGuard

type ProcessToolName = Literal[
    "process.start",
    "process.output",
    "process.write",
    "process.list",
    "process.stop",
]

BUILTIN_PROCESS_TOOLS: tuple[ProcessToolName, ...] = (
    "process.start",
    "process.output",
    "process.write",
    "process.list",
    "process.stop",
)
# Whether each process operation may change what the sandbox holds, so that a checkpoint must
# follow it, by the name its request reaches the sandbox under. `process.wait` and
# `process.dispose` are the Runtime's own: it supervises the processes the model started. What a
# started process writes later is not counted: a checkpoint can only follow a call.
_PROCESS_OPERATION_CHANGES_SANDBOX: dict[str, bool] = {
    "process.start": True,
    "process.write": True,
    "process.output": False,
    "process.list": False,
    "process.stop": False,
    "process.wait": False,
    "process.dispose": False,
}


def process_operation_changes_sandbox(name: str) -> bool | None:
    """Whether a process operation may change what the sandbox holds, or `None` for other names."""

    return _PROCESS_OPERATION_CHANGES_SANDBOX.get(name)


_EXPECTED_TOOL_FAILURE_CODES = {
    "invalid_arguments",
    "invalid_cursor",
    "process_output_unavailable",
    "process_limit_reached",
    "sandbox_lost",
    "sandbox_provisioning_failed",
    # No sandbox exists to run the operation, such as before the first start creates it.
    "sandbox_unavailable",
    "tool_execution_unavailable",
    # The sandbox could not carry the operation, or its helper failed: it may have run.
    "process_transport_error",
    "incompatible_process_server",
    # Process server failed to start or accept a connection before running the operation.
    "process_server_connect_timeout",
    "process_server_shutting_down",
    "process_server_start_failed",
    "process_server_startup_lock_timeout",
    "process_not_running",
    "unknown_process",
}


class _OutputArguments(RuntimeModel):
    process_id: Annotated[str, Field(min_length=1, alias="processId")]
    from_: Literal["start", "end"] = Field(default="start", alias="from")
    cursor: Annotated[int, Field(ge=0)] = 0
    # Core checks `waitMs` against its cap before the call reaches the Runtime.
    wait_ms: Annotated[int, Field(ge=0, alias="waitMs")] = 0
    max_bytes: Annotated[int, Field(ge=1, alias="maxBytes")] = DEFAULT_PROCESS_OUTPUT_PAGE_BYTES


class _WriteArguments(RuntimeModel):
    process_id: Annotated[str, Field(min_length=1, alias="processId")]
    text: str | None = None
    control: Annotated[list[ProcessControlKey] | None, Field(min_length=1)] = None
    bytes_base64: Annotated[str | None, Field(min_length=1, alias="bytesBase64")] = None

    @model_validator(mode="after")
    def validate_payload(self) -> "_WriteArguments":
        if sum(value is not None for value in (self.text, self.control, self.bytes_base64)) != 1:
            raise ValueError("write requires exactly one of text, control, or bytesBase64")
        return self


class _ListArguments(RuntimeModel):
    pass


class _StopArguments(RuntimeModel):
    process_id: Annotated[str, Field(min_length=1, alias="processId")]


class BackgroundProcessToolHandler(BuiltinToolHandler):
    """Execute all five Core process tools through one Session-scoped gateway.

    With ``report_to_clients``, the Session records when each process started and the
    description the model gave it, and publishes its process list to clients, in
    `SessionState.background_processes` and the `background_processes_updated` event. Off by
    default so non-reporting Sessions omit unused display metadata and events, and because a
    Runtime predating `background_processes_updated` cannot restore an outbox carrying it.
    """

    def __init__(
        self,
        gateway: BackgroundProcessGateway,
        *,
        limit: int = DEFAULT_BACKGROUND_PROCESS_LIMIT,
        bash_guard: BashCommandGuard | None = None,
        report_to_clients: bool = False,
    ) -> None:
        if limit < 1:
            raise ValueError("background process limit must be positive")
        self._gateway = gateway
        self._limit = limit
        self._bash_guard = bash_guard
        self._report_to_clients = report_to_clients
        self._session_id = ""
        self._command_environment: core_protocol.CommandEnvironment | None = None
        self._records: dict[str, ProcessRecord] = {}
        self._abandoned_starts: dict[str, AbandonedProcessStart] = {}

    @property
    def gateway(self) -> BackgroundProcessGateway:
        return self._gateway

    def use_gateway(self, gateway: BackgroundProcessGateway) -> None:
        """Run later operations through ``gateway``: the gateway of the folder the Session
        moved to, which starts new processes in that folder. It must reach the processes this
        handler already records, as one built over the Session's same process state does."""
        self._gateway = gateway

    @property
    def limit(self) -> int:
        return self._limit

    @property
    def report_to_clients(self) -> bool:
        return self._report_to_clients

    def synchronize(
        self,
        *,
        session_id: str,
        command_environment: core_protocol.CommandEnvironment,
        records: dict[str, ProcessRecord],
        abandoned_starts: dict[str, AbandonedProcessStart],
    ) -> None:
        self._session_id = session_id
        self._command_environment = command_environment
        self._records = {key: value.model_copy(deep=True) for key, value in records.items()}
        self._abandoned_starts = {
            key: value.model_copy(deep=True) for key, value in abandoned_starts.items()
        }

    async def execute(
        self,
        action: core_protocol.RuntimeBuiltinToolCallAction,
    ) -> ToolExecutionResult:
        if not self._session_id:
            raise RuntimeError("background process handler is not bound to a Session")
        try:
            if action.call.name == "process.start":
                return await self._start(action)
            if action.call.name == "process.output":
                return await self._output(action)
            if action.call.name == "process.write":
                return await self._write(action)
            if action.call.name == "process.list":
                return await self._list(action)
            if action.call.name == "process.stop":
                return await self._stop(action)
        except BackgroundProcessOperationError as error:
            return _port_failure(error)
        raise ValueError(f"background process handler cannot execute {action.call.name}")

    async def _start(
        self,
        action: core_protocol.RuntimeBuiltinToolCallAction,
    ) -> ToolExecutionResult:
        try:
            if self._command_environment is None:
                raise RuntimeError("background process handler has no command environment")
            request = build_process_start_request(
                action,
                session_id=self._session_id,
                command_environment=self._command_environment,
                limit=self._limit,
            )
            description = process_start_description(action) if self._report_to_clients else None
        except ValidationError as error:
            return _invalid_arguments(action.call.name, error)
        if self._bash_guard is not None and (
            rejection := self._bash_guard.get_rejection(request.command)
        ):
            return build_tool_execution_failure(
                rejection,
                code="policy_rejected",
                details={"tool": action.call.name, "command": request.command},
            )
        if sum(record.status == "running" for record in self._records.values()) >= self._limit:
            return build_tool_execution_failure(
                f"Live process limit {self._limit} reached",
                code="process_limit_reached",
                details={"limit": self._limit},
            )
        try:
            result = await self._gateway.start(request)
        except BackgroundProcessOperationError as error:
            if error.code == "sandbox_lost":
                # The command may have started before the Sandbox disappeared.
                return build_tool_execution_failure(
                    error.message,
                    code=error.code,
                    details={**error.details, "outcome": "unknown"},
                )
            # A start whose transport failed may have started the process: reconcile it.
            if error.code not in {"indeterminate_process_operation", "process_transport_error"}:
                raise
            return _model_visible_failure(error).model_copy(
                update={
                    "process_state_update": ProcessStateUpdate(
                        abandoned_starts=[
                            AbandonedProcessStart(request=request, description=description)
                        ]
                    )
                }
            )
        if result.process_id != request.process_id:
            raise BackgroundProcessOperationError(
                "invalid_process_server_response",
                "process start returned an unexpected process ID",
            )
        record = _build_process_record(
            process_id=result.process_id,
            command=request.command,
            status=result.status,
            exit_code=result.exit_code,
            description=description,
        )
        return ToolExecutionSucceeded(
            output={"processId": record.process_id, "status": record.status},
            process_state_update=ProcessStateUpdate(started=[record]),
        )

    async def _output(
        self,
        action: core_protocol.RuntimeBuiltinToolCallAction,
    ) -> ToolExecutionResult:
        try:
            arguments = _OutputArguments.model_validate(action.call.arguments)
        except ValidationError as error:
            return _invalid_arguments(action.call.name, error)
        record = self._records.get(arguments.process_id)
        if record is None:
            return _unknown_process(arguments.process_id)
        if record.status == "orphaned":
            return _process_output_unavailable(record.process_id)
        request = ProcessOutputRequest(
            session_id=self._session_id,
            process_id=record.process_id,
            from_=arguments.from_,
            cursor=arguments.cursor,
            wait_ms=arguments.wait_ms,
            max_bytes=arguments.max_bytes,
            limit=self._limit,
        )
        try:
            result = await self._gateway.output(request)
        except BackgroundProcessOperationError as error:
            if error.code == "sandbox_lost":
                return _lost_process_failure(error, record)
            if error.code not in {"unknown_process", "foreign_session"}:
                raise
            if record.is_terminal:
                return _process_output_unavailable(record.process_id)
            return _process_output_unavailable(record.process_id).model_copy(
                update={"process_state_update": ProcessStateUpdate(records=[orphan(record)])}
            )
        validate_process_output_page(request, result)
        observed = _build_process_record(
            process_id=record.process_id,
            command=record.command,
            status=result.status,
            exit_code=result.exit_code,
            description=record.description,
        )
        authoritative = record if record.is_terminal else observed
        return ToolExecutionSucceeded(
            output={
                "processId": authoritative.process_id,
                "status": authoritative.status,
                "exitCode": authoritative.exit_code,
                "output": result.output,
                "outputStartCursor": result.output_start_cursor,
                "nextCursor": result.next_cursor,
                "bytesAvailable": result.bytes_available,
                "hasMore": result.has_more,
                "truncatedBefore": result.truncated_before,
            },
            process_state_update=ProcessStateUpdate(records=[authoritative]),
        )

    async def _write(
        self,
        action: core_protocol.RuntimeBuiltinToolCallAction,
    ) -> ToolExecutionResult:
        try:
            arguments = _WriteArguments.model_validate(action.call.arguments)
        except ValidationError as error:
            return _invalid_arguments(action.call.name, error)
        record = self._records.get(arguments.process_id)
        if record is None:
            return _unknown_process(arguments.process_id)
        if record.status != "running":
            return _process_not_running(record.process_id)
        try:
            result = await self._gateway.write(
                ProcessWriteRequest(
                    session_id=self._session_id,
                    action_id=action.action_id,
                    call_id=action.call_id,
                    process_id=record.process_id,
                    text=arguments.text,
                    control=arguments.control,
                    bytes_base64=arguments.bytes_base64,
                    limit=self._limit,
                )
            )
        except BackgroundProcessOperationError as error:
            if error.code == "sandbox_lost":
                return _lost_process_failure(error, record)
            if error.code in {"unknown_process", "foreign_session"}:
                return _orphaned_process_failure(error, record)
            if error.code != "indeterminate_process_operation":
                raise
            return _model_visible_failure(error)
        if result.process_id != record.process_id:
            raise BackgroundProcessOperationError(
                "invalid_process_server_response",
                "process write returned an unexpected process ID",
            )
        return ToolExecutionSucceeded(
            output={
                "processId": result.process_id,
                "status": result.status,
                "bytesWritten": result.bytes_written,
            }
        )

    async def _list(
        self,
        action: core_protocol.RuntimeBuiltinToolCallAction,
    ) -> ToolExecutionResult:
        try:
            _ListArguments.model_validate(action.call.arguments)
        except ValidationError as error:
            return _invalid_arguments(action.call.name, error)
        result = await self._gateway.list(
            ProcessListRequest(session_id=self._session_id, limit=self._limit)
        )
        update = reconcile_process_records(
            records=self._records,
            abandoned_starts=self._abandoned_starts,
            observed=result.processes,
            resolve_missing_starts=False,
        )
        records, _ = apply_process_state_update(
            self._records,
            self._abandoned_starts,
            update,
        )
        return ToolExecutionSucceeded(
            output={
                "processes": [
                    {
                        "processId": record.process_id,
                        "command": record.command,
                        "status": record.status,
                        "exitCode": record.exit_code,
                        "outputPath": None,
                    }
                    for record in sorted(records.values(), key=lambda item: item.process_id)
                ]
            },
            process_state_update=update,
        )

    async def _stop(
        self,
        action: core_protocol.RuntimeBuiltinToolCallAction,
    ) -> ToolExecutionResult:
        try:
            arguments = _StopArguments.model_validate(action.call.arguments)
        except ValidationError as error:
            return _invalid_arguments(action.call.name, error)
        record = self._records.get(arguments.process_id)
        if record is None:
            return _unknown_process(arguments.process_id)
        if record.status != "running":
            return _process_not_running(record.process_id)
        try:
            result = await self._gateway.stop(
                ProcessStopRequest(
                    session_id=self._session_id,
                    action_id=action.action_id,
                    call_id=action.call_id,
                    process_id=record.process_id,
                    limit=self._limit,
                )
            )
        except BackgroundProcessOperationError as error:
            if error.code == "sandbox_lost":
                return _lost_process_failure(error, record)
            if error.code in {"unknown_process", "foreign_session"}:
                return _orphaned_process_failure(error, record)
            if error.code != "indeterminate_process_operation":
                raise
            return _model_visible_failure(error).model_copy(
                update={"process_state_update": ProcessStateUpdate(records=[orphan(record)])}
            )
        if result.process_id != record.process_id:
            raise BackgroundProcessOperationError(
                "invalid_process_server_response",
                "process stop returned an unexpected process ID",
            )
        observed = _build_process_record(
            process_id=record.process_id,
            command=record.command,
            status=result.status,
            exit_code=result.exit_code,
            description=record.description,
        )
        return ToolExecutionSucceeded(
            output={
                "processId": observed.process_id,
                "status": observed.status,
                "exitCode": observed.exit_code,
            },
            process_state_update=ProcessStateUpdate(records=[observed]),
        )


def build_background_process_tool_handlers(
    handler: BackgroundProcessToolHandler,
) -> dict[core_protocol.RuntimeBuiltinToolName, BuiltinToolHandler]:
    return dict.fromkeys(BUILTIN_PROCESS_TOOLS, handler)


def _build_process_record(
    *,
    process_id: str,
    command: str,
    status: ProcessStatus,
    exit_code: int | None,
    description: str | None,
) -> ProcessRecord:
    try:
        return ProcessRecord(
            process_id=process_id,
            command=command,
            status=status,
            exit_code=exit_code,
            description=description,
        )
    except ValidationError as error:
        raise BackgroundProcessOperationError(
            "invalid_process_server_response",
            "process server returned an invalid status",
        ) from error


def _process_output_unavailable(process_id: str) -> ToolExecutionFailed:
    return build_tool_execution_failure(
        f"Background process output is unavailable: {process_id}",
        code="process_output_unavailable",
        details={"processId": process_id},
    )


def _invalid_arguments(
    name: core_protocol.RuntimeBuiltinToolName,
    error: ValidationError,
) -> ToolExecutionResult:
    return build_tool_execution_failure(
        f"Invalid arguments for {name}",
        code="invalid_arguments",
        details={
            "tool": name,
            "errors": [
                {
                    "type": item["type"],
                    "location": ".".join(str(part) for part in item["loc"]),
                    "message": item["msg"],
                }
                for item in error.errors(
                    include_url=False,
                    include_context=False,
                    include_input=False,
                )
            ],
        },
    )


def _port_failure(error: BackgroundProcessOperationError) -> ToolExecutionFailed:
    code = {
        "frame_too_large": "invalid_arguments",
        "foreign_session": "unknown_process",
        "invalid_request": "invalid_arguments",
    }.get(error.code, error.code)
    if code not in _EXPECTED_TOOL_FAILURE_CODES:
        raise error
    if code in {
        "sandbox_provisioning_failed",
        "tool_execution_unavailable",
        "process_transport_error",
    }:
        # The error says whether a retry can succeed: the operation never ran, and the next one
        # provisions or prepares the sandbox again; or its transport failed, and the transport
        # runs every operation but a start as safe to repeat. A start whose transport failed is
        # reconciled as abandoned instead, and never reaches here.
        return build_tool_execution_failure(
            error.message, code=code, retryable=error.retryable, details=error.details
        )
    return _model_visible_failure(error, code=code)


def _model_visible_failure(
    error: BackgroundProcessOperationError,
    *,
    code: str | None = None,
) -> ToolExecutionFailed:
    return build_tool_execution_failure(
        error.message,
        code=error.code if code is None else code,
        retryable=False,
        details=error.details,
    )


def _lost_process_failure(
    error: BackgroundProcessOperationError,
    record: ProcessRecord,
) -> ToolExecutionFailed:
    failure = _port_failure(error)
    if record.is_terminal:
        return failure
    return failure.model_copy(
        update={"process_state_update": ProcessStateUpdate(records=[orphan(record)])}
    )


def _orphaned_process_failure(
    error: BackgroundProcessOperationError,
    record: ProcessRecord,
) -> ToolExecutionFailed:
    return _port_failure(error).model_copy(
        update={"process_state_update": ProcessStateUpdate(records=[orphan(record)])}
    )


def _unknown_process(process_id: str) -> ToolExecutionResult:
    return build_tool_execution_failure(
        f"Unknown background process: {process_id}",
        code="unknown_process",
        details={"processId": process_id},
    )


def _process_not_running(process_id: str) -> ToolExecutionResult:
    return build_tool_execution_failure(
        f"Background process is not running: {process_id}",
        code="process_not_running",
        details={"processId": process_id},
    )


__all__ = [
    "BUILTIN_PROCESS_TOOLS",
    "BackgroundProcessToolHandler",
    "ProcessToolName",
    "build_background_process_tool_handlers",
    "process_operation_changes_sandbox",
]
