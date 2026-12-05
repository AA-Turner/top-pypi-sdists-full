"""A sandbox a caller serves on a Unix socket, over the agent socket protocol of Vibe.

The caller runs the session's commands and file reads wherever its workspace lives, a remote
task sandbox for instance, and the SDK's own tools run unchanged on top of them. The protocol is
the sandbox half of ``vibe -p --agent-socket`` (``vibe/vibe/app_server/_agent_socket.py``),
version 2, so one server can serve Vibe and the Agents SDK alike:

``agent/initialize``, once before the first command:
    ``{"protocolVersion": 2, "vibeVersion": str}`` -> ``{"protocolVersion": 2,
    "workspace": str, "python": str | null, ...}``. The SDK sends its own version as
    ``vibeVersion``, the field's name in the protocol. ``python`` is the sandbox's Python, which
    runs the SDK's tool helper in place of ``python3``: an image's own may be too old or missing.
    Other reply fields are ignored.
``sandbox/execute``:
    ``{"command": str, "cwd": str, "timeout": float | null}`` ->
    ``{"exitCode": int, "stdout": str, "stderr": str}``. A non-zero exit is a result.
``sandbox/readFile``:
    ``{"path": str, "maxBytes": int}`` -> ``{"contentBase64": str | null}``, null when there
    is no such file.

The protocol has no file write: files the SDK puts in the sandbox, such as skill folders, travel
as ``sandbox/execute`` commands, so the sandbox needs a Python to unpack them.

A command that outlived its timeout is answered with the error code -32001, and becomes a result
with exit code 124, as a timed-out command on the host. The error code -32002 aborts the session:
the sandbox raises `SocketSandboxAbortedError`, which ends the turn. Any other error raises
`SocketSandboxError`.
"""

import asyncio
import base64
import binascii
import contextlib
import gzip
import math
import re
import shlex
import uuid
from collections.abc import Sequence
from typing import Self

from pydantic import BaseModel, ConfigDict, JsonValue, TypeAdapter, ValidationError
from pydantic.alias_generators import to_camel

from mistralai.vibe.harness.runtime.sandbox import (
    SandboxExecuteRequest,
    SandboxExecuteResult,
    SandboxReadFileRequest,
    SandboxReadFileResult,
    SandboxWriteFilesRequest,
    SandboxWriteFilesResult,
    files_to_tar,
    helper_command_on,
    resolve_file_source,
)
from mistralai.vibe_agents import __version__
from mistralai.vibe_agents.sdk.authoring.contracts import (
    CustomSandbox,
    SandboxAccess,
    SandboxHook,
    deserialize_unified,
)
from mistralai.vibe_agents.sdk.authoring.sandbox_policy import Network
from mistralai.vibe_agents.sdk.transport import unix_jsonrpc

from .file_materialization import file_materialization_from_source
from .file_upload import EXTRACT_FILES_PROGRAM

PROTOCOL_VERSION = 2
TIMEOUT_ERROR_CODE = -32001
"""The error code of a command that outlived its timeout."""
ABORT_ERROR_CODE = -32002
"""The error code with which the caller aborts the session."""
TIMEOUT_EXIT_CODE = 124
"""The exit code a timed-out command reports, as `timeout(1)` and the local host sandbox do."""

_ENV_NAME = re.compile(r"[A-Za-z_][A-Za-z0-9_]*")
_JSON_OBJECT: TypeAdapter[dict[str, JsonValue]] = TypeAdapter(dict[str, JsonValue])
# The bound on the handshake and on a file read, as in Vibe.
_REQUEST_TIMEOUT_SECONDS = 60.0
# How long past its own timeout a command's reply may take to arrive, as in Vibe.
_EXECUTE_GRACE_SECONDS = 30.0
# Files reach the sandbox in commands, as base64 parts that fit the harness's command budget.
_UPLOAD_PART_BYTES = 64 * 1024
_UPLOAD_DIR = "/tmp"  # noqa: S108
_UPLOAD_STEP_TIMEOUT_SECONDS = 120
# How many parts are written at once: each is a round trip to the caller's sandbox.
_UPLOAD_CONCURRENCY = 4
# The longest a command with no timeout of its own may wait on the caller, so a hung sandbox ends
# the turn instead of holding it forever.
_UNTIMED_COMMAND_LIMIT_SECONDS = 3600.0


class SocketSandboxError(RuntimeError):
    """The caller's sandbox failed to answer a request."""


class SocketSandboxAbortedError(SocketSandboxError):
    """The caller aborted the session, with a message for whoever reads the failure."""


class _WireModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True, extra="ignore")


class _Initialized(_WireModel):
    protocol_version: int
    workspace: str | None = None
    python: str | None = None


class _Executed(_WireModel):
    exit_code: int
    stdout: str
    stderr: str


class _FileRead(_WireModel):
    content_base64: str | None = None


class SocketSandbox(CustomSandbox):
    """Run the session's commands and file reads in a sandbox a caller serves on a Unix socket.

    ``agents app-server --environment-socket PATH`` gives the agent this sandbox as its environment.
    Only the socket's path is serialized, so a restored copy reaches the same server. The network
    is the caller's sandbox's to restrict, not the SDK's: the policy is ``Network.all()``.

    Args:
        path: The environment socket the caller serves, its ``--environment-socket``.
        hooks: Hooks around the sandbox's commands, as on any sandbox.
        access: Which of the SDK's tools the agent gets, as on any sandbox.
    """

    supports_background_processes = False
    supported_network = ("all",)

    def __init__(
        self,
        path: str,
        *,
        hooks: Sequence[SandboxHook] = (),
        access: SandboxAccess | None = None,
    ) -> None:
        super().__init__(network=Network.all(), hooks=hooks, access=access)
        self._path = path
        self._workspace: str | None = None
        self._python: str | None = None
        self._initializing = asyncio.Lock()

    @property
    def path(self) -> str:
        return self._path

    @property
    def workspace(self) -> str:
        # The sandbox driver reads it before `create`, whose result then replaces it.
        return self._workspace if self._workspace is not None else super().workspace

    def to_unified_state(self) -> dict[str, JsonValue]:
        return {"path": self._path, "hooks": [hook.serialize_unified() for hook in self.hooks]}

    @classmethod
    def from_unified_state(cls, state: dict[str, JsonValue]) -> Self:
        path = state.get("path")
        raw_hooks = state.get("hooks", [])
        if not isinstance(path, str) or not isinstance(raw_hooks, list):
            raise TypeError(f"SocketSandbox state must name its socket path and list its hooks, got {state!r}")
        hooks = tuple(
            deserialize_unified(_JSON_OBJECT.validate_python(hook), expected=SandboxHook) for hook in raw_hooks
        )
        return cls(path, hooks=hooks)

    async def create(self) -> str:
        async with self._initializing:
            if self._workspace is None:
                result = await self._call(
                    "agent/initialize",
                    {"protocolVersion": PROTOCOL_VERSION, "vibeVersion": __version__},
                    timeout_seconds=_REQUEST_TIMEOUT_SECONDS,
                )
                initialized = _parse(_Initialized, result, "agent/initialize")
                if initialized.protocol_version != PROTOCOL_VERSION:
                    raise SocketSandboxError(
                        f"the environment socket speaks protocol {initialized.protocol_version}; "
                        f"this SDK speaks protocol {PROTOCOL_VERSION}"
                    )
                if not initialized.workspace:
                    raise SocketSandboxError(
                        "the environment socket serves no sandbox: its handshake names no workspace"
                    )
                self._python = initialized.python
                self._workspace = initialized.workspace
        return self._workspace

    async def execute(self, request: SandboxExecuteRequest) -> SandboxExecuteResult:
        await self.create()
        command = request.command
        if self._python:
            command = helper_command_on(self._python, command)
        if request.env:
            # The protocol carries no environment, so the command sets its own.
            command = f"{_export(request.env)}\n{command}"
        timeout = request.timeout_seconds
        try:
            result = await self._call(
                "sandbox/execute",
                {"command": command, "cwd": request.cwd, "timeout": timeout},
                keep_timeout=True,
                timeout_seconds=_UNTIMED_COMMAND_LIMIT_SECONDS if timeout is None else timeout + _EXECUTE_GRACE_SECONDS,
            )
        except unix_jsonrpc.JsonRpcError as error:
            if error.code != TIMEOUT_ERROR_CODE:
                raise
            limit = _timeout_seconds(error.data) or timeout
            stderr = f"Command timed out after {limit:g}s" if limit is not None else "Command timed out"
            return SandboxExecuteResult(exit_code=TIMEOUT_EXIT_CODE, stdout="", stderr=stderr)
        executed = _parse(_Executed, result, "sandbox/execute")
        return SandboxExecuteResult(exit_code=executed.exit_code, stdout=executed.stdout, stderr=executed.stderr)

    async def read_file(self, request: SandboxReadFileRequest) -> SandboxReadFileResult:
        await self.create()
        # The caller cuts a read at maxBytes. One byte more tells a file over the limit, which is
        # refused, from one that fits: a file is never read cut.
        result = await self._call(
            "sandbox/readFile",
            {"path": request.path, "maxBytes": request.max_bytes + 1},
            timeout_seconds=_REQUEST_TIMEOUT_SECONDS,
        )
        read = _parse(_FileRead, result, "sandbox/readFile")
        if read.content_base64 is None:
            raise FileNotFoundError(request.path)
        try:
            content = base64.b64decode(read.content_base64, validate=True)
        except (binascii.Error, ValueError) as error:
            raise SocketSandboxError(
                f"the environment socket sent malformed sandbox/readFile content for {request.path}: {error}"
            ) from error
        if len(content) > request.max_bytes:
            raise SocketSandboxError(f"{request.path} is larger than max_bytes={request.max_bytes}")
        return SandboxReadFileResult(content_base64=read.content_base64, size_bytes=len(content))

    async def write_files(self, request: SandboxWriteFilesRequest) -> SandboxWriteFilesResult:
        """Write the files of ``request.source`` under ``request.root``, through commands.

        The protocol has no file write, so the files travel as a gzipped tar in base64 parts, each
        written by one command, a few at once, then extracted by one more, as on Koyeb. The local runtime calls this
        in its own process, which can resolve the source itself.
        """

        await self.create()
        publication = file_materialization_from_source(request.source)
        if publication is not None and request.replace:
            raise ValueError("immutable materialization must not replace its shared namespace")
        resolved = await resolve_file_source(request.source)
        if publication is not None and not resolved.files:
            return SandboxWriteFilesResult(root=request.root)
        data = await asyncio.to_thread(lambda: gzip.compress(files_to_tar(resolved.files)))
        # Each call has its own parts, so a retry never reads or deletes those of another one.
        prefix = f"{_UPLOAD_DIR}/agents-sdk-files-{uuid.uuid4().hex}"
        # Listed up front, so the cleanup also removes a part whose write failed or never started.
        parts = [f"{prefix}.{index:05d}" for index in range(math.ceil(len(data) / _UPLOAD_PART_BYTES))]
        slots = asyncio.Semaphore(_UPLOAD_CONCURRENCY)

        async def write_part(index: int, part: str) -> None:
            start = index * _UPLOAD_PART_BYTES
            # Encoded when written, so at most a few encoded parts are in memory at once.
            async with slots:
                encoded = base64.b64encode(data[start : start + _UPLOAD_PART_BYTES]).decode("ascii")
                await self._run_upload_step(f"printf %s {encoded} > {shlex.quote(part)}")

        try:
            async with asyncio.TaskGroup() as group:
                for index, part in enumerate(parts):
                    group.create_task(write_part(index, part))
            # On the Python the handshake names, as the harness's helpers.
            await self._run_upload_step(
                shlex.join(
                    [
                        self._python or "python3",
                        "-I",
                        "-c",
                        EXTRACT_FILES_PROGRAM,
                        prefix,
                        str(len(parts)),
                        request.root,
                        "1" if request.replace else "0",
                        publication.directory if publication is not None else "",
                    ]
                )
            )
        except BaseException as error:
            if parts:
                with contextlib.suppress(Exception):
                    await self._run_upload_step(shlex.join(["rm", "-f", "--", *parts]))
            # A failed part write surfaces as itself, not as the group around it, however many failed.
            if isinstance(error, BaseExceptionGroup):
                raise _upload_failure(error) from error
            raise
        return SandboxWriteFilesResult(root=request.root, source_result=resolved.result)

    async def _run_upload_step(self, command: str) -> None:
        result = await self.execute(
            SandboxExecuteRequest(
                command=command,
                operation_name="write_files",
                arguments={},
                cwd="/",
                timeout_seconds=_UPLOAD_STEP_TIMEOUT_SECONDS,
                retry_mode="retry_safe",
            )
        )
        if result.exit_code != 0:
            raise SocketSandboxError(f"writing files into the sandbox failed: {result.stderr or result.stdout}")

    async def _call(
        self, method: str, params: JsonValue, *, timeout_seconds: float | None, keep_timeout: bool = False
    ) -> JsonValue:
        """One request to the caller; every failure is a `SocketSandboxError`.

        With ``keep_timeout``, a -32001 answer is raised as itself, for `execute` to turn into a
        timed-out result. Elsewhere it is a failure like any other.
        """

        try:
            return await unix_jsonrpc.call(self._path, method, params, timeout_seconds=timeout_seconds)
        except unix_jsonrpc.JsonRpcError as error:
            if error.code == ABORT_ERROR_CODE:
                raise SocketSandboxAbortedError(error.message) from error
            if error.code == TIMEOUT_ERROR_CODE and keep_timeout:
                raise
            raise SocketSandboxError(
                f"the environment socket failed {method}: {error.message} ({error.code})"
            ) from error
        except TimeoutError as error:
            raise SocketSandboxError(f"the environment socket did not answer {method} in time") from error
        except (OSError, ValueError) as error:
            raise SocketSandboxError(f"the environment socket at {self._path} failed {method}: {error!r}") from error


def _parse[ModelT: BaseModel](model: type[ModelT], result: JsonValue, method: str) -> ModelT:
    try:
        return model.model_validate(result)
    except ValidationError as error:
        raise SocketSandboxError(f"the environment socket sent a malformed {method} result: {error}") from error


def _timeout_seconds(data: JsonValue) -> float | None:
    if isinstance(data, dict):
        value = data.get("timeoutSeconds")
        if isinstance(value, int | float) and not isinstance(value, bool):
            return float(value)
    return None


def _upload_failure(group: BaseExceptionGroup[BaseException]) -> BaseException:
    """The failure to raise for parts that failed together: an abort, whose message ends the turn, else the first."""

    failures = _leaves(group)
    return next((failure for failure in failures if isinstance(failure, SocketSandboxAbortedError)), failures[0])


def _leaves(group: BaseExceptionGroup[BaseException]) -> list[BaseException]:
    leaves: list[BaseException] = []
    for failure in group.exceptions:
        leaves.extend(_leaves(failure) if isinstance(failure, BaseExceptionGroup) else [failure])
    return leaves


def _export(env: dict[str, str]) -> str:
    """Shell source exporting ``env``: each value is quoted, and each name must be a portable
    variable name, since a name is shell source and cannot be quoted."""

    invalid = sorted(name for name in env if not _ENV_NAME.fullmatch(name))
    if invalid:
        raise SocketSandboxError(f"the command's environment has invalid variable names: {invalid!r}")
    return "export " + " ".join(f"{name}={shlex.quote(value)}" for name, value in env.items())


__all__ = [
    "ABORT_ERROR_CODE",
    "PROTOCOL_VERSION",
    "TIMEOUT_ERROR_CODE",
    "TIMEOUT_EXIT_CODE",
    "SocketSandbox",
    "SocketSandboxAbortedError",
    "SocketSandboxError",
]
