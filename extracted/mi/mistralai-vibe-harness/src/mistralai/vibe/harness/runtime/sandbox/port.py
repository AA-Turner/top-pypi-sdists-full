"""Sandbox helper routing and Runtime built-in tool handlers.

`SandboxPort` is the narrow host-handle boundary; `ReplacementAwareSandboxPort`
adds the replacement state a sandbox-backed host needs after a confirmed loss. The Harness owns
helper source integrity, trusted workspace selection, retry intent, tool argument
validation, and helper response mapping.
"""

import asyncio
import base64
import binascii
import contextlib
import dataclasses
import errno
import functools
import json
import random
import secrets
import shlex
import signal
import sys
from collections.abc import AsyncIterator, Awaitable, Callable, Iterator
from dataclasses import dataclass
from typing import Annotated, Literal, Protocol

from pydantic import Field, JsonValue, field_validator, model_validator

from ... import sandbox_helpers
from ...app_server.session.models.configuration import LARGE_OUTPUT_MAX_BASH_OUTPUT_BYTES
from ...core import protocol as core_protocol
from ...sandbox_helpers import installed as installed_helper
from ...sandbox_helpers import running_calls
from ...sandbox_helpers.path_policy import HELPER_FOLDER_NAME
from ...sandbox_helpers.shell import COMMAND_MARKER_ENV
from ...session_values import EXPERIMENTAL
from ..logging import get_logger
from ..model import RuntimeModel
from ..sandbox_loss import is_sandbox_lost_error, sandbox_lost_message
from ..tools.handler import BuiltinToolHandler
from ..tools.models import (
    TOOL_EXECUTION_INTERRUPTED_CODE,
    ToolExecutionFailed,
    ToolExecutionResult,
    ToolExecutionResultAdapter,
    ToolExecutionSucceeded,
    ToolFailure,
    build_tool_execution_failure,
)
from ..tools.sandbox import (
    UNSET_BASH_TIMEOUT_SECONDS,
    BashCommandGuard,
    FilesystemToolName,
    SandboxFilesystemHandler,
    SandboxToolExecutor,
    SandboxToolRequest,
    SandboxToolRetryMode,
    build_sandbox_tool_handlers,
)
from .activity_errors import (
    application_error_type,
    is_activity_error,
    is_cancelled_exception,
)
from .partial_results import (
    call_partial_results_target,
    show_command_partial_results_at,
)
from .provisioning import SandboxProvisioningError
from .recovery import (
    NAMED_PROGRAMS,
    PROCESS_RESET_OPERATION_NAME,
    ProcessReset,
    ProcessResetReport,
    SandboxExhaustion,
    SandboxRecoverySettings,
    helper_run_exhaustion,
    host_command_exhaustion,
    kept_notice,
    not_started_stderr,
    open_file_limit,
    record_unhealthy_sandbox,
    recovering_unstartable_commands,
    recovery_notice,
    reset_meanwhile_notice,
    stderr_tail,
    unrecovered_here_notice,
)

logger = get_logger(__name__)

MAX_TRANSPORT_RESERVE_SECONDS = 10
# The most an adapter waits beyond a command's timeout before its own limit fires: the Docker
# client's read timeout.
SANDBOX_ADAPTER_SLACK_SECONDS = 15


class SandboxTransportSettings(RuntimeModel):
    """Operator settings around a portable helper request, and the reserves it runs under."""

    transport_reserve_seconds: Annotated[int, Field(ge=1, le=MAX_TRANSPORT_RESERVE_SECONDS)] = 5
    recovery: SandboxRecoverySettings = Field(default_factory=SandboxRecoverySettings)
    max_bash_output_bytes: Annotated[int, Field(ge=1, le=LARGE_OUTPUT_MAX_BASH_OUTPUT_BYTES)] = (
        sandbox_helpers.MAX_BASH_OUTPUT_BYTES
    )
    """How much of each of a bash command's stdout and stderr the helper keeps, in bytes: the
    whole stream below it, else its start and end around the omission marker. A Host that runs
    the Harness under its own truncation policy, such as a reinforcement-learning environment,
    states that policy here instead of taking the helper's default.

    The default, `MAX_BASH_OUTPUT_BYTES`, rests on a measurement: at 64,000 bytes a stream,
    worst-case JSON escaping of both streams stays under the saved-file and Temporal payload
    limits. The ceiling is the Vibe CLI's own limit, 512 KiB, which an agent that saves large
    results to files may ask for (`AgentHarnessState.large_output.max_bash_output_bytes`, see
    `agent_sandbox_transport`). Above the default, a result of plain text still fits those
    limits, but one whose two streams are both near the ceiling, or full of characters that JSON
    escapes, may not: its file save then fails, and the model reads Core's inline excerpt
    instead. The helper keeps each stream short enough to carry once JSON-encoded twice, so such
    output keeps less than this limit and the result stays under Temporal's payload limit."""


class SandboxExecuteRequest(RuntimeModel):
    """One command for the host sandbox adapter, including its retry safety."""

    command: str
    """The shell command to run."""
    operation_name: str
    """What sent the command, such as ``file_system.bash`` or ``hook.execute``."""
    arguments: dict[str, JsonValue]
    """The tool's arguments, such as ``{"command": "ls"}`` for ``bash``. Empty for a hook."""
    cwd: str
    """The folder to run the command in."""
    timeout_seconds: int | None = None
    """How long the command may run, or ``None`` for no limit."""
    redact_stdout_json: bool = True
    """Whether ``stdout`` is a tool's JSON result rather than the output of ``bash``."""
    retry_mode: Literal["retry_safe", "at_most_once"]
    """Whether the command may run again after a failure, or must run at most once."""
    env: dict[str, str] = Field(default_factory=dict)
    """The environment variables to add."""
    stop_process_group_on_cancel: bool = Field(
        default=False, exclude_if=lambda value: not value, json_schema_extra=EXPERIMENTAL
    )
    """Experimental: whether the command is a tool call to stop with SIGTERM when it is cancelled.
    The sandbox helper runs a tool call's command in a session of its own and stops it on SIGTERM,
    which a SIGKILL to the helper skips. A host that ends a cancelled command with SIGKILL sends its
    process group SIGTERM first. Other commands leave it unset and run as given."""


class SandboxExecuteResult(RuntimeModel):
    """The result of one command."""

    exit_code: int
    """The command's exit code: non-zero for a failure or a refused request."""
    stdout: str
    """The command's standard output."""
    stderr: str
    """The command's standard error."""
    stdout_truncated: bool = False
    """Whether the sandbox kept only the start of ``stdout`` because of its own output limit."""
    stderr_truncated: bool = False
    """Whether the sandbox kept only the start of ``stderr`` because of its own output limit."""


class SandboxReadFileRequest(RuntimeModel):
    """One file to read from the sandbox."""

    path: str
    """The absolute path of the file."""
    max_bytes: Annotated[int, Field(gt=0)]
    """The largest file to return: refuse a larger one."""


class SandboxReadFileResult(RuntimeModel):
    """The content of one file."""

    content_base64: str
    """The file's bytes, in base64."""
    size_bytes: Annotated[int, Field(ge=0)]
    """The file's size, in bytes."""

    @field_validator("content_base64")
    @classmethod
    def _validate_content_base64(cls, value: str) -> str:
        try:
            base64.b64decode(value.encode("ascii"), validate=True)
        except (binascii.Error, UnicodeEncodeError) as error:
            raise ValueError("content_base64 must be valid base64") from error
        return value

    @model_validator(mode="after")
    def _validate_size(self) -> "SandboxReadFileResult":
        if len(self.content_bytes()) != self.size_bytes:
            raise ValueError("size_bytes does not match decoded content")
        return self

    def content_bytes(self) -> bytes:
        return base64.b64decode(self.content_base64.encode("ascii"), validate=True)


class WorkflowSandboxUnavailableError(RuntimeError):
    """The Sandbox cannot serve an operation because its provider resource is unavailable."""


class WorkflowSandboxLostError(WorkflowSandboxUnavailableError):
    """The provider confirmed that this managed Sandbox no longer exists.

    ``before_start`` says the failed call never reached the Sandbox: even an at-most-once call did
    not run, so it can be retried once the Sandbox is replaced.

    ``cannot_start_commands`` says the Sandbox still exists but cannot start any command, as when
    its memory or process table is full. Every caller handles it as a loss; the resource that owns
    the Sandbox also deletes it, destroy hooks first, and a resource that borrows it leaves it to
    the owner. An activity carries it out in its failure's details
    (``SANDBOX_CANNOT_START_COMMANDS_DETAIL``), so the failure keeps this error's type.

    ``cannot_start_reason``, when its host knows it, says why no command can start, and implies
    ``cannot_start_commands``: ``"full"``, its memory or process table is full, so stopping the
    processes its commands started may let commands start again; ``"stopped"``, the Sandbox
    stopped, and nothing starts in it again. An activity carries it in one more detail
    (``SANDBOX_CANNOT_START_REASON_DETAIL``).
    """

    def __init__(
        self,
        *args: object,
        before_start: bool = False,
        cannot_start_commands: bool = False,
        cannot_start_reason: Literal["full", "stopped"] | None = None,
    ) -> None:
        super().__init__(*args)
        self.before_start = before_start
        self.cannot_start_commands = cannot_start_commands or cannot_start_reason is not None
        self.cannot_start_reason = cannot_start_reason


class WorkflowSandboxCommandPreparationError(RuntimeError):
    """A Sandbox command did not run because preparing it failed, for example renewing the
    credentials it runs with.

    A driver raises it before the command starts. The Sandbox itself is still there, so the
    operation that needed it fails, and the Session goes on. A later command can succeed unless
    ``retryable`` is false: preparing it is refused for good, for example the credentials.
    ``not_started`` is the run, in the form a helper gives when it cannot start a command, of a
    preparing command that the sandbox could not start.
    """

    retryable: bool = True
    not_started: SandboxExecuteResult | None = None


SANDBOX_PROVISIONING_FAILED = "sandbox_provisioning_failed"


class SandboxHelperError(RuntimeError):
    """The packaged sandbox helper could not run an operation or answered with no valid result."""


class _HelperNotStartedError(SandboxHelperError):
    """The sandbox could not start the interpreter a helper or its request staging runs in."""

    def __init__(self, result: SandboxExecuteResult) -> None:
        super().__init__(f"sandbox helper could not start (exit code {result.exit_code})")
        self.result = result


def sandbox_provisioning_failure_message(error: SandboxProvisioningError) -> str:
    """Tell the model that the operation never ran, and whether trying again can help."""

    outcome = (
        "The next sandbox operation tries to create it again."
        if error.retryable
        else "Trying again is unlikely to help."
    )
    return (
        f"The sandbox could not be created ({error.stage} failed), so this call did not run. "
        f"{outcome}"
    )


def build_sandbox_provisioning_failure(
    error: SandboxProvisioningError, *, tool: str
) -> ToolExecutionFailed:
    return build_tool_execution_failure(
        sandbox_provisioning_failure_message(error),
        code=SANDBOX_PROVISIONING_FAILED,
        retryable=error.retryable,
        details={"tool": tool, "stage": error.stage},
    )


def sandbox_command_preparation_failure_message(
    error: WorkflowSandboxCommandPreparationError,
) -> str:
    """Tell the model that the operation never ran, and whether retrying can help."""

    if not error.retryable:
        return (
            f"The sandbox could not prepare this call ({error}), so it did not run. "
            "Retrying will not help: tell the user."
        )
    return (
        f"The sandbox could not prepare this call ({error}), so it did not run. "
        "It is safe to retry."
    )


def build_sandbox_command_preparation_failure(
    error: WorkflowSandboxCommandPreparationError, *, tool: str
) -> ToolExecutionFailed:
    return build_tool_execution_failure(
        sandbox_command_preparation_failure_message(error),
        code="tool_execution_unavailable",
        retryable=error.retryable,
        details={"tool": tool},
    )


def build_sandbox_lost_failure(
    *,
    tool: FilesystemToolName,
    retry_mode: SandboxToolRetryMode,
    replaces_on_loss: bool,
    before_start: bool = False,
) -> ToolExecutionFailed:
    """One failure for a confirmed loss.

    The message and `retryable` follow `replaces_on_loss`, not the instantaneous
    replacement state: with parallel calls the state can already describe a later
    generation, but a root always replaces at the next operation and a borrowed
    sandbox never does. A call lost `before_start` never reached the sandbox: even an
    at-most-once one did not run, so its outcome is known and it is safe to call again.
    """

    if before_start:
        retry_mode = "retry_safe"
    details: dict[str, JsonValue] = {"tool": tool}
    if retry_mode == "at_most_once":
        details["outcome"] = "unknown"
    return build_tool_execution_failure(
        sandbox_lost_message(replaces_on_loss=replaces_on_loss, before_start=before_start),
        code="sandbox_lost",
        retryable=replaces_on_loss and retry_mode == "retry_safe",
        details=details,
    )


_FILE_NOT_FOUND_ERROR_TYPE = "FileNotFoundError"


class SandboxFileNotFoundError(FileNotFoundError):
    """A sandbox file that does not exist: a retry cannot make it appear."""

    def __init__(self, path: str) -> None:
        super().__init__(errno.ENOENT, "No such file in the sandbox", path)


@contextlib.contextmanager
def raising_file_not_found(path: str) -> Iterator[None]:
    """Raise `SandboxFileNotFoundError` for a missing file, whether the read ran in the calling
    process or behind Temporal, where the error arrives as an activity failure of its type.

    Every driver then reports a missing file the same way.
    """

    try:
        yield
    except SandboxFileNotFoundError:
        raise
    except Exception as error:
        cause = error.__cause__ if is_activity_error(error) else error
        if application_error_type(cause) == _FILE_NOT_FOUND_ERROR_TYPE:
            raise SandboxFileNotFoundError(path) from error
        raise


def fail_invalid_image_data(result: ToolExecutionResult) -> ToolExecutionResult:
    """Fail a result whose image data is not valid base64, and keep its output.

    A host's secret redaction masks each match in a tool's JSON result, also in image data.
    A completion refuses such an image, and each later completion of the session carries
    it, so the result fails before the image enters the session.
    """
    for block in result.content:
        if not isinstance(block, core_protocol.ImageContentBlock):
            continue
        try:
            base64.b64decode(block.data, validate=True)
        except binascii.Error:
            return ToolExecutionFailed(
                failure=ToolFailure(
                    code="invalid_image_data",
                    message=(
                        f"The sandbox host changed the {block.mime_type} image data, so it is "
                        "not valid base64. Secret redaction changes it when a part of the data "
                        "matches a sandbox secret."
                    ),
                    details={"mime_type": block.mime_type},
                ),
                output=result.output,
                duration_ms=result.duration_ms,
            )
    return result


class SandboxPort(Protocol):
    """Adapt an existing managed sandbox without leaking its framework models."""

    @property
    def workspace(self) -> str: ...

    async def execute(
        self,
        request: SandboxExecuteRequest,
    ) -> SandboxExecuteResult: ...

    async def read_file(
        self,
        request: SandboxReadFileRequest,
    ) -> SandboxReadFileResult:
        """Read one sandbox file; raise `FileNotFoundError` when it does not exist."""
        ...


class BorrowedSandboxPort(SandboxPort, Protocol):
    """A host-owned sandbox, always present, that also reports its replacement state.

    It satisfies both `SandboxPort` (its `workspace` is always a `str`) and
    `ReplacementAwareSandboxPort`, so a host adapter can be passed to either.
    """

    @property
    def is_ready(self) -> bool: ...

    @property
    def replacement_pending(self) -> bool: ...

    @property
    def replaces_on_loss(self) -> bool: ...


class ReplacementAwareSandboxPort(Protocol):
    """A `SandboxPort` that also reports its replacement state.

    `SandboxTools` and the background-process transport take this port. After a
    confirmed loss they read `replacement_pending` to avoid provisioning a replacement
    from a cleanup path, and `replaces_on_loss` to tell the model whether a retry can
    succeed on a new workspace. Unlike the base port, `workspace` may be `None` while no
    sandbox is provisioned.
    """

    @property
    def workspace(self) -> str | None: ...

    @property
    def is_ready(self) -> bool: ...

    @property
    def replacement_pending(self) -> bool: ...

    @property
    def replaces_on_loss(self) -> bool: ...

    async def execute(
        self,
        request: SandboxExecuteRequest,
    ) -> SandboxExecuteResult: ...

    async def read_file(
        self,
        request: SandboxReadFileRequest,
    ) -> SandboxReadFileResult:
        """Read one sandbox file; raise `FileNotFoundError` when it does not exist."""
        ...


class SandboxCalls(Protocol):
    """How the host a sandbox runs under names a helper request and reads a failed call."""

    def request_file_name(self) -> str:
        """A fresh name for a helper request staged in a sandbox file."""
        ...

    def tool_failure(
        self,
        error: Exception,
        *,
        tool: FilesystemToolName,
        retry_mode: SandboxToolRetryMode,
        replaces_on_loss: bool,
    ) -> ToolExecutionFailed | None:
        """The tool failure for a sandbox call that ``error`` ended, or None to let it propagate."""
        ...


class InProcessSandboxCalls:
    """Sandbox calls that run in the calling process, where a failure propagates as raised."""

    def request_file_name(self) -> str:
        return request_file_name(random.SystemRandom())

    def tool_failure(
        self,
        error: Exception,
        *,
        tool: FilesystemToolName,
        retry_mode: SandboxToolRetryMode,
        replaces_on_loss: bool,
    ) -> ToolExecutionFailed | None:
        # A provider driver raises `WorkflowSandboxLostError`, which is no `SandboxLostError`:
        # `is_sandbox_lost_error` matches both.
        if not is_sandbox_lost_error(error):
            return None
        return build_sandbox_lost_failure(
            tool=tool, retry_mode=retry_mode, replaces_on_loss=replaces_on_loss
        )


IN_PROCESS_SANDBOX_CALLS = InProcessSandboxCalls()


class SandboxHelperRoute(SandboxToolExecutor):
    """Run the helper installed in one Session sandbox, installing it first when it is missing."""

    def __init__(
        self,
        sandbox: ReplacementAwareSandboxPort,
        settings: SandboxTransportSettings,
        *,
        reads_partial_results: bool,
        calls: SandboxCalls,
        command_environment: core_protocol.CommandEnvironment | None = None,
        process_reset: ProcessReset = "none",
        replace_sandbox: Callable[[], Awaitable[bool]] | None = None,
        sandbox_generation: Callable[[], int | None] | None = None,
        unnamed_signal_exits: bool = False,
        runtime_folders: tuple[str, ...] = (),
    ) -> None:
        """``process_reset`` says who stops the commands' processes of a sandbox that can no longer
        start processes: this route only for the Session that owns a sandbox of its own
        (``SandboxProcessReset``). ``replace_sandbox`` forgets that sandbox, so the next operation
        gets a new one, when the reset cannot start there or stops none of the tools' processes,
        for the call's own reason, in ``replace_after_fruitless_recoveries`` recoveries in a row;
        it does not wait for the delete. ``sandbox_generation`` names the sandbox in use, so
        fruitless recoveries count in a row only within one sandbox.
        ``unnamed_signal_exits`` says the sandbox reports a helper killed by a signal as exit code
        -1 (``SandboxUnnamedSignalExit``).
        ``runtime_folders`` names the folders the sandbox runs from, which the file tools never
        reach, besides the helper's own (``SandboxRuntimeFolders``)."""

        self._sandbox = sandbox
        self._settings = settings
        self._reads_partial_results = reads_partial_results
        self._calls = calls
        self._process_reset = process_reset
        self._replace_sandbox = replace_sandbox
        self._sandbox_generation = sandbox_generation or (lambda: None)
        self._unnamed_signal_exits = unnamed_signal_exits
        self._runtime_folders = runtime_folders
        # One process reset at a time; a call that started before another call's reset ended runs
        # again without one.
        self._reset_lock = asyncio.Lock()
        # Each recovery's reset, or its failure. A call that started before another call's
        # recovery ended reuses the latest one, unless the sandbox was replaced since.
        self._recoveries = 0
        self._last_recovery: ProcessResetReport | _ResetFailed | None = None
        # The recovery that last replaced the sandbox: a call that started before it fails as
        # lost, even when a later recovery ran in the new sandbox.
        self._replaced_at = 0
        # Retries running now: any of them may yet show the sandbox can start processes again.
        self._retries_running = 0
        # For the notice of a reset made while a command ran.
        self._resets = 0
        self._last_reset: tuple[SandboxExhaustion, ProcessResetReport] | None = None
        # Recoveries in a row that could not free the sandbox, toward replacing it.
        self._streak = _ReplacementStreak(
            self._settings.recovery.replace_after_fruitless_recoveries
        )
        # The Windows shell the Session's command environment names, which Core describes to
        # the model: `bash` runs in it, as background processes do.
        self._windows_shell: str | None = (
            command_environment.mode
            if isinstance(
                command_environment,
                core_protocol.GitBashCommandEnvironment
                | core_protocol.PowerShellCommandEnvironment,
            )
            else None
        )
        self._requests = HelperRequestTransport(sandbox, calls=calls)

    async def execute(self, request: SandboxToolRequest) -> ToolExecutionResult:
        """Execute one helper operation with adapter-owned workspace context."""

        # This route reads a sandbox that could not start its commands and recovers it (`_recover`).
        with recovering_unstartable_commands():
            return await self._execute(request)

    async def _execute(self, request: SandboxToolRequest) -> ToolExecutionResult:
        effective_arguments = dict(request.arguments)
        effective_arguments.pop("workspace", None)
        effective_arguments.pop("extra_roots", None)
        execution_timeout_seconds: int | None = None
        helper_timeout_seconds = request.timeout_seconds
        if request.operation == "bash" and helper_timeout_seconds is None:
            helper_timeout_seconds = UNSET_BASH_TIMEOUT_SECONDS
        if helper_timeout_seconds is not None:
            effective_arguments["timeout_seconds"] = helper_timeout_seconds
            execution_timeout_seconds = (
                helper_timeout_seconds + self._settings.transport_reserve_seconds
            )
        workspace = self._sandbox.workspace
        if workspace is None:
            raise WorkflowSandboxUnavailableError("No sandbox is configured")
        # A call whose clients see its result entry asks the helper for its partial results, when
        # the sandbox reads them (`SandboxPartialResultsReader`); an operation that has none to show
        # ignores the request.
        partial_results = call_partial_results_target() if self._reads_partial_results else None
        payload: dict[str, JsonValue] = {
            **effective_arguments,
            "workspace": workspace,
            "sandbox": True,
            # Only the file tools read them.
            **(
                {"runtime_folders": list(self._runtime_folders)}
                if self._runtime_folders and request.operation != "bash"
                else {}
            ),
            **({"partial_results": True} if partial_results is not None else {}),
            **({"call_key": request.call_key} if request.call_key is not None else {}),
            **(
                {"command_environment": self._windows_shell}
                if request.operation == "bash" and self._windows_shell is not None
                else {}
            ),
            # The Host states how much output it keeps; a helper from an older image that does not
            # read the key keeps its own default.
            **(
                {"max_output_bytes": self._settings.max_bash_output_bytes}
                if request.operation == "bash"
                else {}
            ),
        }
        # Whether the operation may have run: staging the request and installing the helper
        # come before it.
        operation_may_have_run = False
        # Before staging: the request is staged in the sandbox the call runs in.
        mark = self._mark()
        try:
            async with self._requests.command(request.operation, payload, cwd=workspace) as command:
                operation_may_have_run = True
                try:
                    execute_request = SandboxExecuteRequest(
                        command=command,
                        operation_name=request.name,
                        arguments=effective_arguments,
                        cwd=workspace,
                        timeout_seconds=execution_timeout_seconds,
                        retry_mode=request.retry_mode,
                        stop_process_group_on_cancel=True,
                    )
                    # Only the command that asked the helper for frames reads them.
                    with show_command_partial_results_at(partial_results):
                        result = await self._run_helper(request, execute_request)
                        recovery = await self._recover(
                            request,
                            execute_request,
                            result,
                            mark=mark,
                        )
                    if isinstance(recovery, ToolExecutionFailed):
                        return recovery
                except HelperInstallError as error:
                    # The install runs before the operation: it fails as a staging step does.
                    operation_may_have_run = False
                    # The install's own error keeps its cause: on an activity error, Temporal's
                    # cause says whether the install was cancelled or the sandbox unavailable.
                    raise error.cause from error.cause.__cause__
                except WorkflowSandboxLostError as error:
                    return build_sandbox_lost_failure(
                        tool=request.name,
                        retry_mode=request.retry_mode,
                        replaces_on_loss=self._sandbox.replaces_on_loss,
                        before_start=error.before_start,
                    )
                except Exception as error:
                    failure = self._calls.tool_failure(
                        error,
                        tool=request.name,
                        retry_mode=request.retry_mode,
                        replaces_on_loss=self._sandbox.replaces_on_loss,
                    )
                    if failure is None:
                        raise
                    if (
                        request.call_key is not None
                        and failure.failure.code == TOOL_EXECUTION_INTERRUPTED_CODE
                    ):
                        await self._stop_interrupted_call(request.call_key)
                    return failure
        except WorkflowSandboxLostError as error:
            return build_sandbox_lost_failure(
                tool=request.name,
                retry_mode="retry_safe",
                replaces_on_loss=self._sandbox.replaces_on_loss,
                before_start=error.before_start,
            )
        except SandboxProvisioningError as error:
            return build_sandbox_provisioning_failure(error, tool=request.name)
        except _NoTemporaryDirectoryError:
            return _build_output_files_not_created_failure()
        except WorkflowSandboxCommandPreparationError as error:
            # Raised before the command started, so even an at-most-once call can be retried.
            return build_sandbox_command_preparation_failure(error, tool=request.name)
        except _HelperNotStartedError as error:
            # Staging a large request, or installing the helper, runs the same interpreter as
            # the helper.
            return _build_helper_not_started_failure(error.result)
        except Exception as error:
            if operation_may_have_run:
                # The helper run's own error, which the host let propagate.
                raise
            # Staging the request or installing the helper failed, so the helper never started.
            failure = self._calls.tool_failure(
                error,
                tool=request.name,
                retry_mode="retry_safe",
                replaces_on_loss=self._sandbox.replaces_on_loss,
            )
            if failure is None:
                raise
            return failure
        tool_result = self._tool_result(request, recovery.result)
        if recovery.notice is None:
            return tool_result
        return _with_notice(tool_result, recovery.notice)

    async def stop_call(self, call_key: str) -> running_calls.StopOutcome:
        """Stop the bash call `call_key` if its helper still runs it, and say what the stop did;
        see `sandbox_helpers.running_calls`. Raises when the stop could not run."""

        workspace = self._sandbox.workspace
        if workspace is None:
            raise WorkflowSandboxUnavailableError("No sandbox is configured")
        payload: dict[str, JsonValue] = {"workspace": workspace, "call_key": call_key}
        async with self._requests.command("stop_bash", payload, cwd=workspace) as command:
            with show_command_partial_results_at(None):
                result = await self._requests.execute(
                    SandboxExecuteRequest(
                        command=command,
                        operation_name=STOP_CALL_OPERATION_NAME,
                        arguments={},
                        cwd=workspace,
                        timeout_seconds=running_calls.STOP_MAX_SECONDS
                        + self._settings.transport_reserve_seconds,
                        retry_mode="retry_safe",
                    )
                )
        if result.exit_code != 0:
            raise RuntimeError(
                f"sandbox could not stop a bash call: exit code {result.exit_code}: "
                f"{stderr_tail(result.stderr) or '<empty stderr>'}"
            )
        stopped = ToolExecutionResultAdapter.validate_json(result.stdout)
        if not isinstance(stopped, ToolExecutionSucceeded):
            raise RuntimeError(
                f"sandbox could not stop a bash call: {stopped.failure.code}: "
                f"{stopped.failure.message}"
            )
        return _StoppedCall.model_validate(stopped.output).call

    async def _stop_interrupted_call(self, call_key: str) -> None:
        """Stop the bash call `call_key`, answered as interrupted: the worker that ran its helper
        was lost, and its command may still run, which nothing else would stop. Cancellation
        propagates; any other failure is logged, never raised, and leaves the command to its time
        limit."""

        try:
            outcome = await self.stop_call(call_key)
        # Any non-cancellation failure: the stop is a cleanup, and the call's answer must still go
        # back.
        except Exception as error:  # noqa: BLE001
            if is_cancelled_exception(error):
                raise
            logger.warning(
                "interrupted_bash_call_not_stopped",
                call_key=call_key,
                error_type=type(error).__name__,
                error=str(error),
            )
            return
        log = logger.warning if outcome == "killed" else logger.info
        log("interrupted_bash_call_stopped", call_key=call_key, outcome=outcome)

    def _tool_result(
        self, request: SandboxToolRequest, result: SandboxExecuteResult
    ) -> ToolExecutionResult:
        if result.exit_code != 0:
            if result.exit_code in _HELPER_NOT_STARTED_EXIT_CODES:
                return _build_helper_not_started_failure(result)
            if _created_no_output_files(result):
                return _build_output_files_not_created_failure()
            answer = _answer_at_host_limit(result)
            if answer is not None:
                return fail_invalid_image_data(answer)
            return _build_helper_exit_failure(
                result,
                retry_mode=request.retry_mode,
                unnamed_signal_exits=self._unnamed_signal_exits,
            )
        try:
            return fail_invalid_image_data(
                ToolExecutionResultAdapter.validate_json(result.stdout).model_copy(
                    update={"process_state_update": None}
                )
            )
        except ValueError as error:
            logger.warning(
                "Sandbox helper returned an invalid response",
                operation=request.operation,
                tool=request.name,
                error_type="SandboxHelperInvalidResponse",
            )
            return _build_helper_invalid_response_failure(error, retry_mode=request.retry_mode)

    async def _run_helper(
        self, request: SandboxToolRequest, execute_request: SandboxExecuteRequest
    ) -> SandboxExecuteResult:
        try:
            result = await self._requests.execute(execute_request)
        except (HelperInstallError, WorkflowSandboxCommandPreparationError) as error:
            # A command the host ran first could not start: the helper did not start either.
            not_started = _not_started_run(error)
            if not_started is None:
                raise
            result = not_started
        if result.exit_code != 0 and _answer_at_host_limit(result) is None:
            logger.warning(
                "Sandbox helper exited before reporting a result",
                exit_code=result.exit_code,
                operation=request.operation,
                tool=request.name,
                error_type="SandboxHelperExited",
                exhaustion=helper_run_exhaustion(result.exit_code, result.stderr),
                stderr_tail=stderr_tail(result.stderr),
            )
        return result

    async def _recover(
        self,
        request: SandboxToolRequest,
        execute_request: SandboxExecuteRequest,
        result: SandboxExecuteResult,
        *,
        mark: "_RecoveryMark",
    ) -> "_Recovery | ToolExecutionFailed":
        """Recover a sandbox that can no longer start processes, then run the call again.

        Only the helper's own signal that it did not start the call starts it (`recovery`). The
        sandbox's processes are stopped, then the call runs once more: it did not run, so even an
        at-most-once call may. When the reset fails, or the call fails the same way again, the
        sandbox and its files are kept and the call fails, saying what was tried. A passing peak,
        such as a build that briefly fills the process limit, may clear on its own, and a sandbox
        that cannot start processes cannot take a checkpoint either, so a replacement would lose
        anything its last checkpoint does not hold. Only when the reset cannot start, or stops
        none of the tools' processes and the call fails the same way again, for the call's own
        reason, in ``replace_after_fruitless_recoveries`` recoveries in a row, is the sandbox
        replaced: nothing the tools stop frees it, so it is lost already. A process's own
        open file limit is never reset: no other process holds it.
        """

        exhaustion = helper_run_exhaustion(result.exit_code, result.stderr)
        lost = self._lost_meanwhile(
            request,
            mark,
            may_have_run=exhaustion is None and not _created_no_output_files(result),
        )
        if lost is not None:
            return lost
        if exhaustion is None:
            # The helper started: the sandbox can start processes.
            self._streak.end(self._recoveries)
            return _Recovery(result, self._reset_meanwhile_notice(request, mark.resets))
        if exhaustion == "emfile":
            # The helper started, held back only by its own limit.
            self._streak.end(self._recoveries)
            record_unhealthy_sandbox(exhaustion, "open_file_limit")
            return _build_open_file_limit_failure(open_file_limit(result.stderr))
        if self._process_reset != "this_session":
            # A borrower, or a sandbox whose processes may not be stopped: only the Session that
            # owns a sandbox of its own frees it, so retrying this call would fail the same way.
            record_unhealthy_sandbox(exhaustion, "not_reset")
            return _build_not_recovered_here_failure(
                exhaustion, borrowed=self._process_reset == "owning_session"
            )
        report, recovery = await self._reset_processes(
            request,
            execute_request.cwd,
            exhaustion,
            mark=mark,
        )
        if isinstance(report, _Replaced):
            return self._lost(request, may_have_run=False)
        if isinstance(report, _ResetFailed):
            return _keep_sandbox(
                request,
                result,
                exhaustion,
                None,
                replaces=report.counts_toward_replacement,
            )
        # The helper did not start the operation, so even an at-most-once call may run again.
        self._retries_running += 1
        try:
            retried = await self._run_helper(request, execute_request)
        except BaseException:
            # Not the same sandbox full the same way: no streak goes on through this recovery.
            self._streak.end(recovery)
            raise
        finally:
            self._retries_running -= 1
        retried_exhaustion = helper_run_exhaustion(retried.exit_code, retried.stderr)
        lost = self._lost_meanwhile(
            request,
            mark,
            may_have_run=retried_exhaustion is None and not _created_no_output_files(retried),
        )
        if lost is not None:
            return lost
        if retried_exhaustion == "emfile":
            # A process's own limit, which no new sandbox frees either. The helper started, so no
            # streak goes on through this recovery.
            self._streak.end(recovery)
            record_unhealthy_sandbox(retried_exhaustion, "open_file_limit")
            return _build_open_file_limit_failure(open_file_limit(retried.stderr))
        if retried_exhaustion is not None:
            if report.stopped or retried_exhaustion != exhaustion:
                # Not the same sandbox full the same way: no streak goes on through this recovery.
                self._streak.end(recovery)
                return _keep_sandbox(request, retried, exhaustion, report, replaces=False)
            # The reset ran but found none of the tools' processes to stop, and the sandbox is as
            # full as before: nothing the tools stop frees it, as when the reset cannot start.
            streak = await self._count_fruitless_reset(request, exhaustion, recovery, mark=mark)
            if streak == "replaced":
                return self._lost(request, may_have_run=False)
            return _keep_sandbox(request, retried, exhaustion, report, replaces=streak == "counted")
        # The call ran: the sandbox can start processes again.
        self._streak.end(self._recoveries)
        record_unhealthy_sandbox(exhaustion, "retried")
        return _Recovery(retried, recovery_notice(exhaustion, report))

    async def _reset_processes(
        self,
        request: SandboxToolRequest,
        cwd: str,
        exhaustion: SandboxExhaustion,
        *,
        mark: "_RecoveryMark",
    ) -> "tuple[ProcessResetReport | _ResetFailed | _Replaced, int]":
        """Stop the sandbox's processes, or reuse the latest recovery another call made since this
        call started; return what the reset saw and stopped, that it failed, or that the sandbox
        was replaced, by this call or since it started; and the number of that recovery."""

        async with self._reset_lock:
            # A replacement since this call started wins over a later recovery in the new sandbox.
            if self._replaced_at > mark.recoveries:
                return _Replaced(), self._recoveries
            if self._recoveries != mark.recoveries and self._last_recovery is not None:
                return self._last_recovery, self._recoveries
            report = await self._run_process_reset(request, cwd, exhaustion)
            self._recoveries += 1
            if isinstance(report, ProcessResetReport):
                self._resets += 1
                self._last_reset = (exhaustion, report)
                if report.stopped:
                    # A reset that stopped nothing ends no streak: `_count_fruitless_reset`.
                    self._streak.end(self._recoveries)
                self._last_recovery = report
                return report, self._recoveries
            replace = self._replace_sandbox
            if replace is None:
                self._last_recovery = report
                return report, self._recoveries
            streak = self._count_unstartable(report.run, exhaustion)
            report = dataclasses.replace(report, counts_toward_replacement=streak == "counted")
            self._last_recovery = report
            if streak != "replace":
                return report, self._recoveries
            await self._replace(request, exhaustion, replace, cause="reset_not_started")
            return _Replaced(), self._recoveries

    def _lost_meanwhile(
        self, request: SandboxToolRequest, mark: "_RecoveryMark", *, may_have_run: bool
    ) -> ToolExecutionFailed | None:
        """The loss of a call whose sandbox was replaced since it started, or None.

        Whatever the call did there is gone. When it may have run, it may have done what a new
        sandbox does not undo, so the call keeps its own retry mode; when the helper says it did
        not start it, any call may run again."""

        if self._replaced_at <= mark.recoveries:
            return None
        return self._lost(request, may_have_run=may_have_run)

    def _lost(self, request: SandboxToolRequest, *, may_have_run: bool) -> ToolExecutionFailed:
        return build_sandbox_lost_failure(
            tool=request.name,
            retry_mode=request.retry_mode if may_have_run else "retry_safe",
            replaces_on_loss=self._sandbox.replaces_on_loss,
        )

    async def _count_fruitless_reset(
        self,
        request: SandboxToolRequest,
        exhaustion: SandboxExhaustion,
        recovery: int,
        *,
        mark: "_RecoveryMark",
    ) -> Literal["uncounted", "counted", "replaced"]:
        """Count a recovery whose reset stopped none of the tools' processes and left the sandbox
        as full, as one whose reset could not start; replace the sandbox when enough recoveries in
        a row did either. ``recovery`` is the number of the recovery whose reset the call used
        (`_ReplacementStreak`)."""

        async with self._reset_lock:
            if self._replaced_at > mark.recoveries:
                return "replaced"
            replace = self._replace_sandbox
            if replace is None:
                return "uncounted"
            streak = self._streak.count(recovery, self._sandbox_generation(), exhaustion)
            if streak == "uncounted":
                return streak
            if streak == "counted" or self._retries_running:
                # Another call's retry may yet show the sandbox can start processes.
                return "counted"
            await self._replace(request, exhaustion, replace, cause="reset_stopped_nothing")
            return "replaced"

    def _count_unstartable(
        self, run: SandboxExecuteResult, exhaustion: SandboxExhaustion
    ) -> Literal["uncounted", "counted", "replace"]:
        """Count a reset that could not start for the call's own exhaustion; return whether it
        did not count, counted toward a replacement, or did in enough recoveries in a row to
        replace the sandbox."""

        if host_command_exhaustion(run.exit_code, run.stderr) != exhaustion:
            self._streak.end(self._recoveries)
            return "uncounted"
        return self._streak.count(self._recoveries, self._sandbox_generation(), exhaustion)

    async def _replace(
        self,
        request: SandboxToolRequest,
        exhaustion: SandboxExhaustion,
        replace: Callable[[], Awaitable[bool]],
        *,
        cause: "_ReplacementCause",
    ) -> None:
        # Before the await: a call that started before the replacement reads it as lost.
        self._replaced_at = self._recoveries
        self._streak.end(self._recoveries)
        record_unhealthy_sandbox(exhaustion, "replaced")
        # Returns once the sandbox is forgotten; its delete goes on in the background. Not
        # released: it was already lost, or a replacement was already being provisioned.
        released = await replace()
        logger.warning(
            "sandbox_unhealthy_replaced",
            operation=request.operation,
            tool=request.name,
            exhaustion=exhaustion,
            cause=cause,
            released=released,
        )

    def _mark(self) -> "_RecoveryMark":
        return _RecoveryMark(recoveries=self._recoveries, resets=self._resets)

    def _reset_meanwhile_notice(self, request: SandboxToolRequest, resets: int) -> str | None:
        """Tell the model that another call's reset ran while this command ran: it may have
        stopped this command's processes too."""

        if request.operation != "bash" or self._resets == resets or self._last_reset is None:
            return None
        return reset_meanwhile_notice(*self._last_reset, resets=self._resets - resets)

    async def _run_process_reset(
        self, request: SandboxToolRequest, cwd: str, exhaustion: SandboxExhaustion
    ) -> "ProcessResetReport | _ResetFailed":
        settings = self._settings.recovery
        command = build_process_reset_command(settings)
        # One interpreter process that starts nothing itself: what a sandbox that cannot start
        # processes is most likely to still run. It may not start either, so it is tried again
        # after a pause.
        failed: _ResetFailed | None = None
        for attempt in range(1, settings.reset_attempts + 1):
            if attempt > 1:
                await asyncio.sleep(settings.reset_retry_delay_seconds)
            # Only an exit, a timeout's too, says the reset did not work in the sandbox. Any error
            # raised, such as a cancellation, a lost sandbox or a refused call, ends the call as it
            # would any sandbox call's, not as a failed reset.
            with show_command_partial_results_at(None):
                reset = await self._sandbox.execute(
                    SandboxExecuteRequest(
                        command=command,
                        operation_name=PROCESS_RESET_OPERATION_NAME,
                        arguments={},
                        cwd=cwd,
                        timeout_seconds=_HOST_STEP_TIMEOUT_SECONDS,
                        retry_mode="retry_safe",
                    )
                )
            report = _process_reset_report(reset)
            if report is None:
                logger.warning(
                    "sandbox_soft_reset_attempt_failed",
                    tool=request.name,
                    exhaustion=exhaustion,
                    attempt=attempt,
                    exit_code=reset.exit_code,
                    stderr_tail=stderr_tail(reset.stderr),
                )
                failed = _ResetFailed(reset)
                continue
            logger.warning(
                "sandbox_unhealthy_detected",
                tool=request.name,
                exhaustion=exhaustion,
                file_nr=report.file_nr,
                process_count=report.processes,
                top_open_files=[entry.model_dump() for entry in report.top_open_files],
            )
            logger.warning(
                "sandbox_soft_reset",
                tool=request.name,
                exhaustion=exhaustion,
                success=True,
                attempt=attempt,
                stopped=report.stopped,
                stopped_programs=[entry.model_dump() for entry in report.stopped_programs],
                not_permitted=report.not_permitted,
            )
            return report
        logger.warning(
            "sandbox_soft_reset",
            tool=request.name,
            exhaustion=exhaustion,
            success=False,
            attempt=settings.reset_attempts,
        )
        # The settings allow at least one attempt.
        assert failed is not None
        return failed


def _keep_sandbox(
    request: SandboxToolRequest,
    result: SandboxExecuteResult,
    exhaustion: SandboxExhaustion,
    report: ProcessResetReport | None,
    *,
    replaces: bool,
) -> ToolExecutionFailed:
    """Fail a call the reset could not recover, and keep the sandbox and its files. ``report``:
    what a reset that worked saw and stopped. ``replaces``: the reset could not start, or stopped
    nothing, for the call's own reason, and a later recovery replaces the sandbox if that keeps
    happening; else the Session frees it when it goes idle and releases it."""

    cause: _ReplacementCause = "reset_not_started" if report is None else "reset_stopped_nothing"
    logger.warning(
        "sandbox_unhealthy_not_recovered",
        tool=request.name,
        exhaustion=exhaustion,
        exit_code=result.exit_code,
        counts_toward_replacement=replaces,
        replacement_cause=cause if replaces else None,
    )
    record_unhealthy_sandbox(exhaustion, "failed")
    return build_tool_execution_failure(
        kept_notice(exhaustion, report, replaces=replaces),
        code="sandbox_helper_failed",
        details={"exhaustion": exhaustion, "exit_code": result.exit_code},
    )


_ReplacementCause = Literal["reset_not_started", "reset_stopped_nothing"]


class _ReplacementStreak:
    """Recoveries in a row that could not free the sandbox for one exhaustion, in one generation.

    Each change names the recovery it is about, numbered in the order the recoveries ran. One about
    a recovery older than the last change made changes nothing: calls that share a recovery, or
    finish after a later one, neither count it twice nor undo what a later recovery said. Ending
    the streak at a recovery also stops it from counting afterwards.
    """

    __slots__ = ("_at", "_count", "_counted", "_key", "_threshold")

    def __init__(self, threshold: int) -> None:
        self._threshold = threshold
        # The recovery of the last change, and whether that change counted it.
        self._at = 0
        self._counted = False
        self._key: tuple[int | None, SandboxExhaustion] | None = None
        self._count = 0

    def end(self, recovery: int) -> None:
        """No streak goes on through ``recovery``: a call ran, or the sandbox was freed."""

        if recovery < self._at:
            return
        self._at, self._counted, self._key, self._count = recovery, False, None, 0

    def count(
        self, recovery: int, generation: int | None, exhaustion: SandboxExhaustion
    ) -> Literal["uncounted", "counted", "replace"]:
        """Count ``recovery`` as one that could not free the sandbox; return whether it was too
        late to count, counted, or made enough in a row to replace the sandbox."""

        if recovery < self._at or (recovery == self._at and not self._counted):
            return "uncounted"
        if recovery == self._at:
            # Counted already, by another call that shares it.
            return "counted"
        key = (generation, exhaustion)
        self._count = self._count + 1 if self._key == key else 1
        self._at, self._counted, self._key = recovery, True, key
        return "counted" if self._count < self._threshold else "replace"


@dataclass(frozen=True, slots=True)
class _RecoveryMark:
    """How many recoveries, and how many resets among them, the route had made when a call
    started."""

    recoveries: int
    resets: int


@dataclass(frozen=True, slots=True)
class _ResetFailed:
    """The process reset did not work; ``run`` is its last attempt. ``counts_toward_replacement``:
    it could not start for the call's own exhaustion, and the sandbox is replaced if that keeps
    happening."""

    run: SandboxExecuteResult
    counts_toward_replacement: bool = False


@dataclass(frozen=True, slots=True)
class _Replaced:
    """The sandbox was replaced, by this call's recovery or since the call started."""


@dataclass(frozen=True, slots=True)
class _Recovery:
    """The helper run a call's result comes from, and what the model is told of a recovery."""

    result: SandboxExecuteResult
    notice: str | None = None


def _process_reset_report(result: SandboxExecuteResult) -> ProcessResetReport | None:
    if result.exit_code != 0:
        return None
    try:
        return ProcessResetReport.model_validate_json(result.stdout)
    except ValueError:
        return None


def _with_notice[ResultT: ToolExecutionResult](
    result: ResultT, notice: str, *, first: bool = False
) -> ResultT:
    """``result`` with ``notice`` where the model reads it, without changing its outcome.

    The model reads a result's content when it has some, in place of the rest. Otherwise a
    failure's message carries it, ``first`` before what the message says, and a success's output:
    at the end of a command's ``stderr``, as the helper's own notes are, or as ``notice``.
    """

    if result.content:
        block = core_protocol.TextContentBlock(text=notice)
        content = [block, *result.content] if first else [*result.content, block]
        return result.model_copy(update={"content": content})
    if isinstance(result, ToolExecutionFailed):
        message = (
            f"{notice} {result.failure.message}" if first else f"{result.failure.message} {notice}"
        )
        return result.model_copy(
            update={"failure": result.failure.model_copy(update={"message": message})}
        )
    output = result.output
    if isinstance(output, dict):
        stderr = output.get("stderr")
        if isinstance(stderr, str):
            noted = {**output, "stderr": f"{stderr}\n{notice}" if stderr else notice}
        else:
            noted = {**output, "notice": notice}
        return result.model_copy(update={"output": noted})
    if isinstance(output, str):
        return result.model_copy(update={"output": f"{output}\n{notice}" if output else notice})
    return result.model_copy(update={"content": [core_protocol.TextContentBlock(text=notice)]})


class _SandboxCommandPort(Protocol):
    @property
    def is_ready(self) -> bool: ...

    @property
    def replacement_pending(self) -> bool: ...

    async def execute(
        self,
        request: SandboxExecuteRequest,
    ) -> SandboxExecuteResult: ...


class HelperRequestTransport:
    """Run helper commands in one sandbox, installing the helper there when it is missing.

    The helper source goes to a sandbox once, with the install command; each helper run then
    sends only its operation and request. A sandbox that lost the helper, for example one
    replaced or restored from a checkpoint, gets it again at its next run.

    Linux caps a single command-line argument at 128 KiB, and some hosts pass the
    whole command as one `bash -c` argument, so a request is inline only while the
    whole helper command fits `HELPER_COMMAND_BUDGET_BYTES`; a larger one is streamed
    into a private file instead. The file lives as long as the `command()` block, so a
    retried helper run reads it again; it is removed when the block exits.
    """

    def __init__(self, sandbox: _SandboxCommandPort, *, calls: SandboxCalls) -> None:
        self._sandbox = sandbox
        self._helper_command = build_helper_run_command()
        self._calls = calls
        # Verified here, so a helper source that does not match its digest fails the Session open,
        # not a tool call.
        _encoded_helper_archive()
        # Calls of this transport that find no helper at the same time install it once; another
        # transport on the same sandbox may install concurrently, and the install tolerates that.
        self._install_lock = asyncio.Lock()
        self._installs = 0

    async def execute(self, request: SandboxExecuteRequest) -> SandboxExecuteResult:
        """Run one helper command; when the sandbox has no helper, install it and run it again.

        A run that finds no helper, or a damaged one, exits before the operation starts, so
        running it again is safe, even for an at-most-once call. Calls that find no helper at
        the same time install it once when that install succeeds; after a failed install, each
        waiting call tries its own. An install that fails raises `HelperInstallError`: the
        operation did not run. The host installs a second time, since another install of the
        same helper can replace a damaged copy while this run reads it; a helper still not found
        then raises `_HelperNotInstalledError`.
        """

        # Read before the run: a run that started before another call's install runs again
        # without installing.
        installs = self._installs
        result = await self._sandbox.execute(request)
        for _ in range(_HELPER_INSTALL_ATTEMPTS):
            if not _found_no_helper(result):
                return result
            async with self._install_lock:
                # Another call installed the helper after this run started: run again first.
                if self._installs == installs:
                    await self._install(request.cwd)
                    self._installs += 1
            installs = self._installs
            result = await self._sandbox.execute(request)
        if _found_no_helper(result):
            stderr = result.stderr[: sandbox_helpers.MAX_PROCESS_OUTPUT_BYTES].strip()
            raise _HelperNotInstalledError(
                "sandbox could not run its tool helper once installed; the sandbox must "
                f"keep its files between commands: {stderr}"
            )
        return result

    async def _install(self, cwd: str) -> None:
        try:
            plan = _helper_install_plan(staging_name_factory=self._calls.request_file_name)
            # The install asks the helper for no frames, whatever the run it serves asked.
            with show_command_partial_results_at(None):
                step_0_started = False
                cancelled = False
                try:
                    for index, command in enumerate(plan.steps):
                        if index == 0:
                            step_0_started = True
                        await self._run_host_step(
                            command,
                            cwd,
                            operation_name=HELPER_INSTALL_OPERATION_NAME,
                            purpose="install its tool helper",
                            refused_exit_code=_INSTALL_FAILED_EXIT_CODE,
                        )
                except BaseException as error:
                    if is_cancelled_exception(error) or not isinstance(error, Exception):
                        cancelled = True
                    raise
                finally:
                    if plan.cleanup is not None and step_0_started and not cancelled:
                        await self._cleanup_staged_install(plan.cleanup, cwd)
        except (_HelperNotStartedError, _HelperNotInstalledError) as error:
            raise HelperInstallError(error, run=error.result) from None
        except Exception as error:
            raise HelperInstallError(error) from None

    async def _cleanup_staged_install(self, command: str, cwd: str) -> None:
        if self._sandbox.replacement_pending or not self._sandbox.is_ready:
            # The file is gone with a lost generation, or was never written because provisioning
            # failed. Cleanup must not create a sandbox.
            return
        # Best effort: the file sits in the sandbox's temporary directory.
        try:
            await self._run_host_step(
                command,
                cwd,
                operation_name=HELPER_INSTALL_OPERATION_NAME,
                purpose="remove staged tool helper archive",
            )
        except Exception as error:
            if is_cancelled_exception(error) or not (
                is_activity_error(error) or isinstance(error, RuntimeError)
            ):
                raise

    @contextlib.asynccontextmanager
    async def command(
        self, operation: str, payload: dict[str, JsonValue], *, cwd: str
    ) -> AsyncIterator[str]:
        """Yield the helper command for `payload`, staging the request if needed.

        A failure while staging raises before the block runs, so callers can tell
        it from a failure of the helper run itself.
        """

        encoded = encode_helper_request(payload)
        prefix = f"{self._helper_command} {shlex.quote(operation)}"
        inline = f"{prefix} --request-base64 {encoded}"
        if len(inline.encode()) <= HELPER_COMMAND_BUDGET_BYTES:
            yield inline
            return
        name = self._calls.request_file_name()
        try:
            # Staging reads no exhaustion from its exit: a sandbox that cannot start it fails as a
            # loss, which its owner answers by replacing it.
            with recovering_unstartable_commands(False):
                path = await self._store_request(name, encoded, cwd)
            yield f"{prefix} --request-file {shlex.quote(path)}"
        finally:
            await self._remove_request(name, cwd)

    async def _store_request(self, name: str, encoded: str, cwd: str) -> str:
        """Stream a large request into a private sandbox file and return its path.

        The host names the file, so a retried step rewrites the same file and a
        failed one can still be removed by name. Staging commands do not carry the
        helper source, so each chunk fills what is left of the command budget.
        """

        first = encoded[: _staging_chunk_bytes(_CREATE_REQUEST_FILE, name)]
        created = await self._run_request_step(
            _python_command(_CREATE_REQUEST_FILE, name, first), cwd
        )
        path = created.stdout.strip()
        if not path:
            raise WorkflowSandboxCommandPreparationError(
                "sandbox could not store a tool request: no file path returned"
            )
        # Size every later chunk for the longest offset, so the chunks do not shift.
        chunk_bytes = _staging_chunk_bytes(_WRITE_REQUEST_CHUNK, name, str(len(encoded)))
        for offset in range(len(first), len(encoded), chunk_bytes):
            chunk = encoded[offset : offset + chunk_bytes]
            await self._run_request_step(
                _python_command(_WRITE_REQUEST_CHUNK, name, str(offset), chunk), cwd
            )
        return path

    async def _remove_request(self, name: str, cwd: str) -> None:
        if self._sandbox.replacement_pending or not self._sandbox.is_ready:
            # The file is gone with a lost generation, or was never written because provisioning
            # failed. Cleanup must not create a sandbox.
            return
        # Best effort: the file sits in the sandbox's temporary directory.
        try:
            await self._run_request_step(_python_command(_REMOVE_REQUEST_FILE, name), cwd)
        except Exception as error:
            if is_cancelled_exception(error) or not (
                is_activity_error(error) or isinstance(error, RuntimeError)
            ):
                raise

    async def _run_request_step(self, command: str, cwd: str) -> SandboxExecuteResult:
        return await self._run_host_step(
            command,
            cwd,
            operation_name="sandbox_helper.store_request",
            purpose="store a tool request",
        )

    async def _run_host_step(
        self,
        command: str,
        cwd: str,
        *,
        operation_name: str,
        purpose: str,
        refused_exit_code: int | None = None,
    ) -> SandboxExecuteResult:
        """Run a step that prepares a helper run; raise when it fails, as the run cannot start.

        An exit with `refused_exit_code` raises `_HelperNotInstalledError`, not retryable.
        """

        result = await self._sandbox.execute(
            SandboxExecuteRequest(
                command=command,
                operation_name=operation_name,
                arguments={},
                cwd=cwd,
                timeout_seconds=_HOST_STEP_TIMEOUT_SECONDS,
                retry_mode="retry_safe",
            )
        )
        if result.exit_code in _HELPER_NOT_STARTED_EXIT_CODES:
            raise _HelperNotStartedError(result)
        if _created_no_output_files(result):
            raise _NoTemporaryDirectoryError(result)
        if result.exit_code != 0:
            stderr = result.stderr[: sandbox_helpers.MAX_PROCESS_OUTPUT_BYTES]
            message = (
                f"sandbox could not {purpose}: "
                f"exit code {result.exit_code}: {stderr or '<empty stderr>'}"
            )
            if result.exit_code == refused_exit_code:
                # The next attempt would be refused the same way.
                raise _HelperNotInstalledError(message, result=result)
            raise WorkflowSandboxCommandPreparationError(message)
        return result


class SandboxTools:
    """Bind every Core filesystem built-in to one managed sandbox."""

    def __init__(
        self,
        sandbox: ReplacementAwareSandboxPort,
        settings: SandboxTransportSettings | None = None,
        bash_guard: BashCommandGuard | None = None,
        reads_partial_results: bool = False,
        command_environment: core_protocol.CommandEnvironment | None = None,
        *,
        calls: SandboxCalls,
        process_reset: ProcessReset = "none",
        replace_sandbox: Callable[[], Awaitable[bool]] | None = None,
        sandbox_generation: Callable[[], int | None] | None = None,
        unnamed_signal_exits: bool = False,
        runtime_folders: tuple[str, ...] = (),
    ) -> None:
        resolved_settings = settings or SandboxTransportSettings()
        helper = SandboxHelperRoute(
            sandbox,
            resolved_settings,
            reads_partial_results=reads_partial_results,
            command_environment=command_environment,
            calls=calls,
            process_reset=process_reset,
            replace_sandbox=replace_sandbox,
            sandbox_generation=sandbox_generation,
            unnamed_signal_exits=unnamed_signal_exits,
            runtime_folders=runtime_folders,
        )
        self._handlers = build_sandbox_tool_handlers(helper, bash_guard=bash_guard)
        self._filesystem = SandboxFilesystemHandler(helper)

    @property
    def handlers(
        self,
    ) -> dict[core_protocol.RuntimeBuiltinToolName, BuiltinToolHandler]:
        return dict(self._handlers)

    @property
    def filesystem(self) -> SandboxFilesystemHandler:
        return self._filesystem


HELPER_COMMAND_PREFIX = "python3 -I -S -c "
"""How every helper command the host sends to the sandbox starts, its script quoted after it.

`-I -S`: the sandbox's `python3` may be a project's, so the helper loads nothing from the
workspace, the environment or that interpreter's packages, only the standard library and the
helper's own directories. A sandbox that runs the helpers on an interpreter of its own, in
place of the image's ``python3``, replaces this prefix: see `helper_command_on`.
"""

IMAGE_HARNESS_DIRECTORY = "/opt/mistralai-vibe-harness"
"""Where a sandbox image installs the harness, so the helper runs with no install:
`pip install --no-deps --target /opt/mistralai-vibe-harness mistralai-vibe-harness==<version>`.

The image's helper runs only at the harness version the worker runs; any other gets this
version installed in the sandbox's temporary directory.
"""


@functools.cache
def build_helper_run_command() -> str:
    """Build the command that runs the helper installed in the sandbox; the operation and its
    request follow it.

    It assumes the helper is there and imports it, so the command stays under 1 KiB. It
    runs the first helper whose `BUNDLE_DIGEST` is this host's, the same sources, in this order:

    - The one in the interpreter's own packages, when the interpreter is one a sandbox names
      for the helper. The local host names the worker's with the directory its harness is in,
      so it stops here and never reaches the places below (see `helper_command_on`). The
      image's `python3` loads no packages of its own.
    - The one the image installed in `IMAGE_HARNESS_DIRECTORY`.
    - Otherwise the copy this host installed in the sandbox's temporary directory. Nothing
      checks who else can write there, so on a host shared with other OS users that directory
      can hold code another user planted before any install; keeping them out is the
      sandbox's job (see `_HELPER_HOME`).

    A sandbox with neither, or with a copy that lost a file the call loads, exits with
    `installed_helper.NOT_INSTALLED_EXIT_CODE` before the operation starts; the local host's
    run of the worker's own copy exits 126 instead and says to restart the worker (see
    `helper_command_on`).
    """

    return _python_command(_helper_home_script() + _run_helper_script())


_HELPER_IMAGE_PRESENT_MARKER = "__sandbox_helper_image_present__"


@dataclass(frozen=True)
class _HelperInstallPlan:
    steps: tuple[str, ...]
    cleanup: str | None


@functools.cache
def _encoded_helper_archive() -> str:
    """Read, verify, and compress the helper sources once per process.

    Reading, checking and compressing the helper sources takes about 30 ms, inside the Workflow
    task.
    """

    bundle = sandbox_helpers.source_bundle()
    if sandbox_helpers.compute_bundle_digest(bundle) != sandbox_helpers.BUNDLE_DIGEST:
        raise RuntimeError("sandbox helper source does not match its declared digest")
    return sandbox_helpers.encode_source_archive(bundle)


@functools.cache
def _helper_install_command_prefix() -> str:
    return _python_command(_helper_home_script() + _INSTALL_HELPER) + " "


def _helper_install_plan(
    *,
    staging_name: str | None = None,
    staging_name_factory: Callable[[], str] | None = None,
) -> _HelperInstallPlan:
    """Build the command(s) that install the helper source within `HELPER_COMMAND_BUDGET_BYTES`.

    When the whole install command fits the budget, it runs inline as one step with no cleanup.
    Otherwise the compressed archive is streamed into a private temporary file in chunks, each
    step fitting the budget, and the final step installs from that file (plus any remaining tail
    bytes) before the host removes the staged file.
    """

    encoded = _encoded_helper_archive()
    install_script = _helper_home_script() + _INSTALL_HELPER
    inline = _python_command(install_script, encoded)
    if len(inline.encode()) <= HELPER_COMMAND_BUDGET_BYTES:
        return _HelperInstallPlan(steps=(inline,), cleanup=None)

    name = (
        staging_name
        if staging_name is not None
        else (
            staging_name_factory()
            if staging_name_factory is not None
            else f"helper-archive-{secrets.token_hex(16)}"
        )
    )
    final_base = _python_command(install_script, "--file", name)
    if len(final_base.encode()) > HELPER_COMMAND_BUDGET_BYTES:
        raise WorkflowSandboxCommandPreparationError(
            "sandbox helper install command exceeds command budget"
        )
    tail_room = max(0, HELPER_COMMAND_BUDGET_BYTES - len(final_base.encode()) - 1)
    first_room = _staging_chunk_bytes(_CREATE_REQUEST_FILE, name)
    steps = [_python_command(_CREATE_REQUEST_FILE, name, encoded[:first_room])]
    offset = min(first_room, len(encoded))
    if len(encoded) - offset > tail_room:
        chunk_room = _staging_chunk_bytes(_WRITE_REQUEST_CHUNK, name, str(len(encoded)))
        while len(encoded) - offset > tail_room:
            steps.append(
                _python_command(
                    _WRITE_REQUEST_CHUNK,
                    name,
                    str(offset),
                    encoded[offset : offset + chunk_room],
                )
            )
            offset += chunk_room
    if offset < len(encoded):
        steps.append(_python_command(install_script, "--file", name, encoded[offset:]))
    else:
        steps.append(final_base)
    cleanup = _python_command(_REMOVE_REQUEST_FILE, name)
    if len(cleanup.encode()) > HELPER_COMMAND_BUDGET_BYTES:
        raise WorkflowSandboxCommandPreparationError(
            "sandbox helper install command exceeds command budget"
        )
    return _HelperInstallPlan(steps=tuple(steps), cleanup=cleanup)


def build_helper_install_commands(*, staging_name: str | None = None) -> tuple[str, ...]:
    """Build the command(s) that install the helper source in the sandbox, each within
    `HELPER_COMMAND_BUDGET_BYTES`."""

    plan = _helper_install_plan(staging_name=staging_name)
    if plan.cleanup is not None:
        return (*plan.steps, plan.cleanup)
    return plan.steps


@functools.cache
def build_helper_image_check_command() -> str:
    """Build the POSIX shell command that checks whether the image already ships this host's
    helper version in `IMAGE_HARNESS_DIRECTORY`.

    When the image's helper carries this host's `BUNDLE_DIGEST`, it prints
    `_HELPER_IMAGE_PRESENT_MARKER` on its own line. It always exits 0, and is one shell group so
    a command chained before it with `&&` keeps its own failure.
    """

    # The line the wheel's build stamps in the image's copy (see `_bundle.build_digest_update`).
    image_helper = f"{IMAGE_HARNESS_DIRECTORY}/mistralai/vibe/harness/sandbox_helpers/__init__.py"
    image_digest = f'BUNDLE_DIGEST = "{sandbox_helpers.BUNDLE_DIGEST}"'
    return (
        f"{{ grep -qsF {shlex.quote(image_digest)} {shlex.quote(image_helper)} 2>/dev/null"
        f" && printf '\\n%s\\n' {shlex.quote(_HELPER_IMAGE_PRESENT_MARKER)} || true; }}"
    )


async def preinstall_helper(
    run: Callable[[str], Awaitable[int]],
    *,
    image_check_stdout: str | None = None,
) -> bool:
    """Install the helper while a provider readies a new sandbox, unless the image already ships
    this host's version.

    Pass the stdout of `build_helper_image_check_command()` as `image_check_stdout` to skip the
    install when the image already has this digest. Each install step is passed to `run`, which
    returns its exit code. Preinstall is best-effort: a non-zero exit stops the preinstall and
    returns `False`, and a non-cancellation `Exception` logs a warning, stops the preinstall, and
    returns `False` so sandbox creation continues and the first tool call installs the helper on
    demand. Cancellation (`BaseException` such as `asyncio.CancelledError`, or a Temporal
    cancelled `ActivityError`) still propagates without running remote cleanup. Staged-file
    cleanup runs whenever step 0 started (unless cancelled) and suppresses non-cancellation
    `Exception`s. Returns `True` when all install steps exited 0.
    """

    if _HELPER_IMAGE_PRESENT_MARKER in (image_check_stdout or "").splitlines():
        return False
    plan = _helper_install_plan()
    step_0_started = False
    cancelled = False
    try:
        for index, command in enumerate(plan.steps):
            if index == 0:
                step_0_started = True
            exit_code = await run(command)
            if exit_code != 0:
                return False
        return True
    except BaseException as error:
        if is_cancelled_exception(error) or not isinstance(error, Exception):
            cancelled = True
            raise
        logger.warning(
            "Sandbox helper preinstall failed; the first tool call will install it",
            error_type=type(error).__name__,
            exc_info=error,
        )
        return False
    finally:
        if plan.cleanup is not None and step_0_started and not cancelled:
            try:
                await run(plan.cleanup)
            except Exception as error:
                if is_cancelled_exception(error):
                    raise


def _helper_home_script() -> str:
    digest = sandbox_helpers.BUNDLE_DIGEST.removeprefix(_DIGEST_PREFIX)[:_HELPER_DIGEST_HEX_DIGITS]
    return _HELPER_HOME + f'digest = "{digest}"\nhome = os.path.join(base, digest)\n'


_OUTPUT_FILES_NOT_CREATED_MESSAGE = json.dumps(sandbox_helpers.OUTPUT_FILES_NOT_CREATED_MESSAGE)
_TEMPORARY_DIRECTORY = f"""
import os, sys, tempfile
try:
    tmp = tempfile.gettempdir()
except OSError:
    sys.stderr.write({_OUTPUT_FILES_NOT_CREATED_MESSAGE} + "\\n")
    raise SystemExit({sandbox_helpers.OUTPUT_FILES_NOT_CREATED_EXIT_CODE})
"""

# Names the helper's directory in the sandbox's temporary directory. `base` is one directory per
# sandbox user. Neither the install nor a run checks who else may write there: code that runs as
# the sandbox user can change the helper anyway, so keeping other OS users out is the sandbox's
# job, as with a private `TMPDIR` on a shared host. `home` is one directory per helper digest
# (its first `_HELPER_DIGEST_HEX_DIGITS` hex digits), so each helper version gets its own. An
# install never removes another version's copy: a worker of an earlier build may still run it in
# the same sandbox. On Windows, `os.getuid` does not exist and `base` has no user suffix.
# The file tools never reach `base`: `path_policy.helper_folder` names the same folder.
_HELPER_HOME = (
    _TEMPORARY_DIRECTORY
    + f"""\
uid = os.getuid() if hasattr(os, "getuid") else None
base = os.path.join(tmp, "{HELPER_FOLDER_NAME}" + ("" if uid is None else f"-{{uid}}"))
"""
)

# 64 bits of the digest tell helper versions apart; the command sends no more of it.
_HELPER_DIGEST_HEX_DIGITS = 16
_DIGEST_PREFIX = "sha256:"

_HELPER_INSTALL_ATTEMPTS = 2

HELPER_INSTALL_OPERATION_NAME = "sandbox_helper.install"
"""The `operation_name` of the command that installs the helper in the sandbox."""

STOP_CALL_OPERATION_NAME = "sandbox_helper.stop_bash"
"""The `operation_name` of the command that stops a bash call whose result has no reader."""


class _StoppedCall(RuntimeModel):
    """The output of the helper's `stop_bash` operation."""

    call: running_calls.StopOutcome


# Python's exit when the install itself fails, as on a full disk: the next install would fail
# the same way. A timeout or a kill exits with another code,
# and a later install can succeed.
_INSTALL_FAILED_EXIT_CODE = 1
# Exit code when a staged temporary file vanished between steps (for example, because another
# call replaced the sandbox mid-install). Distinct from `_INSTALL_FAILED_EXIT_CODE`,
# `_HELPER_NOT_STARTED_EXIT_CODES`, and `OUTPUT_FILES_NOT_CREATED_EXIT_CODE` so `_run_host_step`
# raises retryable `WorkflowSandboxCommandPreparationError` instead of `_HelperNotInstalledError`.
_STAGED_FILE_MISSING_EXIT_CODE = 6


class _HelperNotInstalledError(WorkflowSandboxCommandPreparationError):
    """The helper cannot run in this sandbox, and later calls would fail the same way.

    The install itself failed (exit 1, as on a full disk), or a run
    still found no helper after each install.
    """

    retryable = False

    def __init__(self, message: str, *, result: SandboxExecuteResult | None = None) -> None:
        super().__init__(message)
        self.result = result


class _NoTemporaryDirectoryError(WorkflowSandboxCommandPreparationError):
    """A command the host ran before the helper found no usable temporary directory in the
    sandbox: the helper run it served did not start, and later ones would fail the same way."""

    retryable = False

    def __init__(self, result: SandboxExecuteResult) -> None:
        super().__init__("sandbox has no usable temporary directory")
        self.not_started = result


class HelperInstallError(Exception):
    """Installing the helper failed, so the helper run it served did not start.

    `cause` is the install's own error, and `run` the install's exit when it ended with one. A
    caller maps it as a failure before the run: even an at-most-once call did not run.
    """

    def __init__(self, cause: Exception, *, run: SandboxExecuteResult | None = None) -> None:
        super().__init__(str(cause))
        self.cause = cause
        self.run = run


def _not_started_run(
    error: HelperInstallError | WorkflowSandboxCommandPreparationError,
) -> SandboxExecuteResult | None:
    """The exit of a helper that did not start its operation because a command the host ran
    first could not start in the sandbox, or None."""

    if isinstance(error, HelperInstallError):
        run = error.run
        exhaustion = None if run is None else host_command_exhaustion(run.exit_code, run.stderr)
        if exhaustion is not None:
            return SandboxExecuteResult(
                exit_code=sandbox_helpers.COMMAND_NOT_STARTED_EXIT_CODE,
                stdout="",
                stderr=not_started_stderr(exhaustion, "the helper install"),
            )
        if not isinstance(error.cause, WorkflowSandboxCommandPreparationError):
            return None
        error = error.cause
    return error.not_started


# Tries the interpreter's own packages, then the image's harness directory, and runs the first
# helper that carries this digest. Each miss forgets every `mistralai` module it imported and
# the directory it added, so the next place's packages load from there alone. Then any failure
# before the operation starts counts as no helper: a missing or broken copy.
# TODO: an image copy that lost `sandbox_helpers/processes/` matches the digest here, so a
# `process_*` call runs 3 times and installs twice, then fails with a message that names the
# wrong cause.
# `installed.run` then loads what the operation imports later, so a copy that lost one of those
# files fails before the operation starts too.
# A double-quoted literal: the script goes in single quotes on the shell command line.
_NOT_INSTALLED_MESSAGE = json.dumps(installed_helper.NOT_INSTALLED_MESSAGE)


def _run_helper_script() -> str:
    start = len(_DIGEST_PREFIX)
    return f"""
for place in [], [{json.dumps(IMAGE_HARNESS_DIRECTORY)}]:
    sys.path[:0] = place
    try:
        from mistralai.vibe.harness.sandbox_helpers import BUNDLE_DIGEST, installed
        if BUNDLE_DIGEST[{start}:{start + _HELPER_DIGEST_HEX_DIGITS}] == digest:
            break
    except Exception:
        pass
    del sys.path[: len(place)]
    for name in [n for n in sys.modules if n.split(".")[0] == "mistralai"]:
        del sys.modules[name]
else:
    try:
        sys.path.insert(0, home)
        from mistralai.vibe.harness.sandbox_helpers import installed
    except Exception as error:
        sys.stderr.write({_NOT_INSTALLED_MESSAGE} + f" in {{home}}: {{error}}\\n")
        raise SystemExit({installed_helper.NOT_INSTALLED_EXIT_CODE})
raise SystemExit(installed.run())
"""


# Keeps `home` when its files are the sources it carries.
# Otherwise writes them into a new directory and renames it to `home`, so a run never finds a
# partial helper; a damaged `home` is moved aside first. When another install of the same digest
# renamed first, its copy wins.
_INSTALL_HELPER = f"""
import base64, contextlib, json, shutil, zlib
from pathlib import Path
os.makedirs(base, 0o700, exist_ok=True)
if sys.argv[1] == "--file":
    try:
        staged = Path(tmp, sys.argv[2]).read_text(encoding="ascii")
    except FileNotFoundError as error:
        sys.stderr.write(f"{{error}}\\n")
        raise SystemExit({_STAGED_FILE_MISSING_EXIT_CODE})
    encoded = staged + (sys.argv[3] if len(sys.argv) > 3 else "")
else:
    encoded = sys.argv[1]
sources = json.loads(zlib.decompress(base64.urlsafe_b64decode(encoded)))
def intact():
    try:
        return all(Path(home, p).read_bytes() == s.encode() for p, s in sources.items())
    except OSError:
        return False
if not intact():
    staging = tempfile.mkdtemp(dir=base)
    damaged = None
    try:
        for relative_path, source in sources.items():
            path = Path(staging, relative_path)
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(source.encode())
        if os.path.lexists(home) and not intact():
            damaged = tempfile.mkdtemp(dir=base)
            with contextlib.suppress(FileNotFoundError):
                os.rename(home, os.path.join(damaged, "helper"))
        try:
            os.rename(staging, home)
        except OSError:
            if not intact():
                raise
    finally:
        shutil.rmtree(staging, ignore_errors=True)
        if damaged is not None:
            shutil.rmtree(damaged, ignore_errors=True)
"""


def _created_no_output_files(result: SandboxExecuteResult) -> bool:
    return (
        result.exit_code == sandbox_helpers.OUTPUT_FILES_NOT_CREATED_EXIT_CODE
        and sandbox_helpers.OUTPUT_FILES_NOT_CREATED_MESSAGE in result.stderr
    )


def _found_no_helper(result: SandboxExecuteResult) -> bool:
    # The message as well as the code: running a command again after its operation ran would
    # repeat an at-most-once call.
    return (
        result.exit_code == installed_helper.NOT_INSTALLED_EXIT_CODE
        and installed_helper.NOT_INSTALLED_MESSAGE in result.stderr
    )


HELPER_COMMAND_BUDGET_BYTES = 120 * 1024
"""The longest command the host sends to the sandbox, in bytes.

Linux caps a single argument at 128 KiB, and some hosts pass the whole command as one
`bash -c` argument. The budget leaves room under that cap for whatever the host wraps
around the command. Both a tool request and the helper install run inline only while
the whole command fits; otherwise each is streamed into a private temporary file with
staging commands that also fit.
"""

_HOST_STEP_TIMEOUT_SECONDS = 30

# Creates (or, on a retry, truncates) the named file in the temporary directory,
# readable only by the sandbox user, writes the first chunk of a request and
# prints its path.
_CREATE_REQUEST_FILE = (
    _TEMPORARY_DIRECTORY
    + """\
path = os.path.join(tmp, sys.argv[1])
flags = os.O_WRONLY | os.O_CREAT | os.O_TRUNC | getattr(os, "O_NOFOLLOW", 0)
with os.fdopen(os.open(path, flags, 0o600), "w", encoding="ascii") as handle:
    handle.write(sys.argv[2])
sys.stdout.write(path)
"""
)

_REMOVE_REQUEST_FILE = """
import contextlib, os, sys, tempfile
with contextlib.suppress(FileNotFoundError):
    os.unlink(os.path.join(tempfile.gettempdir(), sys.argv[1]))
"""

# Writes one later chunk at its offset in the named temporary file, so a retried step does not
# duplicate it.
_WRITE_REQUEST_CHUNK = (
    _TEMPORARY_DIRECTORY
    + f"""\
path = os.path.join(tmp, sys.argv[1])
flags = os.O_RDWR | getattr(os, "O_NOFOLLOW", 0)
try:
    fd = os.open(path, flags)
except FileNotFoundError as error:
    sys.stderr.write(f"{{error}}\\n")
    raise SystemExit({_STAGED_FILE_MISSING_EXIT_CODE})
with os.fdopen(fd, "r+", encoding="ascii") as handle:
    handle.seek(int(sys.argv[2]))
    handle.write(sys.argv[3])
"""
)


# Stops the processes the tools' commands started, those whose environment holds `marker`, and
# prints a `ProcessResetReport`: what the sandbox held before, and what it stopped. It sends
# SIGTERM, and SIGKILL after `grace` seconds to those still running, then does the same to those
# started meanwhile. That includes the commands of the other calls and Sessions that share the
# sandbox: they cannot run either. It opens one file at a time and starts no process, so it can
# run where nothing else starts.
_RESET_PROCESSES = """
import errno, json, os, signal, sys, time
config = json.loads(sys.argv[1])
proc, marker = config["proc"], config["marker"].encode()
sent, refused = set(), set()
fatal = {getattr(errno, name) for name in config["fatal"]}
def readable(error):
    # Still full: fail, so that the host tries again or replaces the sandbox.
    if error.errno in fatal:
        raise error
def read(path):
    try:
        with open(path, "rb") as handle:
            return handle.read()
    except OSError as error:
        readable(error)
        return None
def scan():
    found = {}
    for name in os.listdir(proc):
        stat = read(proc + "/" + name + "/stat") if name.isdigit() else None
        if stat:
            head, _, tail = stat.rpartition(b")")
            program = head.partition(b"(")[2].decode(errors="replace")
            found[int(name)] = (tail.split()[0] == b"Z", program)
    return found
def marked(pid):
    return marker in (read(proc + "/" + str(pid) + "/environ") or b"").split(b"\\0")
def targets(found):
    kept = (1, os.getpid())
    return [pid for pid, (dead, _) in found.items() if not (dead or pid in kept) and marked(pid)]
def running(pid):
    stat = read(proc + "/" + str(pid) + "/stat")
    return bool(stat) and stat.rpartition(b")")[2].split()[0] != b"Z"
def stop(pids, number):
    for pid in pids:
        try:
            os.kill(pid, number)
            sent.add(pid)
        except ProcessLookupError:
            pass
        except PermissionError:
            refused.add(pid)
def wait(pids):
    deadline = time.monotonic() + config["grace"]
    while time.monotonic() < deadline and any(running(pid) for pid in pids if pid in sent):
        time.sleep(0.05)
def end(pids):
    stop(pids, signal.SIGTERM)
    wait(pids)
    stop([pid for pid in pids if pid in sent and running(pid)], signal.SIGKILL)
    wait(pids)
def open_files(pid):
    try:
        return len(os.listdir(proc + "/" + str(pid) + "/fd"))
    except OSError as error:
        readable(error)
        return None
file_nr = read(proc + "/sys/fs/file-nr")
before = scan()
files = [(count, pid) for pid in before if (count := open_files(pid)) is not None]
first = targets(before)
end(first)
after = scan()
end([pid for pid in targets(after) if pid not in before])
counts = {}
for pid in sent:
    program = (before.get(pid) or after[pid])[1]
    counts[program] = counts.get(program, 0) + 1
print(json.dumps({
    "file_nr": [int(value) for value in file_nr.split()] if file_nr else None,
    "processes": len(before),
    "top_open_files": [
        {"pid": pid, "program": before[pid][1], "open_files": count}
        for count, pid in sorted(files, reverse=True)[: config["top"]]
    ],
    "stopped": len(sent),
    "stopped_programs": [
        {"program": program, "count": count}
        for program, count in sorted(counts.items(), key=lambda item: -item[1])[: config["named"]]
    ],
    "not_permitted": len(refused),
}))
"""


# The errors on which the reset fails instead of skipping the file it could not read: the sandbox
# is still full, and a partial view would stop too few processes.
_RESET_FATAL_ERRORS = ("ENFILE", "EMFILE", "ENOMEM")


def build_process_reset_command(settings: SandboxRecoverySettings, *, proc: str = "/proc") -> str:
    """Build the command that stops the processes the tools' commands started in the sandbox, and
    prints a ``ProcessResetReport``.

    ``proc`` is where it reads the processes: ``/proc`` in a Linux sandbox.
    """

    config = {
        "proc": proc,
        "marker": f"{COMMAND_MARKER_ENV}=1",
        "grace": settings.stop_grace_seconds,
        "top": settings.reported_processes,
        "named": NAMED_PROGRAMS,
        "fatal": list(_RESET_FATAL_ERRORS),
    }
    return _python_command(_RESET_PROCESSES, json.dumps(config, separators=(",", ":")))


_HOST_SCRIPTS = (_CREATE_REQUEST_FILE, _REMOVE_REQUEST_FILE, _WRITE_REQUEST_CHUNK, _RESET_PROCESSES)


def _python_command(script: str, *arguments: str) -> str:
    return HELPER_COMMAND_PREFIX + shlex.join([_compact(script), *arguments])


def _compact(script: str) -> str:
    """Return ``script`` with one space per indentation level in place of four, and no blank
    line around it, so each command carries fewer bytes; the source keeps the readable form.

    The scripts indent by multiples of four spaces and hold no multi-line string literal.
    """

    lines = []
    for line in script.strip("\n").splitlines():
        code = line.lstrip(" ")
        lines.append(" " * ((len(line) - len(code)) // 4) + code)
    return "\n".join(lines)


def helper_command_on(python: str, command: str, *, harness_directory: str | None = None) -> str:
    """Return ``command`` run on the interpreter ``python`` in place of the image's `python3`,
    when the host built it to install or run the helper, to stage a request or to reset processes.

    ``python`` is one the sandbox names for the helper, such as the worker's own, so the
    helper in its own packages runs. With ``harness_directory``, the directory that holds this
    harness's `mistralai` package, a helper run runs the helper only from there: `-I` leaves
    out a user site and `PYTHONPATH`, where the harness may be. When that directory no longer
    holds this helper version, as after an upgrade while the worker runs, or lost a module the
    run checks for, the run fails and says to restart the worker; it never reaches the
    helper's other places. The install, the request staging and the process reset import only
    the standard library, so they run without that check. Any other command comes back unchanged.
    """

    if not is_helper_command(command):
        return command
    script = command.removeprefix(HELPER_COMMAND_PREFIX)
    if harness_directory is None or not command.startswith(f"{build_helper_run_command()} "):
        return f"{shlex.quote(python)} -I -c {script}"
    return f"{shlex.quote(python)} -I -c {shlex.quote(_helper_loader(harness_directory))} {script}"


def _helper_loader(harness_directory: str) -> str:
    """The script that imports this helper version from ``harness_directory``, then runs the
    script that follows it with its arguments, so `sys.argv` is what `-c script` gives.

    The script then finds the helper already imported, so it never looks in another place.
    Where the directory is already on the path, as site-packages is for an installed wheel, it
    keeps its place after the standard library, as in the worker. Otherwise, as for a user
    site that `-I` leaves out, it goes after the standard library and before the first
    site-packages, where the worker has a user site, so its modules never shadow the standard
    library's. When the directory no longer holds this helper version, or lost a module that
    `installed.run` checks for before the operation, the helper fails as one that did not
    start, so the host neither installs it nor retries it.
    """

    # ASCII Python literals: JSON writes a character outside the Basic Multilingual Plane, such
    # as an emoji in a path, as two escapes that Python reads as two lone surrogates, and a raw
    # non-ASCII character can change on its way to the interpreter (a Windows code page, a
    # login shell's locale).
    directory = ascii(harness_directory)
    failure = ascii(
        f"could not load this worker's sandbox helper ({sandbox_helpers.BUNDLE_DIGEST})"
        f" from {harness_directory}: restart the worker"
    )
    return f"""
import site, sys
if {directory} not in sys.path:
    sites = set(site.getsitepackages())
    at = next((i for i, p in enumerate(sys.path) if p in sites), len(sys.path))
    sys.path.insert(at, {directory})
    del sites, at
try:
    from mistralai.vibe.harness.sandbox_helpers import BUNDLE_DIGEST, installed
except Exception as error:
    BUNDLE_DIGEST = repr(error)
if BUNDLE_DIGEST != {sandbox_helpers.BUNDLE_DIGEST!r}:
    sys.stderr.write({failure} + f": found {{BUNDLE_DIGEST}}\\n")
    raise SystemExit({_HELPER_NOT_STARTED_EXIT_CODE})
try:
    exec(sys.argv.pop(1))
except SystemExit as stop:
    if stop.code != {installed_helper.NOT_INSTALLED_EXIT_CODE}:
        raise
    sys.stderr.write({failure} + "\\n")
    raise SystemExit({_HELPER_NOT_STARTED_EXIT_CODE})
"""


def is_helper_command(command: str) -> bool:
    """Whether the host built ``command`` to install or run the helper, to stage a request, or to
    reset the sandbox's processes.

    It matches the host's own trusted scripts, not the ``HELPER_COMMAND_PREFIX`` they start
    with, so a command of the agent's own that starts the same way is never taken for a helper.
    """

    if command.startswith(_helper_install_command_prefix()):
        return True
    if command.startswith(f"{build_helper_run_command()} "):
        return True
    return any(command.startswith(_python_command(script) + " ") for script in _HOST_SCRIPTS)


def _staging_chunk_bytes(script: str, *arguments: str) -> int:
    """Return how many request bytes one more argument can carry within the budget.

    Encoded requests are URL-safe base64, which `shlex` leaves unquoted, so the
    chunk adds its own length plus one separating space.
    """
    room = HELPER_COMMAND_BUDGET_BYTES - len(_python_command(script, *arguments).encode()) - 1
    if room <= 0:
        raise WorkflowSandboxCommandPreparationError(
            "sandbox could not store a tool request: request file path too long"
        )
    return room


def request_file_name(rng: random.Random) -> str:
    """A helper request file name drawn from ``rng``, which a Workflow host makes deterministic."""

    # A neutral name keeps product words out of the helper argv (`pkill -f`).
    return f"tool-request-{rng.getrandbits(128):032x}"


def encode_helper_request(payload: dict[str, JsonValue]) -> str:
    serialized = json.dumps(payload, ensure_ascii=False, separators=(",", ":")).encode()
    return base64.urlsafe_b64encode(serialized).decode()


def build_helper_command(
    helper_command: str,
    operation: str,
    payload: dict[str, JsonValue],
) -> str:
    encoded = encode_helper_request(payload)
    return f"{helper_command} {shlex.quote(operation)} --request-base64 {shlex.quote(encoded)}"


# A shell's exit code for a command it found but could not run. The local host's helper loader
# also exits with it when the worker's harness changed on disk (see `_helper_loader`).
_HELPER_NOT_STARTED_EXIT_CODE = 126
_HELPER_NOT_STARTED_EXIT_CODES = frozenset({_HELPER_NOT_STARTED_EXIT_CODE, 127})
# The exit code a host reports when its own limit for a command stopped it, as `timeout(1)` does:
# the local host and Local Docker sandboxes report it.
_HOST_LIMIT_EXIT_CODE = 124
_SHELL_SIGNAL_EXIT_OFFSET = 128
_UNNAMED_SIGNAL_EXIT_CODE = -1
_HELPER_STDERR_TAIL_CHARS = 2_000


def _build_helper_not_started_failure(result: SandboxExecuteResult) -> ToolExecutionFailed:
    """Report a helper the shell could not run, such as an image without python3.

    Every sandbox tool fails the same way, so the call is not retryable; the Session goes on,
    so the model can tell the user, and work that needs no sandbox can continue.
    """

    stderr = result.stderr[: sandbox_helpers.MAX_PROCESS_OUTPUT_BYTES]
    return build_tool_execution_failure(
        f"sandbox helper could not start (exit code {result.exit_code}):"
        f" {stderr or '<empty stderr>'}. Trying again is unlikely to help.",
        code="sandbox_helper_failed",
        details={"exit_code": result.exit_code},
    )


def _build_output_files_not_created_failure() -> ToolExecutionFailed:
    """Report a command whose output files the helper could not create: it did not run, and every
    later command fails the same way until the sandbox has a writable temporary directory."""

    return build_tool_execution_failure(
        "The sandbox could not start the command, so it did not run: it has no writable temporary "
        "directory to hold the command's output. Running it again cannot help. Tell the user that "
        "the sandbox needs a writable temporary directory, such as /tmp or the folder TMPDIR "
        "names.",
        code="sandbox_helper_failed",
        details={"exit_code": sandbox_helpers.OUTPUT_FILES_NOT_CREATED_EXIT_CODE},
    )


def _build_open_file_limit_failure(limit: int | None) -> ToolExecutionFailed:
    """Report a command the helper could not start within a process's open file limit: no reset
    or new sandbox frees it, so the call fails, and says what would."""

    allowed = f"{limit} files" if limit is not None else "too few files"
    return build_tool_execution_failure(
        f"The sandbox could not start the command, so it did not run: a process there may open "
        f"only {allowed} (`ulimit -n`), which the sandbox tool needs more than. Stopping other "
        "processes or replacing the sandbox cannot help. Tell the user that the sandbox's open "
        "file limit must be raised.",
        code="sandbox_helper_failed",
        details={"exhaustion": "emfile", "open_file_limit": limit},
    )


def _build_not_recovered_here_failure(
    exhaustion: SandboxExhaustion, *, borrowed: bool
) -> ToolExecutionFailed:
    """Report a command that did not start on an exhausted sandbox this Session does not recover:
    retrying fails the same way, so the call says not to."""

    return build_tool_execution_failure(
        unrecovered_here_notice(exhaustion, borrowed=borrowed),
        code="sandbox_helper_failed",
        details={"exhaustion": exhaustion},
    )


def _build_helper_invalid_response_failure(
    error: ValueError,
    *,
    retry_mode: SandboxToolRetryMode,
) -> ToolExecutionFailed:
    """Report a helper whose output is not a result as a tool failure, as a helper that exited is.

    The helper ran, so the command may have too: only a retry-safe call is said to be safe to retry.
    """

    return _failure_after_the_helper_ran(
        f"The sandbox helper running this tool returned an invalid response: {error}.",
        retry_mode=retry_mode,
    )


def _failure_after_the_helper_ran(
    message: str,
    *,
    retry_mode: SandboxToolRetryMode,
    details: JsonValue = None,
) -> ToolExecutionFailed:
    """A helper failure once the helper ran: the command may have too, so only a retry-safe call
    may be retried, and the message says so."""

    if retry_mode == "at_most_once":
        message += " The command's effects are unknown."
    else:
        message += " It is safe to retry."
    return build_tool_execution_failure(
        message,
        code="sandbox_helper_failed",
        retryable=retry_mode == "retry_safe",
        details=details,
    )


def _decode_exit_signal(exit_code: int) -> tuple[int, str | None] | None:
    """Return the signal that ended the helper and its name, or None for an ordinary exit.

    The local route reports a signal as a negative return code, while a sandbox shell
    reports it as 128 plus the signal number. A code above 128 that maps to no known
    signal, such as 255 from `exit(-1)`, is an ordinary exit.
    """

    if exit_code < 0:
        return -exit_code, _local_signal_name(-exit_code)
    shell_signal = exit_code - _SHELL_SIGNAL_EXIT_OFFSET
    if shell_signal > 0 and (name := _shell_signal_name(shell_signal)) is not None:
        return shell_signal, name
    return None


# The signals whose numbers Linux and macOS share. A Windows host knows only a few signals, some
# under other numbers (22 is SIGABRT there), but the sandbox shell it reads runs Linux or Git Bash.
_POSIX_SIGNAL_NAMES = {
    1: "SIGHUP",
    2: "SIGINT",
    3: "SIGQUIT",
    4: "SIGILL",
    5: "SIGTRAP",
    6: "SIGABRT",
    8: "SIGFPE",
    9: "SIGKILL",
    11: "SIGSEGV",
    13: "SIGPIPE",
    14: "SIGALRM",
    15: "SIGTERM",
}
_SIGKILL = 9
_HOST_IS_POSIX = sys.platform != "win32"


def _local_signal_name(signal_number: int) -> str | None:
    """Name a signal that ended a process of this host."""
    try:
        return signal.Signals(signal_number).name
    except ValueError:
        return _POSIX_SIGNAL_NAMES.get(signal_number)


def _shell_signal_name(signal_number: int) -> str | None:
    """Name a signal that a sandbox shell reports, with the POSIX numbers first.

    A POSIX host also names its own other signals, such as Linux's SIGUSR1; a Windows host
    does not, as its numbers are not the shell's.
    """
    if (name := _POSIX_SIGNAL_NAMES.get(signal_number)) is not None:
        return name
    if not _HOST_IS_POSIX:
        return None
    try:
        return signal.Signals(signal_number).name
    except ValueError:
        return None


def _answer_at_host_limit(result: SandboxExecuteResult) -> ToolExecutionResult | None:
    """The answer of a helper that the host stopped at its own limit for the call, or None.

    The host's limit counts the helper's start too, so it can pass before the helper's own timeout
    does. The host then stops the helper with SIGTERM, and the helper still prints its answer whole:
    for `bash`, the command's output so far, as a timeout. A helper stopped any other way, as by a
    command that killed it, also answers, but its exit code is not the host's limit: it stays a
    helper failure.
    """

    if result.exit_code != _HOST_LIMIT_EXIT_CODE:
        return None
    try:
        answer = ToolExecutionResultAdapter.validate_json(result.stdout)
    except ValueError:
        return None
    return answer.model_copy(update={"process_state_update": None})


def _build_helper_exit_failure(
    result: SandboxExecuteResult,
    *,
    retry_mode: SandboxToolRetryMode,
    unnamed_signal_exits: bool,
) -> ToolExecutionFailed:
    """Report a helper process that died before reporting a result as a tool failure.

    The helper prints its JSON result and exits 0 even when the command fails, so a
    nonzero exit means the helper itself did not finish: the sandbox shell closed, a
    command such as `pkill -f` killed it, or the helper crashed. The tool call failed,
    not the Session, so the model gets the error and can choose another approach.
    """

    decoded = _decode_exit_signal(result.exit_code)
    if unnamed_signal_exits and result.exit_code == _UNNAMED_SIGNAL_EXIT_CODE:
        # The signal may be the out-of-memory killer's.
        message = (
            f"The sandbox helper running this tool was killed by a signal (exit code"
            f" {result.exit_code}), most likely by the sandbox running out of memory or by a"
            " command that killed it."
        )
    elif decoded is None:
        stderr = result.stderr.strip()[-_HELPER_STDERR_TAIL_CHARS:] or "<empty stderr>"
        message = (
            f"The sandbox helper running this tool exited with code {result.exit_code}: {stderr}."
        )
    else:
        signal_number, signal_name = decoded
        message = (
            f"The sandbox helper running this tool was killed by"
            f" {signal_name or f'signal {signal_number}'}"
            f" (exit code {result.exit_code})"
        )
        if signal_number == _SIGKILL:
            message += (
                ", most likely by the sandbox running out of memory or by a command that killed it."
            )
        else:
            message += ", most likely by a command that killed it."
    return _failure_after_the_helper_ran(
        message, retry_mode=retry_mode, details={"exit_code": result.exit_code}
    )


__all__ = [
    "MAX_TRANSPORT_RESERVE_SECONDS",
    "IN_PROCESS_SANDBOX_CALLS",
    "SANDBOX_ADAPTER_SLACK_SECONDS",
    "BashCommandGuard",
    "BorrowedSandboxPort",
    "HELPER_INSTALL_OPERATION_NAME",
    "HelperInstallError",
    "HelperRequestTransport",
    "ReplacementAwareSandboxPort",
    "SANDBOX_PROVISIONING_FAILED",
    "InProcessSandboxCalls",
    "SandboxCalls",
    "SandboxFileNotFoundError",
    "SandboxHelperRoute",
    "SandboxPort",
    "SandboxExecuteRequest",
    "SandboxExecuteResult",
    "SandboxTransportSettings",
    "SandboxReadFileRequest",
    "SandboxReadFileResult",
    "SandboxHelperError",
    "WorkflowSandboxCommandPreparationError",
    "WorkflowSandboxLostError",
    "WorkflowSandboxUnavailableError",
    "SandboxTools",
    "build_helper_command",
    "build_process_reset_command",
    "build_sandbox_lost_failure",
    "build_sandbox_command_preparation_failure",
    "sandbox_command_preparation_failure_message",
    "build_sandbox_provisioning_failure",
    "build_helper_image_check_command",
    "build_helper_install_commands",
    "build_helper_run_command",
    "fail_invalid_image_data",
    "preinstall_helper",
    "raising_file_not_found",
    "request_file_name",
    "sandbox_provisioning_failure_message",
]
