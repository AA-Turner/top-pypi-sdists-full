"""Transport-backed background-process gateway and shared response mapping."""

import asyncio
import json
import math
from collections.abc import Mapping
from typing import Protocol, TypeVar

from pydantic import ValidationError

from ..core import protocol as core_protocol
from ..sandbox_helpers.processes.protocol import BackgroundProcessOperation
from .model import RuntimeModel
from .processes import (
    BackgroundProcessGateway,
    BackgroundProcessOperationError,
    ProcessDisposeRequest,
    ProcessDisposeResult,
    ProcessListRequest,
    ProcessListResult,
    ProcessOutputRequest,
    ProcessOutputResult,
    ProcessStartRequest,
    ProcessStartResult,
    ProcessStopRequest,
    ProcessStopResult,
    ProcessWaitRequest,
    ProcessWaitResult,
    ProcessWriteRequest,
    ProcessWriteResult,
)
from .tools.handler import BuiltinToolHandler
from .tools.processes import (
    BUILTIN_PROCESS_TOOLS,
    BackgroundProcessToolHandler,
)

_Result = TypeVar("_Result", bound=RuntimeModel)
_RETRYABLE_ERRORS = {
    "internal_process_server_error",
    "process_server_connect_timeout",
    "process_server_response_timeout",
    "process_server_shutdown_unconfirmed",
    "process_server_shutting_down",
    "process_server_start_failed",
    "process_server_startup_lock_timeout",
}
_RESPONSE_KEYS = {
    "bytesAvailable": "bytes_available",
    "bytesWritten": "bytes_written",
    "changeCursor": "change_cursor",
    "exitCode": "exit_code",
    "hasMore": "has_more",
    "nextCursor": "next_cursor",
    "outputBase64": "output_base64",
    "outputPath": "output_path",
    "outputStartCursor": "output_start_cursor",
    "processId": "process_id",
    "shutdownConfirmed": "shutdown_confirmed",
    # When the process server started the process. A Session keeps its own start time
    # (`apply_process_state_update`), and the stdio MCP host reads this one.
    "startedAtUnixMs": "started_at_unix_ms",
    "stderrTail": "stderr_tail",
    "truncatedBefore": "truncated_before",
    "unresolvedStartProcessIds": "unresolved_start_process_ids",
}


class BackgroundProcessTransport(Protocol):
    """Execute one serialized process request through a host transport."""

    async def execute(
        self,
        operation: BackgroundProcessOperation,
        request: dict[str, object],
    ) -> object: ...


class TransportBackgroundProcessGateway(BackgroundProcessGateway):
    """Map one host transport onto the portable process gateway."""

    def __init__(
        self,
        transport: BackgroundProcessTransport,
        *,
        wait_slice_ms: int | None = None,
    ) -> None:
        self._transport = transport
        self._wait_slice_ms = wait_slice_ms

    async def start(self, request: ProcessStartRequest) -> ProcessStartResult:
        return await self._request("process_start", request, ProcessStartResult)

    async def output(self, request: ProcessOutputRequest) -> ProcessOutputResult:
        if self._wait_slice_ms is not None and request.from_ == "start" and request.wait_ms > 0:
            return await self._output_in_slices(request)
        return await self._request("process_output", request, ProcessOutputResult)

    async def write(self, request: ProcessWriteRequest) -> ProcessWriteResult:
        return await self._request("process_write", request, ProcessWriteResult)

    async def list(self, request: ProcessListRequest) -> ProcessListResult:
        return await self._request("process_list", request, ProcessListResult)

    async def stop(self, request: ProcessStopRequest) -> ProcessStopResult:
        return await self._request("process_stop", request, ProcessStopResult)

    async def wait_changes(self, request: ProcessWaitRequest) -> ProcessWaitResult:
        if self._wait_slice_ms is not None:
            return await self._wait_changes_in_slices(request)
        return await self._request("process_wait", request, ProcessWaitResult)

    async def dispose_session(self, request: ProcessDisposeRequest) -> ProcessDisposeResult:
        return await self._request("process_dispose", request, ProcessDisposeResult)

    async def _request(
        self,
        operation: BackgroundProcessOperation,
        request: RuntimeModel,
        result_type: type[_Result],
    ) -> _Result:
        result = _normalize_response(
            _unwrap_response(
                _decode_response(
                    operation,
                    await self._transport.execute(operation, request.model_dump()),
                )
            )
        )
        try:
            return result_type.model_validate(result)
        except ValidationError as error:
            raise BackgroundProcessOperationError(
                "invalid_process_server_response",
                f"{operation} returned an invalid response: {error}",
            ) from error

    async def _wait_changes_in_slices(
        self,
        request: ProcessWaitRequest,
    ) -> ProcessWaitResult:
        assert self._wait_slice_ms is not None
        loop = asyncio.get_running_loop()
        deadline = loop.time() + request.wait_ms / 1_000
        while True:
            remaining_ms = max(0, math.ceil((deadline - loop.time()) * 1_000))
            result = await self._request(
                "process_wait",
                request.model_copy(update={"wait_ms": min(remaining_ms, self._wait_slice_ms)}),
                ProcessWaitResult,
            )
            if result.change_cursor > request.after_cursor or loop.time() >= deadline:
                return result

    async def _output_in_slices(
        self,
        request: ProcessOutputRequest,
    ) -> ProcessOutputResult:
        assert self._wait_slice_ms is not None
        loop = asyncio.get_running_loop()
        overall_deadline = loop.time() + request.wait_ms / 1_000
        remaining_ms = request.wait_ms
        while True:
            slice_wait_ms = min(remaining_ms, self._wait_slice_ms)
            slice_deadline = loop.time() + slice_wait_ms / 1_000
            result = await self._request(
                "process_output",
                request.model_copy(update={"wait_ms": slice_wait_ms}),
                ProcessOutputResult,
            )
            now = loop.time()
            if not (
                result.status == "running"
                and result.next_cursor == request.cursor
                and now >= slice_deadline
                and now < overall_deadline
            ):
                return result
            remaining_ms = math.ceil((overall_deadline - now) * 1_000)


def _decode_response(
    operation: BackgroundProcessOperation,
    response: object,
) -> object:
    if not isinstance(response, str):
        return response
    try:
        return json.loads(response)
    except (TypeError, ValueError) as error:
        raise BackgroundProcessOperationError(
            "invalid_process_server_response",
            f"{operation} returned invalid JSON: {error}",
        ) from error


def _unwrap_response(response: object) -> object:
    if not isinstance(response, dict) or not isinstance(response.get("ok"), bool):
        raise BackgroundProcessOperationError(
            "invalid_process_server_response",
            "process helper returned an invalid response envelope",
        )
    if response["ok"]:
        return response.get("result")
    error = response.get("error")
    if not isinstance(error, dict):
        raise BackgroundProcessOperationError(
            "invalid_process_server_response",
            "process helper returned an invalid error envelope",
        )
    code = error.get("code")
    message = error.get("message")
    details = error.get("details", {})
    if (
        not isinstance(code, str)
        or not code
        or not isinstance(message, str)
        or not isinstance(details, dict)
    ):
        raise BackgroundProcessOperationError(
            "invalid_process_server_response",
            "process helper returned an invalid error",
        )
    raise BackgroundProcessOperationError(
        code,
        message,
        retryable=code in _RETRYABLE_ERRORS,
        details=details,
    )


def _normalize_response(value: object) -> object:
    if isinstance(value, dict):
        return {
            _RESPONSE_KEYS.get(key, key): _normalize_response(item) for key, item in value.items()
        }
    if isinstance(value, list):
        return [_normalize_response(item) for item in value]
    return value


def validate_background_process_configuration(
    runtime_builtin_tools: Mapping[
        core_protocol.RuntimeBuiltinToolName,
        BuiltinToolHandler,
    ],
    handler: BackgroundProcessToolHandler | None,
    command_environment: core_protocol.CommandEnvironment,
) -> None:
    installed = set(BUILTIN_PROCESS_TOOLS).intersection(runtime_builtin_tools)
    expected = set(BUILTIN_PROCESS_TOOLS)
    if handler is None and installed:
        raise ValueError("process tool handlers require a background process handler")
    if handler is not None and installed != expected:
        raise ValueError("background process handler requires all five process tool handlers")
    if handler is not None and any(
        runtime_builtin_tools[name] is not handler for name in BUILTIN_PROCESS_TOOLS
    ):
        raise ValueError("process tool handlers must use the background process handler")
    if handler is not None and isinstance(
        command_environment,
        (
            core_protocol.DisabledCommandEnvironment,
            core_protocol.InMemoryBashCommandEnvironment,
        ),
    ):
        raise ValueError(
            "background processes require a Unix, Git Bash, or PowerShell command environment"
        )


__all__ = [
    "BackgroundProcessTransport",
    "TransportBackgroundProcessGateway",
    "validate_background_process_configuration",
]
