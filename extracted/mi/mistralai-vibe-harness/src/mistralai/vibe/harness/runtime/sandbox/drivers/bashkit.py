"""Bashkit-backed sandbox driver, and the calls it makes on the host."""

import asyncio
import base64
import hashlib
import json
import os
import tempfile
from collections.abc import Sequence
from contextlib import suppress
from pathlib import Path
from typing import Annotated, Protocol

from pydantic import Field, JsonValue

from ....core import protocol as core_protocol
from ....sandbox_helpers.running_calls import StopOutcome
from ...model import RuntimeModel
from ...tools.handler import BuiltinToolHandler
from ...tools.models import (
    ToolExecutionResult,
    ToolExecutionResultAdapter,
    ToolExecutionSucceeded,
    build_tool_execution_failure,
)
from ...tools.sandbox import (
    UNSET_BASH_TIMEOUT_SECONDS,
    SandboxToolExecutor,
    SandboxToolRequest,
    build_sandbox_tool_handlers,
)
from ..definitions import (
    DEFAULT_WORKSPACE,
    BashkitNetworkDefinition,
    BashkitSandboxDefinition,
    JsonObject,
    SandboxDriver,
    SandboxProvisioningIdentity,
)
from ..files import (
    FileSource,
    HostFolderRefusedError,
    ResolvedFile,
    SandboxWriteFilesRequest,
    SandboxWriteFilesResult,
    make_private_host_folder,
    normalized_sandbox_root,
    private_host_folders,
    remove_file_root,
    remove_tree,
    resolve_file_source,
    sandbox_paths_overlap,
    write_files_to_folder,
)
from ..in_process import InProcessRetry, call_in_process
from ..port import (
    SandboxExecuteRequest,
    SandboxExecuteResult,
    SandboxFileNotFoundError,
    SandboxPort,
    SandboxReadFileRequest,
    SandboxReadFileResult,
    WorkflowSandboxLostError,
    build_sandbox_lost_failure,
    fail_invalid_image_data,
    raising_file_not_found,
)
from .bashkit_tools import BashkitInterpreter
from .bashkit_tools import dispatch as dispatch_bashkit_tool
from .bashkit_tools import sandbox_path as bashkit_sandbox_path

_WORKSPACES_PARENT = "mistral-vibe-harness-bashkit"
_FILE_ROOTS_PARENT = "mistral-vibe-harness-bashkit-files"
# The operation the Agents SDK sends, as the literal "hook.execute", for a command a hook runs.
_HOOK_EXECUTE_OPERATION = "hook.execute"


class BashkitCalls(Protocol):
    """Where a Bashkit sandbox's calls run: in the calling process, or as a host's activities."""

    async def create(self, request: "BashkitCreateRequest") -> None: ...

    async def execute(
        self, request: "BashkitExecuteRequest", *, at_most_once: bool
    ) -> SandboxExecuteResult: ...

    async def read_file(self, request: "BashkitReadFileRequest") -> SandboxReadFileResult: ...

    async def write_files(
        self, request: "BashkitWriteFilesRequest"
    ) -> "BashkitWriteFilesResult": ...

    async def delete(self, request: "BashkitDeleteRequest") -> None: ...


class BashkitInProcessCalls(BashkitCalls):
    """A Bashkit sandbox's calls, run in the calling process."""

    def __init__(self, retry: InProcessRetry) -> None:
        self._retry = retry

    async def create(self, request: "BashkitCreateRequest") -> None:
        await call_in_process(lambda: create_bashkit_workspace(request), retry=self._retry)

    async def execute(
        self, request: "BashkitExecuteRequest", *, at_most_once: bool
    ) -> SandboxExecuteResult:
        return await call_in_process(
            lambda: run_bashkit_command(request), retry=self._retry, at_most_once=at_most_once
        )

    async def read_file(self, request: "BashkitReadFileRequest") -> SandboxReadFileResult:
        return await call_in_process(lambda: read_bashkit_file(request), retry=self._retry)

    async def write_files(self, request: "BashkitWriteFilesRequest") -> "BashkitWriteFilesResult":
        return await call_in_process(lambda: write_bashkit_files(request), retry=self._retry)

    async def delete(self, request: "BashkitDeleteRequest") -> None:
        await call_in_process(lambda: delete_bashkit(request), retry=self._retry)


class BashkitSandboxDriver(SandboxDriver):
    def __init__(
        self,
        definition: BashkitSandboxDefinition,
        restored_state: JsonObject | None,
        *,
        calls: BashkitCalls,
    ) -> None:
        self._definition = definition
        self._state = dict(restored_state or {})
        self._calls = calls

    @property
    def workspace(self) -> str:
        return DEFAULT_WORKSPACE

    @property
    def state(self) -> JsonObject:
        return dict(self._state)

    async def create(self, identity: SandboxProvisioningIdentity) -> None:
        del identity
        host_workspace = self._state.get("host_workspace")
        if not isinstance(host_workspace, str):
            host_workspace = str(_user_folder(_WORKSPACES_PARENT) / self._definition.instance_id)
        await self._calls.create(
            BashkitCreateRequest(
                instance_id=self._definition.instance_id, host_workspace=host_workspace
            )
        )
        # Merge into a restored state: it also records the folders that write_files attached.
        self._state = {**self._state, "active": True, "host_workspace": host_workspace}

    async def delete(self) -> None:
        host_workspace = self._state.get("host_workspace")
        if isinstance(host_workspace, str):
            await self._calls.delete(
                BashkitDeleteRequest(
                    instance_id=self._definition.instance_id,
                    host_workspace=host_workspace,
                    file_roots=self._file_roots,
                )
            )
        self._state = {}

    def resolve_files_root(self, namespace: str) -> str:
        # The virtual filesystem mounts each written root at the path it was requested at.
        return normalized_sandbox_root(namespace)

    async def write_files(self, request: SandboxWriteFilesRequest) -> SandboxWriteFilesResult:
        if not isinstance(self._state.get("host_workspace"), str):
            raise RuntimeError("Bashkit sandbox is not created")
        file_roots = self._file_roots
        if sandbox_paths_overlap(request.root, DEFAULT_WORKSPACE):
            raise ValueError(
                f"files cannot be attached at {request.root!r}: it overlaps the workspace"
            )
        for root in file_roots:
            if root != request.root and sandbox_paths_overlap(root, request.root):
                raise ValueError(f"files at {request.root!r} would overlap the files at {root!r}")
        host_folder = file_roots.get(request.root) or str(
            _user_folder(_FILE_ROOTS_PARENT)
            / self._definition.instance_id
            / hashlib.sha256(request.root.encode()).hexdigest()[:16]
        )
        # Recorded before the write, so a delete also removes what a failed write left behind.
        self._state = {**self._state, "file_roots": {**file_roots, request.root: host_folder}}
        result = await self._calls.write_files(
            BashkitWriteFilesRequest(
                host_folder=host_folder, source=request.source, replace=request.replace
            )
        )
        return SandboxWriteFilesResult(root=request.root, source_result=result.source_result)

    @property
    def _file_roots(self) -> dict[str, str]:
        roots = self._state.get("file_roots")
        if not isinstance(roots, dict):
            return {}
        return {root: folder for root, folder in roots.items() if isinstance(folder, str)}

    async def execute(self, request: SandboxExecuteRequest) -> SandboxExecuteResult:
        host_workspace = self._state.get("host_workspace")
        if not isinstance(host_workspace, str):
            raise RuntimeError("Bashkit sandbox is not created")
        return await self._calls.execute(
            BashkitExecuteRequest(
                instance_id=self._definition.instance_id,
                host_workspace=host_workspace,
                command=request.command,
                operation_name=request.operation_name,
                arguments=request.arguments,
                cwd=request.cwd,
                timeout_seconds=request.timeout_seconds or UNSET_BASH_TIMEOUT_SECONDS,
                env=request.env,
                network=self._definition.network,
                file_roots=self._file_roots,
            ),
            at_most_once=request.retry_mode == "at_most_once",
        )

    async def read_file(self, request: SandboxReadFileRequest) -> SandboxReadFileResult:
        host_workspace = self._state.get("host_workspace")
        if not isinstance(host_workspace, str):
            raise RuntimeError("Bashkit sandbox is not created")
        with raising_file_not_found(request.path):
            return await self._calls.read_file(
                BashkitReadFileRequest(
                    host_workspace=host_workspace,
                    path=request.path,
                    max_bytes=request.max_bytes,
                    file_roots=self._file_roots,
                )
            )


class BashkitCreateRequest(RuntimeModel):
    instance_id: str
    host_workspace: str


class BashkitDeleteRequest(RuntimeModel):
    instance_id: str
    host_workspace: str
    file_roots: dict[str, str] = Field(default_factory=dict)


class BashkitWriteFilesRequest(RuntimeModel):
    host_folder: str
    source: FileSource
    replace: bool = False


class BashkitWriteFilesResult(RuntimeModel):
    source_result: JsonValue = None


class BashkitExecuteRequest(RuntimeModel):
    instance_id: str
    host_workspace: str
    command: str
    operation_name: str
    arguments: dict[str, JsonValue]
    cwd: str
    timeout_seconds: Annotated[int, Field(ge=1)]
    env: dict[str, str] = Field(default_factory=dict)
    network: BashkitNetworkDefinition | None = None
    file_roots: dict[str, str] = Field(default_factory=dict)


class BashkitReadFileRequest(RuntimeModel):
    host_workspace: str
    path: str
    max_bytes: Annotated[int, Field(gt=0)]
    file_roots: dict[str, str] = Field(default_factory=dict)


async def create_bashkit_workspace(request: BashkitCreateRequest) -> None:
    """Create the host folder the virtual filesystem mounts as the workspace.

    The folders that hold the workspaces and the written files, and the workspace itself, are
    made private first, so a folder the driver cannot use fails the create, not each command and
    write after it. A workspace in the shared folder of earlier releases comes from a state one
    of them saved: its written files are in the shared folder of written files, and the files it
    writes next in the user's, so both are made private.
    """

    workspace = _workspace_path(request.host_workspace)
    file_folders: tuple[Path, ...] = (_user_folder(_FILE_ROOTS_PARENT),)
    if workspace.parent != _user_folder(_WORKSPACES_PARENT):
        file_folders = _host_folders(_FILE_ROOTS_PARENT)
    for folder in (workspace.parent, *file_folders, workspace):
        make_private_host_folder(folder)


async def run_bashkit_command(request: BashkitExecuteRequest) -> SandboxExecuteResult:
    """Run a command, or a file tool operation, in a fresh interpreter over the mounted folders."""

    try:
        shell = _bashkit_shell(
            host_workspace=request.host_workspace,
            file_roots=request.file_roots,
            cwd=request.cwd,
            env=request.env,
            timeout_seconds=request.timeout_seconds,
            network=request.network,
        )
        operation_name = request.operation_name
        arguments: dict[str, JsonValue] = request.arguments
        if operation_name == _HOOK_EXECUTE_OPERATION:
            # A hook command carries no tool arguments; it runs its command like the bash tool.
            operation_name = "bash"
            arguments = {"command": request.command}
        result = await dispatch_bashkit_tool(
            shell,
            operation_name=operation_name,
            arguments=arguments,
            cwd=request.cwd,
        )
    except (HostFolderRefusedError, OSError, RuntimeError, UnicodeError, ValueError) as error:
        return SandboxExecuteResult(
            stdout="",
            stderr=str(error),
            exit_code=1,
        )
    return SandboxExecuteResult(
        stdout=result.stdout,
        stderr=result.stderr,
        exit_code=result.exit_code,
        stdout_truncated=result.stdout_truncated,
        stderr_truncated=result.stderr_truncated,
    )


def _bashkit_shell(
    *,
    host_workspace: str,
    file_roots: dict[str, str],
    cwd: str = DEFAULT_WORKSPACE,
    env: dict[str, str] | None = None,
    timeout_seconds: int = 300,
    network: BashkitNetworkDefinition | None = None,
) -> BashkitInterpreter:
    workspace = _workspace_path(host_workspace)
    folders = {root: _file_folder_path(folder) for root, folder in file_roots.items()}
    for folder in dict.fromkeys(
        [
            workspace.parent,
            *(file_folder.parent.parent for file_folder in folders.values()),
            workspace,
            *(file_folder.parent for file_folder in folders.values()),
            *folders.values(),
        ]
    ):
        make_private_host_folder(folder)
    try:
        import bashkit  # type: ignore[reportMissingImports]  # noqa: PLC0415
    except ImportError as error:
        raise RuntimeError("BashkitSandbox requires the optional bashkit dependency") from error
    return bashkit.Bash(
        cwd=cwd,
        env=env or None,
        max_commands=1_000,
        max_loop_iterations=10_000,
        max_memory=64 * 1_024 * 1_024,
        timeout_seconds=timeout_seconds,
        python=False,
        mounts=[
            {"host_path": str(workspace), "vfs_path": DEFAULT_WORKSPACE, "writable": True},
            *(
                {"host_path": str(folder), "vfs_path": root, "writable": False}
                for root, folder in folders.items()
            ),
        ],
        allowed_mount_paths=[str(workspace), *map(str, folders.values())],
        network=_bashkit_network(network),
    )


async def read_bashkit_file(request: BashkitReadFileRequest) -> SandboxReadFileResult:
    """Read a file through the virtual filesystem."""

    filesystem = _bashkit_shell(
        host_workspace=request.host_workspace, file_roots=request.file_roots
    ).fs()
    path = bashkit_sandbox_path(request.path, DEFAULT_WORKSPACE)
    if not filesystem.exists(path):
        raise SandboxFileNotFoundError(request.path)
    size = filesystem.stat(path).get("size")
    if isinstance(size, int) and size > request.max_bytes:
        raise RuntimeError("Sandbox file exceeds max_bytes")
    content = filesystem.read_file(path)
    if len(content) > request.max_bytes:
        raise RuntimeError("Sandbox file exceeds max_bytes")
    return SandboxReadFileResult(
        content_base64=base64.b64encode(content).decode("ascii"),
        size_bytes=len(content),
    )


async def write_bashkit_files(request: BashkitWriteFilesRequest) -> BashkitWriteFilesResult:
    """Write files into a host folder the virtual filesystem mounts read-only."""

    folder = _file_folder_path(request.host_folder)
    resolved = await resolve_file_source(request.source)
    await asyncio.to_thread(_write_folder, folder, resolved.files, replace=request.replace)
    return BashkitWriteFilesResult(source_result=resolved.result)


def _write_folder(folder: Path, files: Sequence[ResolvedFile], *, replace: bool) -> None:
    """Write ``files`` in ``folder`` once it and the folders above it are private, checked in the
    same call as the write, so no wait comes between them."""

    for level in (folder.parent.parent, folder.parent, folder):
        make_private_host_folder(level)
    if replace:
        # A file left behind would mix stale content into the new root, so a failure propagates.
        remove_tree(folder)
        make_private_host_folder(folder)
    write_files_to_folder(folder, files)


async def delete_bashkit(request: BashkitDeleteRequest) -> None:
    """Delete the workspace folder and the folders the sandbox wrote files to."""

    await asyncio.to_thread(_delete_folders, request)


def _delete_folders(request: BashkitDeleteRequest) -> None:
    """Delete the workspace, then the file roots, once every path is checked.

    A restored state that names a folder the driver did not make deletes nothing. A refused
    host folder, such as a link or a folder others can write to, is named in a warning and left
    as it is with what it holds: the driver never writes in such a folder, and a removal in it
    could reach files that are not the driver's. A host folder already gone, as after the
    temporary directory's cleanup, is not made again.
    """

    folders = [_file_folder_path(folder) for folder in request.file_roots.values()]
    workspace = _workspace_path(request.host_workspace)
    refused: set[Path] = set()
    # The workspace holds whatever the agent's commands left, so its removal stays best effort.
    if private_host_folders((workspace.parent, workspace), refused):
        with suppress(OSError):
            remove_tree(workspace)
    for folder in dict.fromkeys(folders):
        if not private_host_folders((folder.parent.parent, folder.parent), refused):
            continue
        if private_host_folders((folder,), refused):
            remove_file_root(folder)
        # The parent holds one sandbox's folders; rmdir only removes it once it is empty.
        with suppress(OSError):
            folder.parent.rmdir()


def _workspace_path(host_workspace: str) -> Path:
    """Refuse a workspace this driver did not create.

    A restored state must not point the driver at another folder of the user: a command mounts
    the workspace writable, and the delete removes it.
    """

    workspace = Path(host_workspace)
    if workspace.parent not in _host_folders(_WORKSPACES_PARENT) or workspace.name == "..":
        raise HostFolderRefusedError(
            f"Bashkit workspace folder {workspace} is not directly in the workspaces folder "
            f"{_user_folder(_WORKSPACES_PARENT)}. Reopen the session with the TMPDIR it started "
            "with."
        )
    return workspace


def _file_folder_path(host_folder: str) -> Path:
    """Refuse a folder of written files this driver did not create.

    A restored state must not redirect a write, a mount or a delete to another folder.
    """

    folder = Path(host_folder)
    if folder.parent.parent not in _host_folders(_FILE_ROOTS_PARENT) or ".." in (
        folder.parent.name,
        folder.name,
    ):
        raise HostFolderRefusedError(f"refusing to use unexpected Bashkit file folder {folder}")
    return folder


def _host_folders(name: str) -> tuple[Path, Path]:
    """The host folders ``name`` a state may name: the user's own, and the one earlier releases
    shared between the users of the temporary directory, which a restored state still names."""

    return _user_folder(name), Path(tempfile.gettempdir()) / name


def _user_folder(name: str) -> Path:
    """The host folder ``name`` of the effective user, in the temporary directory.

    Its name ends with the user id, so users who share the temporary directory never share it.
    Windows gives each user a temporary directory of their own, and has no user id to add.
    """

    suffix = "" if os.name == "nt" else f"-{os.geteuid()}"
    return Path(tempfile.gettempdir()) / f"{name}{suffix}"


class _BashkitSandboxToolExecutor(SandboxToolExecutor):
    def __init__(self, sandbox: SandboxPort, *, replaces_on_loss: bool) -> None:
        self._sandbox = sandbox
        self._replaces_on_loss = replaces_on_loss

    async def execute(self, request: SandboxToolRequest) -> ToolExecutionResult:
        if request.operation == "edit":
            return build_tool_execution_failure(
                "Bashkit does not implement the edit tool",
                code="unsupported_tool",
                details={"tool": request.name},
            )

        command = ""
        timeout_seconds = request.timeout_seconds
        if request.operation == "bash":
            command_value = request.arguments["command"]
            if not isinstance(command_value, str):
                raise TypeError("validated Bashkit command must be a string")
            command = command_value
            timeout_seconds = timeout_seconds or UNSET_BASH_TIMEOUT_SECONDS

        try:
            result = await self._sandbox.execute(
                SandboxExecuteRequest(
                    command=command,
                    operation_name=request.operation,
                    arguments=request.arguments,
                    cwd=self._sandbox.workspace,
                    timeout_seconds=timeout_seconds,
                    redact_stdout_json=request.operation != "bash",
                    retry_mode=request.retry_mode,
                )
            )
        except WorkflowSandboxLostError as error:
            # The sandbox has marked itself lost: the model hears it, and the next call replaces it.
            return build_sandbox_lost_failure(
                tool=request.name,
                retry_mode=request.retry_mode,
                replaces_on_loss=self._replaces_on_loss,
                before_start=error.before_start,
            )
        if result.exit_code == 0:
            if request.operation == "bash":
                return ToolExecutionSucceeded(
                    output={
                        "command": command,
                        "stdout": result.stdout,
                        "stderr": result.stderr,
                        "returncode": result.exit_code,
                        "was_truncated": result.stdout_truncated or result.stderr_truncated,
                    }
                )
            try:
                output = json.loads(result.stdout)
            except json.JSONDecodeError as error:
                raise RuntimeError(
                    f"Bashkit returned an invalid {request.operation} response: {error}"
                ) from error
            # read_file returns an image read or a typed failure as the sandbox helper's response.
            if isinstance(output, dict) and "outcome" in output:
                return fail_invalid_image_data(ToolExecutionResultAdapter.validate_python(output))
            return ToolExecutionSucceeded(output=output)

        message = result.stderr or result.stdout or f"Bashkit exited with code {result.exit_code}"
        if result.exit_code == 124:
            code = "tool_timeout"
        elif request.operation == "bash":
            code = "command_failed"
        else:
            code = "tool_failed"
        failure = build_tool_execution_failure(
            message,
            code=code,
            details={"tool": request.name, "exit_code": result.exit_code},
        )
        if request.operation != "bash":
            return failure
        return failure.model_copy(
            update={
                "output": {
                    "command": command,
                    "stdout": result.stdout,
                    "stderr": result.stderr,
                    "returncode": result.exit_code,
                    "was_truncated": result.stdout_truncated or result.stderr_truncated,
                }
            }
        )

    async def stop_call(self, call_key: str) -> StopOutcome:
        """Bashkit runs a call's command inside the process that runs the call, with no process
        of its own that could outlive it, so nothing is left to stop."""

        del call_key
        return "not_running"


def build_bashkit_tool_handlers(
    sandbox: SandboxPort,
    *,
    replaces_on_loss: bool,
) -> dict[core_protocol.RuntimeBuiltinToolName, BuiltinToolHandler]:
    """The sandbox tools on ``sandbox``; ``replaces_on_loss`` says whether a lost sandbox is
    replaced at the next call, as the model is told."""

    return build_sandbox_tool_handlers(
        _BashkitSandboxToolExecutor(sandbox, replaces_on_loss=replaces_on_loss)
    )


def _bashkit_network(definition: BashkitNetworkDefinition | None) -> dict[str, object] | None:
    if definition is None:
        return None
    if definition.allow and definition.allow_all:
        raise ValueError("Bashkit network allow and allow_all are mutually exclusive")
    result: dict[str, object] = {"block_private_ips": definition.block_private_ips}
    if definition.allow_all:
        result["allow_all"] = True
    else:
        result["allow"] = list(definition.allow)
    if definition.credentials:
        result["credentials"] = [dict(item) for item in definition.credentials]
    return result
