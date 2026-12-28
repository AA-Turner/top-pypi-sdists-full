"""Host-neutral built-in validation and sandbox execution planning.

`SandboxToolHandler` validates model-owned arguments and builds one
`SandboxToolRequest`. `SandboxToolExecutor` implementations add trusted host
context and perform the local or managed-sandbox effect.
"""

import asyncio
import os
import time
from collections.abc import AsyncIterator, Iterator, Mapping
from contextlib import asynccontextmanager, contextmanager
from contextvars import ContextVar
from dataclasses import dataclass, field
from pathlib import Path, PurePosixPath, PureWindowsPath
from types import MappingProxyType
from typing import Annotated, Literal, Protocol, cast

from pydantic import Field, JsonValue, StringConstraints, TypeAdapter, ValidationError

from ...core import protocol as core_protocol
from ...sandbox_helpers.running_calls import StopOutcome
from ..logging import get_logger
from ..model import RuntimeModel
from ..sandbox_loss import SandboxLostError
from .handler import BuiltinToolHandler, FilesystemHandler
from .models import ToolExecutionFailed, ToolExecutionResult, build_tool_execution_failure

logger = get_logger(__name__)

type SandboxToolOperation = Literal[
    "read_file",
    "write_file",
    "edit",
    "bash",
]
type SandboxToolRetryMode = Literal["retry_safe", "at_most_once"]
type FilesystemToolName = Literal[
    "file_system.read_file",
    "file_system.write_file",
    "file_system.edit",
    "file_system.bash",
]
UNSET_BASH_TIMEOUT_SECONDS = 300
"""Seconds a bash call runs when it gives no timeout and its Host set no bash timeouts,
so Core filled none in. Not a maximum: Core rejects a call above the Host's."""


_allow_outside_default_scope: ContextVar[bool] = ContextVar(
    "allow_outside_default_scope", default=False
)
_authorized_outside_default_scope_path: ContextVar[Path | None] = ContextVar(
    "authorized_outside_default_scope_path", default=None
)


@contextmanager
def allow_outside_default_scope_for_call(
    authorized_path: Path,
) -> Iterator[None]:
    """Allow the one local file tool call executed inside this block outside default scope."""

    allow_token = _allow_outside_default_scope.set(True)
    path_token = _authorized_outside_default_scope_path.set(authorized_path)
    try:
        yield
    finally:
        _authorized_outside_default_scope_path.reset(path_token)
        _allow_outside_default_scope.reset(allow_token)


def call_allows_outside_default_scope() -> bool:
    """Whether the currently executing local file call carries a one-call outside-scope opt-in."""

    return _allow_outside_default_scope.get()


def call_authorized_outside_default_scope_path() -> Path | None:
    """Canonical target path bound at approval time for the active opted-in local file call."""

    return _authorized_outside_default_scope_path.get()


class SandboxToolRequest(RuntimeModel):
    """Validated tool data and execution intent passed to a host adapter."""

    name: FilesystemToolName
    arguments: dict[str, JsonValue]
    # Names a bash call while it runs, so `SandboxToolExecutor.stop_call` can stop it.
    call_key: str | None = None
    # Trusted host-only authorization from one explicit local approval answer; never from the model.
    allow_outside_default_scope: bool = False
    authorized_path: str | None = None

    @property
    def operation(self) -> SandboxToolOperation:
        return _SANDBOX_TOOL_SPEC_BY_NAME[self.name].operation

    @property
    def retry_mode(self) -> SandboxToolRetryMode:
        return _SANDBOX_TOOL_SPEC_BY_NAME[self.name].retry_mode

    @property
    def timeout_seconds(self) -> int | None:
        value = self.arguments.get("timeout_seconds")
        return value if isinstance(value, int) and not isinstance(value, bool) else None


class _IdempotentFilesystemWriteRequest(SandboxToolRequest):
    @property
    def retry_mode(self) -> SandboxToolRetryMode:
        return "retry_safe"


class SandboxToolExecutor(Protocol):
    """Execute a validated built-in with adapter-owned workspace context."""

    async def execute(self, request: SandboxToolRequest) -> ToolExecutionResult: ...

    async def stop_call(self, call_key: str) -> StopOutcome:
        """Stop a bash call this executor started, by its `SandboxToolRequest.call_key`, when it
        still runs: its result has no reader any more. Say what the stop did; raise when it could
        not run."""
        ...


def bash_call_key(action: core_protocol.RuntimeBuiltinToolCallAction) -> str:
    """Name a bash call by its Action, which a restored Session keeps."""

    return f"{action.turn_id}:{action.action_id}"


class BashCommandGuard(Protocol):
    """Return a host-policy rejection message before a bash effect starts."""

    def get_rejection(self, command: str) -> str | None: ...


class _ToolArguments(RuntimeModel):
    pass


class _ReadFileArguments(_ToolArguments):
    path: str
    offset: Annotated[int, Field(ge=0)] = 0
    limit: Annotated[int | None, Field(ge=1)] = None


class _WriteFileArguments(_ToolArguments):
    path: str
    content: str


class _EditArguments(_ToolArguments):
    file_path: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]
    old_string: Annotated[str, Field(min_length=1)]
    new_string: str
    replace_all: bool = False


class _BashArguments(_ToolArguments):
    command: str
    # Core rejects a timeout above the Host's declared maximum before the call gets here.
    timeout_seconds: Annotated[int | None, Field(ge=1)] = None
    # For the user only; never run.
    description: str | None = None


@dataclass(frozen=True, slots=True)
class _SandboxToolSpec:
    name: FilesystemToolName
    # The name the model calls the tool by; model-facing errors use it.
    model_name: str
    operation: SandboxToolOperation
    arguments_model: type[_ToolArguments]
    retry_mode: SandboxToolRetryMode
    # Whether a call may change what the sandbox holds, so that a checkpoint must follow it.
    changes_sandbox: bool
    write_path_argument: Literal["path", "file_path"] | None = field(kw_only=True)


_SANDBOX_TOOL_SPECS: tuple[_SandboxToolSpec, ...] = (
    _SandboxToolSpec(
        "file_system.read_file",
        "read_file",
        "read_file",
        _ReadFileArguments,
        "retry_safe",
        False,
        write_path_argument=None,
    ),
    _SandboxToolSpec(
        "file_system.write_file",
        "write_file",
        "write_file",
        _WriteFileArguments,
        "at_most_once",
        True,
        write_path_argument="path",
    ),
    _SandboxToolSpec(
        "file_system.edit",
        "edit",
        "edit",
        _EditArguments,
        "at_most_once",
        True,
        write_path_argument="file_path",
    ),
    _SandboxToolSpec(
        "file_system.bash",
        "bash",
        "bash",
        _BashArguments,
        "at_most_once",
        True,
        write_path_argument=None,
    ),
)
_WORKSPACE_FILE_TOOL_NAMES: tuple[FilesystemToolName, ...] = (
    "file_system.read_file",
    "file_system.write_file",
    "file_system.edit",
)
_SANDBOX_TOOL_SPEC_BY_NAME = {spec.name: spec for spec in _SANDBOX_TOOL_SPECS}
_JSON_OBJECT_ADAPTER = TypeAdapter(dict[str, JsonValue])


def builtin_tool_retry_mode(
    name: core_protocol.RuntimeBuiltinToolName,
) -> SandboxToolRetryMode | None:
    """Return how often a sandbox built-in may run, or `None` for other built-ins."""

    spec = _SANDBOX_TOOL_SPEC_BY_NAME.get(name)
    return spec.retry_mode if spec is not None else None


def builtin_tool_changes_sandbox(name: str) -> bool | None:
    """Whether a sandbox built-in may change what the sandbox holds, or `None` for other names."""

    spec = _SANDBOX_TOOL_SPEC_BY_NAME.get(cast(FilesystemToolName, name))
    return spec.changes_sandbox if spec is not None else None


@dataclass(slots=True)
class _FileWriteLocks:
    """Run writes to one file one at a time, in the order they were called.

    Models often send several edits to one file in a single parallel batch. Run
    concurrently, each edit reads the file before another lands, so all but one
    fail. Keyed by file name because the handler does not know the workspace, so
    relative and absolute spellings of one file share a lock; two different files
    with the same name only lose their concurrency.
    """

    _locks: dict[str, asyncio.Lock] = field(default_factory=dict)
    _holders: dict[str, int] = field(default_factory=dict)

    @asynccontextmanager
    async def hold(self, path: str) -> AsyncIterator[None]:
        stripped = path.strip()
        key = PureWindowsPath(stripped).name if os.name == "nt" else PurePosixPath(stripped).name
        lock = self._locks.setdefault(key, asyncio.Lock())
        self._holders[key] = self._holders.get(key, 0) + 1
        try:
            async with lock:
                yield
        finally:
            self._holders[key] -= 1
            if not self._holders[key]:
                del self._holders[key]
                del self._locks[key]


# Explicit single-path allowlist for one-call outside-default-scope opt-in, kept
# separate from _WORKSPACE_FILE_TOOL_NAMES so new workspace tools fail closed.
OUTSIDE_DEFAULT_SCOPE_FILE_TOOL_PATH_ARGUMENTS: Mapping[str, str] = MappingProxyType(
    {
        "file_system.read_file": "path",
        "file_system.write_file": "path",
        "file_system.edit": "file_path",
    }
)


class SandboxToolHandler(BuiltinToolHandler):
    """Validate one Core built-in and delegate its effect to a host executor."""

    def __init__(
        self,
        name: FilesystemToolName,
        executor: SandboxToolExecutor,
        *,
        bash_guard: BashCommandGuard | None = None,
        write_locks: _FileWriteLocks | None = None,
    ) -> None:
        self._name: FilesystemToolName = name
        self._spec = _SANDBOX_TOOL_SPEC_BY_NAME[name]
        self._executor = executor
        self._bash_guard = bash_guard
        self._write_locks = write_locks or _FileWriteLocks()
        self._running_bash_calls: set[str] = set()

    @property
    def supports_outside_default_scope(self) -> bool:
        """Whether this handler runs a local host file tool that can honor a one-call opt-in."""
        return self._name in OUTSIDE_DEFAULT_SCOPE_FILE_TOOL_PATH_ARGUMENTS and bool(
            getattr(self._executor, "supports_outside_default_scope", False)
        )

    def resolve_outside_default_scope_path(self, requested: str) -> Path | None:
        """Resolve an opted-in file path at approval time through this handler's executor."""
        if not self.supports_outside_default_scope:
            return None
        resolver = getattr(self._executor, "resolve_outside_default_scope_path", None)
        if not callable(resolver):
            return None
        resolved = resolver(requested)
        return resolved if isinstance(resolved, Path) else None

    def is_outside_default_scope_path(self, requested: str, resolved: Path) -> bool | None:
        """Whether plain default-scope resolution would not reach ``resolved``."""
        if not self.supports_outside_default_scope:
            return None
        checker = getattr(self._executor, "is_outside_default_scope_path", None)
        if not callable(checker):
            return None
        result = checker(requested, resolved)
        return result if isinstance(result, bool) else None

    async def execute(
        self,
        action: core_protocol.RuntimeBuiltinToolCallAction,
    ) -> ToolExecutionResult:
        if action.call.name != self._name:
            raise ValueError(f"{self._name} handler cannot execute {action.call.name}")

        model_arguments = dict(action.call.arguments)
        # Workspace, extra_roots, and outside-scope authorization are trusted host context,
        # never model inputs.
        model_arguments.pop("workspace", None)
        model_arguments.pop("extra_roots", None)
        model_arguments.pop("allow_outside_default_scope", None)
        try:
            parsed = self._spec.arguments_model.model_validate(model_arguments)
        except ValidationError as error:
            return build_tool_execution_failure(
                f"Invalid arguments for {self._spec.model_name}",
                code="invalid_arguments",
                details={
                    "tool": self._name,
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

        parsed_arguments = parsed.model_dump(mode="json")
        if parsed_arguments.get("timeout_seconds") is None:
            parsed_arguments.pop("timeout_seconds", None)
        # A bash description is for the user; the sandbox never sees it.
        parsed_arguments.pop("description", None)
        arguments = _JSON_OBJECT_ADAPTER.validate_python(parsed_arguments)
        if self._name == "file_system.bash" and self._bash_guard is not None:
            command = arguments["command"]
            if not isinstance(command, str):
                raise TypeError("validated bash command must be a string")
            if rejection := self._bash_guard.get_rejection(command):
                return build_tool_execution_failure(
                    rejection,
                    code="policy_rejected",
                    details={"tool": self._name, "command": command},
                )

        if self._name == "file_system.bash":
            call_key = bash_call_key(action)
            self._running_bash_calls.add(call_key)
            try:
                return await self._executor.execute(
                    SandboxToolRequest(name=self._name, arguments=arguments, call_key=call_key)
                )
            finally:
                self._running_bash_calls.discard(call_key)
        authorized = (
            call_authorized_outside_default_scope_path()
            if self.supports_outside_default_scope and call_allows_outside_default_scope()
            else None
        )
        allow_outside = authorized is not None
        request = SandboxToolRequest(
            name=self._name,
            arguments=arguments,
            allow_outside_default_scope=allow_outside,
            authorized_path=str(authorized) if authorized is not None else None,
        )
        path_argument = self._spec.write_path_argument
        if path_argument is None:
            return await self._executor.execute(request)
        path = request.authorized_path or arguments[path_argument]
        if not isinstance(path, str):
            raise TypeError(f"validated {path_argument} must be a string")
        async with self._write_locks.hold(path):
            return await self._executor.execute(request)

    async def abandon(self, action: core_protocol.RuntimeBuiltinToolCallAction) -> None:
        """Stop the bash call `action` started in a process that is gone, if it still runs:
        nothing will read its result.

        A call this handler still runs is left alone: cancelling its execution here stops its
        command. The handler keeps its own running calls because a tool gets only its call, not
        the Session's scheduler, which also knows them. Only this handler's own calls are known
        here: a handler that replaced it (a Session that changed folder during the Turn) stops
        such a call, which cancelling would stop as well. A stop that fails is logged, never
        raised, and leaves the command to its timeout, as before stops existed; it holds back no
        other abandonment. Other tools start nothing that outlives their call.
        """

        if self._name != "file_system.bash":
            return
        call_key = bash_call_key(action)
        if call_key in self._running_bash_calls:
            return
        started = time.monotonic()
        try:
            outcome = await self._executor.stop_call(call_key)
        # Any failure: the stop is a cleanup, and the abandonment outbox must go on to the next
        # Action whatever this sandbox raised.
        except Exception as error:  # noqa: BLE001
            logger.warning(
                "abandoned_bash_call_not_stopped",
                action_id=action.action_id,
                turn_id=action.turn_id,
                error_type=type(error).__name__,
                error=str(error),
            )
            return
        log = logger.warning if outcome == "killed" else logger.info
        log(
            "abandoned_bash_call_stopped",
            action_id=action.action_id,
            turn_id=action.turn_id,
            outcome=outcome,
            duration_ms=round((time.monotonic() - started) * 1000),
        )


class SandboxFilesystemHandler(FilesystemHandler):
    """Execute private Core-owned filesystem Actions through one sandbox."""

    def __init__(self, executor: SandboxToolExecutor) -> None:
        self._executor = executor

    async def execute(self, action: core_protocol.FilesystemAction) -> str:
        result = await self._executor.execute(
            _IdempotentFilesystemWriteRequest(
                name="file_system.write_file",
                arguments={
                    "path": action.operation.workspace_path,
                    "content": action.operation.content,
                },
            )
        )
        if isinstance(result, ToolExecutionFailed):
            if result.failure.code == "sandbox_lost":
                raise SandboxLostError(
                    result.failure.message,
                    retryable=result.failure.retryable,
                )
            raise RuntimeError(result.failure.message)
        if not isinstance(result.output, dict):
            raise RuntimeError("filesystem write returned no structured output")
        path = result.output.get("path")
        if not isinstance(path, str) or not path:
            raise RuntimeError("filesystem write returned no resolved path")
        return path


def build_sandbox_tool_handlers(
    executor: SandboxToolExecutor,
    *,
    bash_guard: BashCommandGuard | None = None,
) -> dict[core_protocol.RuntimeBuiltinToolName, BuiltinToolHandler]:
    """Build every Core filesystem handler around one host executor."""

    write_locks = _FileWriteLocks()
    return {
        spec.name: SandboxToolHandler(
            spec.name,
            executor,
            bash_guard=bash_guard if spec.name == "file_system.bash" else None,
            write_locks=write_locks,
        )
        for spec in _SANDBOX_TOOL_SPECS
    }


def build_workspace_file_handlers(
    executor: SandboxToolExecutor,
) -> dict[core_protocol.RuntimeBuiltinToolName, BuiltinToolHandler]:
    """Build path-contained read, write, and exact-edit handlers."""

    write_locks = _FileWriteLocks()
    return {
        name: SandboxToolHandler(name, executor, write_locks=write_locks)
        for name in _WORKSPACE_FILE_TOOL_NAMES
    }


__all__ = [
    "BashCommandGuard",
    "OUTSIDE_DEFAULT_SCOPE_FILE_TOOL_PATH_ARGUMENTS",
    "SandboxToolExecutor",
    "SandboxFilesystemHandler",
    "SandboxToolHandler",
    "SandboxToolOperation",
    "SandboxToolRequest",
    "SandboxToolRetryMode",
    "UNSET_BASH_TIMEOUT_SECONDS",
    "allow_outside_default_scope_for_call",
    "bash_call_key",
    "build_sandbox_tool_handlers",
    "builtin_tool_changes_sandbox",
    "builtin_tool_retry_mode",
    "call_allows_outside_default_scope",
    "build_workspace_file_handlers",
]
