"""Host-local sandbox driver, and the calls it makes on the host.

DANGER: this executor runs model-generated commands directly in the worker process
with no container or isolation. It is a dev/CI-only convenience, gated behind the
ALLOW_DANGEROUS_LOCAL_HOST env flag. Further guardrails (env allowlist, output
redaction) are intentionally not in this skeleton yet.
"""

import asyncio
import base64
import hashlib
import os
import signal
import sys
import time
from contextlib import suppress
from pathlib import Path
from typing import TYPE_CHECKING, Annotated, Literal, Protocol, cast

from pydantic import Field, JsonValue

from .... import sandbox_helpers
from ....sandbox_helpers import path_policy, process_tree
from ....sandbox_helpers.shell import (
    windows_bash_path,
    with_command_shell,
)
from ...logging import get_logger
from ...model import RuntimeModel
from ..definitions import (
    JsonObject,
    LocalHostSandboxDefinition,
    SandboxDriver,
    SandboxPartialResultsReader,
    SandboxProvisioningIdentity,
)
from ..files import (
    FileSource,
    SandboxWriteFilesRequest,
    SandboxWriteFilesResult,
    normalized_sandbox_root,
    remove_file_root,
    remove_tree,
    resolve_file_source,
    write_files_to_folder,
)
from ..in_process import InProcessRetry, call_in_process
from ..partial_results import SandboxPartialResults
from ..paths import resolve_host_workspace_path
from ..port import (
    SandboxExecuteRequest,
    SandboxExecuteResult,
    SandboxFileNotFoundError,
    SandboxReadFileRequest,
    SandboxReadFileResult,
    helper_command_on,
    raising_file_not_found,
)
from ..process_groups import PROCESS_GROUP_STOP_GRACE_SECONDS

if TYPE_CHECKING:
    from ....sandbox_helpers.processes.windows import ProcessTreeJob

logger = get_logger(__name__)

_LOCAL_HOST_SANDBOX_ID_PREFIX = "agents-sdk-local-host-"
_LOCAL_HOST_WORKSPACE_ROOT = "mistral-vibe-harness-local-host"
_LOCAL_HOST_FILES_ROOT = path_policy.HOST_FILES_FOLDER_NAME
# The file tools reach only the workspace and /tmp, or, on a host without /tmp such as Windows,
# the files folder in the system temporary directory. That directory is often elsewhere
# (/var/folders on macOS), so written files go under /tmp when the host has one.
_FILE_TOOLS_TEMPORARY_ROOT = Path("/tmp")  # noqa: S108
_DEFAULT_EXEC_TIMEOUT_SECONDS = 600
_TIMEOUT_EXIT_CODE = 124
_OUTPUT_CHUNK_BYTES = 64 * 1024
# How long the shell and the helper get to stop the command before they are killed.
_STOP_GRACE_SECONDS = PROCESS_GROUP_STOP_GRACE_SECONDS
_ALLOW_ENV = "ALLOW_DANGEROUS_LOCAL_HOST"


def _host_execution_allowed() -> bool:
    return os.environ.get(_ALLOW_ENV) == "1"


class LocalHostCalls(Protocol):
    """Where a local host sandbox's calls run: in the calling process, or as a host's activities."""

    @property
    def execution_id(self) -> str | None:
        """The host's stable id for the run that owns the sandbox, which names it; None if none."""
        ...

    async def create(self, request: "LocalHostCreateRequest") -> "LocalHostCreateResult": ...

    async def execute(
        self, request: "LocalHostExecuteRequest", *, at_most_once: bool
    ) -> SandboxExecuteResult: ...

    async def read_file(self, request: "LocalHostReadFileRequest") -> SandboxReadFileResult: ...

    async def write_files(
        self, request: "LocalHostWriteFilesRequest"
    ) -> "LocalHostWriteFilesResult": ...

    async def delete(self, request: "LocalHostDeleteRequest") -> None: ...


class LocalHostInProcessCalls(LocalHostCalls):
    """A local host sandbox's calls, run in the calling process."""

    def __init__(self, retry: InProcessRetry) -> None:
        self._retry = retry

    @property
    def execution_id(self) -> str | None:
        return None

    async def create(self, request: "LocalHostCreateRequest") -> "LocalHostCreateResult":
        return await call_in_process(
            lambda: create_local_host_workspace(request), retry=self._retry
        )

    async def execute(
        self, request: "LocalHostExecuteRequest", *, at_most_once: bool
    ) -> SandboxExecuteResult:
        return await call_in_process(
            lambda: run_local_host_command(request, None),
            retry=self._retry,
            at_most_once=at_most_once,
        )

    async def read_file(self, request: "LocalHostReadFileRequest") -> SandboxReadFileResult:
        return await call_in_process(lambda: read_local_host_file(request), retry=self._retry)

    async def write_files(
        self, request: "LocalHostWriteFilesRequest"
    ) -> "LocalHostWriteFilesResult":
        return await call_in_process(lambda: write_local_host_files(request), retry=self._retry)

    async def delete(self, request: "LocalHostDeleteRequest") -> None:
        await call_in_process(lambda: delete_local_host(request), retry=self._retry)


class LocalHostSandboxDriver(SandboxDriver, SandboxPartialResultsReader):
    reads_partial_results: Literal[True] = True

    def __init__(
        self,
        definition: LocalHostSandboxDefinition,
        restored_state: JsonObject | None,
        *,
        calls: LocalHostCalls,
    ) -> None:
        # This driver, not the authoring class, is where model-generated commands actually reach the
        # host. Gate it here so no worker (incl. in-cluster) runs them without an explicit opt-in.
        if not _host_execution_allowed():
            raise RuntimeError(
                f"LocalHostSandbox runs model-generated commands directly on the host with no "
                f"isolation; set {_ALLOW_ENV}=1 to allow it (dev/CI only)."
            )
        self._definition = definition
        self._state = dict(restored_state or {})
        self._calls = calls

    @property
    def workspace(self) -> str:
        workspace = self._state.get("workspace")
        if not isinstance(workspace, str):
            raise RuntimeError("Local host sandbox is not created")
        return workspace

    @property
    def state(self) -> JsonObject:
        return dict(self._state)

    async def create(self, identity: SandboxProvisioningIdentity) -> None:
        del identity
        if isinstance(self._state.get("host_workspace"), str):
            return
        sandbox_id = self._state.get("sandbox_id")
        if not isinstance(sandbox_id, str):
            execution_id = self._calls.execution_id
            if execution_id is not None:
                sandbox_id = f"{_LOCAL_HOST_SANDBOX_ID_PREFIX}{execution_id}"
            elif self._definition.instance_id is not None:
                sandbox_id = f"{_LOCAL_HOST_SANDBOX_ID_PREFIX}{self._definition.instance_id}"
            else:
                digest = hashlib.sha256(str(time.time_ns()).encode()).hexdigest()[:20]
                sandbox_id = f"{_LOCAL_HOST_SANDBOX_ID_PREFIX}{digest}"
        created = await self._calls.create(
            LocalHostCreateRequest(
                sandbox_id=sandbox_id,
                workspace=self._definition.workspace,
                delete_on_cleanup=self._definition.delete_on_cleanup,
            )
        )
        self._state = {
            "sandbox_id": sandbox_id,
            "host_workspace": created.host_workspace,
            "workspace": created.host_workspace,
            "shell": self._definition.shell or "bash",
            "timeout_seconds": self._definition.default_exec_timeout_seconds
            or _DEFAULT_EXEC_TIMEOUT_SECONDS,
        }

    async def delete(self) -> None:
        host_workspace = self._state.get("host_workspace")
        if not isinstance(host_workspace, str):
            return
        await self._calls.delete(
            LocalHostDeleteRequest(
                host_workspace=host_workspace,
                workspace=self._definition.workspace,
                delete_workspace=self._definition.delete_on_cleanup,
                file_roots=self._file_roots,
            )
        )
        self._state = {}

    def resolve_files_root(self, namespace: str) -> str:
        sandbox_id = self._state.get("sandbox_id")
        if not isinstance(sandbox_id, str):
            raise RuntimeError("Local host sandbox is not created")
        # Commands run on the host itself, so the host path of the files is their root.
        return str(
            _files_parent()
            / _stable_slug(sandbox_id)
            / _stable_slug(normalized_sandbox_root(namespace))
        )

    async def write_files(self, request: SandboxWriteFilesRequest) -> SandboxWriteFilesResult:
        host_folder = self.resolve_files_root(request.root)
        # Recorded before the write, so a delete also removes what a failed write left behind.
        if host_folder not in self._file_roots:
            self._state = {**self._state, "file_roots": [*self._file_roots, host_folder]}
        result = await self._calls.write_files(
            LocalHostWriteFilesRequest(
                host_folder=host_folder, source=request.source, replace=request.replace
            )
        )
        return SandboxWriteFilesResult(root=host_folder, source_result=result.source_result)

    @property
    def _file_roots(self) -> list[str]:
        roots = self._state.get("file_roots")
        return [root for root in roots if isinstance(root, str)] if isinstance(roots, list) else []

    async def execute(self, request: SandboxExecuteRequest) -> SandboxExecuteResult:
        if not isinstance(self._state.get("host_workspace"), str):
            raise RuntimeError("Local host sandbox is not created")
        shell = self._state.get("shell")
        timeout = self._state.get("timeout_seconds")
        return await self._calls.execute(
            LocalHostExecuteRequest(
                command=request.command,
                cwd=request.cwd,
                shell=cast(Literal["bash", "sh"], shell if shell in {"bash", "sh"} else "bash"),
                timeout_seconds=request.timeout_seconds
                or (timeout if isinstance(timeout, int) else _DEFAULT_EXEC_TIMEOUT_SECONDS),
                env=with_command_shell(request.env, self._definition.shell or "bash"),
            ),
            at_most_once=request.retry_mode == "at_most_once",
        )

    async def read_file(self, request: SandboxReadFileRequest) -> SandboxReadFileResult:
        host_workspace = self._state.get("host_workspace")
        if not isinstance(host_workspace, str):
            raise RuntimeError("Local host sandbox is not created")
        with raising_file_not_found(request.path):
            return await self._calls.read_file(
                LocalHostReadFileRequest(
                    host_workspace=host_workspace,
                    workspace=self.workspace,
                    path=request.path,
                    max_bytes=request.max_bytes,
                    file_roots=self._file_roots,
                )
            )


class LocalHostCreateRequest(RuntimeModel):
    sandbox_id: str
    workspace: str | None = None
    delete_on_cleanup: bool = True


class LocalHostCreateResult(RuntimeModel):
    host_workspace: str


class LocalHostExecuteRequest(RuntimeModel):
    command: str
    cwd: str
    shell: Literal["bash", "sh"]
    timeout_seconds: Annotated[int, Field(ge=1)]
    env: dict[str, str] = Field(default_factory=dict)


class LocalHostDeleteRequest(RuntimeModel):
    host_workspace: str
    workspace: str | None = None
    delete_workspace: bool = True
    file_roots: list[str] = Field(default_factory=list)


class LocalHostReadFileRequest(RuntimeModel):
    host_workspace: str
    workspace: str
    path: str
    max_bytes: Annotated[int, Field(gt=0)]
    file_roots: list[str] = Field(default_factory=list)


class LocalHostWriteFilesRequest(RuntimeModel):
    host_folder: str
    source: FileSource
    replace: bool = False


class LocalHostWriteFilesResult(RuntimeModel):
    source_result: JsonValue = None


async def create_local_host_workspace(request: LocalHostCreateRequest) -> LocalHostCreateResult:
    """Create the sandbox's workspace folder, or reuse it."""

    return LocalHostCreateResult(
        host_workspace=await asyncio.to_thread(_create_local_host_workspace, request)
    )


def _create_local_host_workspace(request: LocalHostCreateRequest) -> str:
    folder = (
        _workspaces_parent() / _stable_slug(request.sandbox_id)
        if request.workspace is None
        else Path(os.path.abspath(request.workspace))  # noqa: PTH100
    )
    if request.delete_on_cleanup:
        # Refused before the Session runs, so a workspace the delete would refuse holds no work.
        _deletable_workspace(str(folder), request.workspace)
    folder.mkdir(parents=True, exist_ok=True)
    return str(folder)


async def run_local_host_command(
    request: LocalHostExecuteRequest, partial_results: SandboxPartialResults | None
) -> SandboxExecuteResult:
    """Run the command on the host, feeding its stderr to ``partial_results`` as it arrives.

    The local host does not redact its output, partial or final (see the TODO below).
    """

    # TODO: restrict the child env to an allowlist instead of inheriting os.environ, so agent
    # commands cannot read the worker's secrets; redact secrets from captured output too.
    env = {**os.environ, **request.env} if request.env else None
    # TODO: contain request.cwd within the sandbox workspace so commands cannot escape it.
    # TODO: on POSIX, `-lc` sources the host login profile, which can rewrite PATH or print to
    # stdout and corrupt the helper's JSON. Unlike Docker's controlled image, the host profile is
    # untrusted — consider dropping `-l` (Windows already starts Git Bash without it).
    process = await asyncio.create_subprocess_exec(
        *_host_shell_args(request.shell),
        # The worker's own interpreter runs the helper: its packages hold this helper version,
        # so nothing is installed, whatever `python3` the login profile puts first.
        helper_command_on(sys.executable, request.command),
        cwd=request.cwd,
        env=env,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE,
        start_new_session=True,
        creationflags=process_tree.windows_creation_flags() if os.name == "nt" else 0,
    )
    job = await _contain_on_windows(process) if os.name == "nt" else None
    assert process.stdout is not None and process.stderr is not None
    stdout = bytearray()
    reading_stdout = asyncio.create_task(_read_into(process.stdout, stdout))
    stderr = bytearray()
    try:
        async with asyncio.timeout(request.timeout_seconds):
            # Read stderr as it arrives: the helper forwards a running command's output there.
            while chunk := await process.stderr.read(_OUTPUT_CHUNK_BYTES):
                stderr += chunk
                if partial_results is not None:
                    # Decoding each chunk alone is safe: frame lines are ASCII, so a split
                    # character can only garble a non-frame line, which is dropped.
                    await partial_results.feed_stderr(chunk.decode("utf-8", errors="replace"))
            await process.wait()
            # A process the command started in a session of its own can keep stdout open after the
            # command ends: the timeout bounds the wait for it.
            await reading_stdout
    except TimeoutError:
        await _stop_command(process, job)
        await process.wait()
        return SandboxExecuteResult(
            stdout=_decode(bytes(stdout)),
            stderr="Local host sandbox command timed out",
            exit_code=_TIMEOUT_EXIT_CODE,
        )
    finally:
        # Such a process escapes the stop and may keep stdout open: stop reading what it writes.
        reading_stdout.cancel()
        # A cancelled activity stops the command instead of leaving it running until its timeout.
        if process.returncode is None:
            await _stop_command(process, job)
        if job is not None:
            with suppress(OSError):
                job.close()
    return SandboxExecuteResult(
        stdout=_decode(bytes(stdout)),
        stderr=sandbox_helpers.partial_result_frames.remove_frames(_decode(bytes(stderr))),
        exit_code=_returncode(process),
    )


def _host_shell_args(shell: Literal["bash", "sh"]) -> list[str]:
    """The shell and its options that run a command string on this host.

    On Windows, a bare ``bash`` finds the WSL launcher in the system folder before any ``PATH``
    entry, and Git for Windows puts no ``bash`` or ``sh`` on ``PATH`` by default, so Git Bash is
    looked up instead; it runs ``sh`` commands too. It starts without a login profile: the helper
    runs on the worker's interpreter by its full path, and starts the agent's command in a shell
    of its own.
    """

    if os.name != "nt":
        return [shell, "-lc"]
    git_bash = windows_bash_path()
    if git_bash is None:
        raise FileNotFoundError(
            "The local host sandbox needs Git Bash on Windows: install Git for Windows."
        )
    return [git_bash, "-c"]


async def _read_into(stream: asyncio.StreamReader, output: bytearray) -> None:
    """Add what ``stream`` delivers to ``output`` as it arrives: a read stopped early keeps it."""

    while chunk := await stream.read(_OUTPUT_CHUNK_BYTES):
        output += chunk


async def _contain_on_windows(process: asyncio.subprocess.Process) -> "ProcessTreeJob | None":
    """Put the suspended shell in a job that every process it starts joins, then resume it."""

    def refused(error: OSError) -> None:
        # The stop then falls back to `taskkill /T`, which leaves running what Git Bash started.
        logger.warning(
            "Windows refused a Job Object for a local host command",
            pid=process.pid,
            winerror=getattr(error, "winerror", None),
            error_type=type(error).__name__,
        )

    try:
        return process_tree.contain(process.pid, on_refused=refused)
    except BaseException:
        with suppress(ProcessLookupError):
            process.kill()
        await process.wait()
        raise


async def _stop_command(
    process: asyncio.subprocess.Process, job: "ProcessTreeJob | None" = None
) -> None:
    """Stop the shell and every process it started, such as the sandbox helper and its command.

    The shell leads its own process group (``start_new_session``), but the helper runs the agent's
    command in a session of its own. So the group first gets SIGTERM, on which the helper stops its
    command's processes, then SIGKILL for whatever is left.
    """

    if os.name == "nt":
        await _stop_windows_process_tree(process, job)
        return
    with suppress(ProcessLookupError):
        os.killpg(process.pid, signal.SIGTERM)
    try:
        with suppress(TimeoutError):
            async with asyncio.timeout(_STOP_GRACE_SECONDS):
                await process.wait()
    finally:
        # Also when a second cancellation cuts the grace short.
        with suppress(ProcessLookupError):
            os.killpg(process.pid, signal.SIGKILL)


async def _stop_windows_process_tree(
    process: asyncio.subprocess.Process, job: "ProcessTreeJob | None"
) -> None:
    # Windows has no process group to signal, and killing the shell alone would leave the helper
    # and the agent's command running.
    try:
        await asyncio.to_thread(
            process_tree.stop_windows_tree, process.pid, job, timeout_seconds=_STOP_GRACE_SECONDS
        )
    finally:
        # Also when a second cancellation cuts the stop short.
        with suppress(ProcessLookupError):
            process.kill()


def _returncode(process: asyncio.subprocess.Process) -> int:
    returncode = process.returncode
    assert returncode is not None
    return returncode


async def read_local_host_file(request: LocalHostReadFileRequest) -> SandboxReadFileResult:
    """Read a file of the workspace, or of a folder the sandbox wrote files to."""

    file_root = next(
        (
            root
            for root in request.file_roots
            if request.path == root or request.path.startswith(f"{root}/")
        ),
        None,
    )
    path = (
        resolve_host_workspace_path(_owned_file_folder(file_root), file_root, request.path)
        if file_root is not None
        else resolve_host_workspace_path(request.host_workspace, request.workspace, request.path)
    )
    try:
        content = await asyncio.to_thread(path.read_bytes)
    except FileNotFoundError:
        raise SandboxFileNotFoundError(request.path) from None
    if len(content) > request.max_bytes:
        raise RuntimeError("Sandbox file exceeds max_bytes")
    return SandboxReadFileResult(
        content_base64=base64.b64encode(content).decode("ascii"),
        size_bytes=len(content),
    )


async def delete_local_host(request: LocalHostDeleteRequest) -> None:
    """Delete the workspace, when the sandbox owns it, and the folders it wrote files to."""

    if request.delete_workspace:
        workspace = _deletable_workspace(request.host_workspace, request.workspace)
        # The workspace holds whatever the agent's commands left, which the worker may be unable
        # to delete, so its removal stays best effort.
        with suppress(OSError):
            await asyncio.to_thread(remove_tree, workspace)
    # The file roots sit outside the workspace and belong to the sandbox, so a kept workspace
    # does not keep them. The agent's commands run on the host and can leave there what the worker
    # cannot delete, so a leftover is logged rather than failing the Session at teardown.
    for folder in request.file_roots:
        await asyncio.to_thread(remove_file_root, _owned_file_folder(folder))


async def write_local_host_files(request: LocalHostWriteFilesRequest) -> LocalHostWriteFilesResult:
    """Write files into a folder the sandbox owns."""

    resolved = await resolve_file_source(request.source)
    folder = _owned_file_folder(request.host_folder)
    if request.replace:
        # A file left behind would mix stale content into the new root, so a failure propagates.
        await asyncio.to_thread(remove_tree, folder)
    await asyncio.to_thread(write_files_to_folder, folder, resolved.files)
    return LocalHostWriteFilesResult(source_result=resolved.result)


def _files_parent() -> Path:
    if _FILE_TOOLS_TEMPORARY_ROOT.is_dir():
        return _FILE_TOOLS_TEMPORARY_ROOT / _LOCAL_HOST_FILES_ROOT
    return path_policy.system_temporary_host_files_parent()


def _workspaces_parent() -> Path:
    return Path.home() / ".cache" / _LOCAL_HOST_WORKSPACE_ROOT


def _deletable_workspace(host_workspace: str, caller_workspace: str | None) -> Path:
    """Refuse a workspace this definition does not own: a restored state must not redirect a delete.

    Without a caller workspace, only a folder the driver creates under its cache root qualifies.
    A caller workspace must be absolute, match the definition, and contain neither the home
    folder nor the working folder.
    """

    folder = Path(host_workspace)
    if caller_workspace is None:
        if folder.parent != _workspaces_parent() or folder.name == "..":
            raise RuntimeError(f"refusing to delete unexpected local host workspace {folder}")
        return folder
    if not Path(caller_workspace).is_absolute():
        raise ValueError(
            f"refusing to delete the relative local host workspace {caller_workspace!r}; "
            "pass an absolute path or delete_on_cleanup=False"
        )
    if folder != Path(os.path.abspath(caller_workspace)):  # noqa: PTH100
        raise RuntimeError(f"refusing to delete unexpected local host workspace {folder}")
    resolved = folder.resolve()
    if Path.home().resolve().is_relative_to(resolved) or Path.cwd().resolve().is_relative_to(
        resolved
    ):
        raise ValueError(
            f"refusing to delete the local host workspace {folder}: it contains the home folder "
            "or the working folder; pass delete_on_cleanup=False"
        )
    return folder


def _owned_file_folder(host_folder: str) -> Path:
    """Refuse a folder this driver did not create: a restored state must not redirect a delete."""

    folder = Path(host_folder)
    if folder.parent.parent != _files_parent():
        raise RuntimeError(f"refusing to use unexpected local host file folder {folder}")
    return folder


def _decode(value: bytes | str | None) -> str:
    if value is None:
        return ""
    if isinstance(value, str):
        return value
    return value.decode("utf-8", errors="replace")


def _stable_slug(raw: str) -> str:
    safe = "".join(
        character if character.isalnum() or character in "-_." else "-" for character in raw
    ).strip("-_.")
    return f"{safe[:48] or 'sandbox'}-{hashlib.sha256(raw.encode()).hexdigest()[:8]}"
