"""Host-local sandbox driver, and the calls it makes on the host.

DANGER: this executor runs model-generated commands directly in the worker process
with no container or isolation. It is a dev/CI-only convenience, gated behind the
ALLOW_DANGEROUS_LOCAL_HOST env flag. Further guardrails (env allowlist, output
redaction) are intentionally not in this skeleton yet.
"""

import asyncio
import base64
import hashlib
import math
import os
import shutil
import signal
import subprocess
import sys
import tempfile
import threading
import time
import uuid
from collections.abc import AsyncIterator, Callable, Mapping, Sequence
from contextlib import asynccontextmanager, suppress
from pathlib import Path
from typing import TYPE_CHECKING, Annotated, Literal, NamedTuple, Protocol, cast

from pydantic import Field, JsonValue

from .... import sandbox_helpers
from ....sandbox_helpers import path_policy, process_tree
from ....sandbox_helpers.shell import (
    windows_bash_path,
    with_command_shell,
)
from ...capabilities.partial_results import ActionResultReporter
from ...errors import ApplicationFailure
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
    HostFolderRefusedError,
    ResolvedFile,
    SandboxWriteFilesRequest,
    SandboxWriteFilesResult,
    looks_like_a_private_host_folder,
    make_existing_private_host_folder,
    make_private_host_folder,
    normalized_sandbox_root,
    private_host_folders,
    remove_file_root,
    remove_tree,
    resolve_file_source,
    write_files_to_folder,
)
from ..in_process import InProcessRetry, call_in_process
from ..partial_results import SandboxPartialResults, command_partial_results_target
from ..paths import new_local_sandbox_id, read_host_workspace_file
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
from . import _posix_spawn

if TYPE_CHECKING:
    from ....sandbox_helpers.processes.windows import ProcessTreeJob

logger = get_logger(__name__)

_LOCAL_HOST_SANDBOX_ID_PREFIX = "agents-sdk-local-host-"
_LOCAL_HOST_WORKSPACE_ROOT = "mistral-vibe-harness-local-host"
_LOCAL_HOST_FILES_ROOT = path_policy.HOST_FILES_FOLDER_NAME
_COMMAND_GROUPS_SUFFIX = ".command-groups"
# The file tools reach only the workspace and /tmp, or, on a host without /tmp such as Windows,
# the files folder in the system temporary directory. That directory is often elsewhere
# (/var/folders on macOS), so written files go under /tmp when the host has one.
_FILE_TOOLS_TEMPORARY_ROOT = Path("/tmp")  # noqa: S108
_DEFAULT_EXEC_TIMEOUT_SECONDS = 600
_TIMEOUT_EXIT_CODE = 124
_OUTPUT_CHUNK_BYTES = 64 * 1024
# How long the shell and the helper get to stop the command before they are killed.
_STOP_GRACE_SECONDS = PROCESS_GROUP_STOP_GRACE_SECONDS
_PS_TIMEOUT_SECONDS = 10
_SHELL_EXIT_POLL_SECONDS = 0.05
_COMMAND_GROUPS_LOCK = threading.Lock()
# How often a stop checks whether the stopped process group has ended, as the sandbox's stop does.
_STOP_POLL_SECONDS = 0.1
_ALLOW_ENV = "ALLOW_DANGEROUS_LOCAL_HOST"
_KEPT_COMMAND_GROUPS_MARKER_NAME = ".kept"
_kept_command_groups_lock = threading.Lock()
_kept_command_groups_paths: set[str] = set()
# The directory the worker imported this harness from, which holds its `mistralai` package.
_WORKER_HARNESS_DIRECTORY = str(
    Path(sandbox_helpers.__file__).parents[len(sandbox_helpers.__name__.split("."))]
)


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
        # A host that publishes in this process gives the command its call's reporter.
        reporter = command_partial_results_target()
        return await call_in_process(
            lambda: run_local_host_command(
                request,
                # Each attempt builds its result so far anew.
                SandboxPartialResults(reporter, redact=lambda text: text)
                if isinstance(reporter, ActionResultReporter)
                else None,
            ),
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
            sandbox_id = new_local_sandbox_id(
                _LOCAL_HOST_SANDBOX_ID_PREFIX,
                self._calls.execution_id,
                self._definition.instance_id,
            )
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
                command_groups=self._command_groups,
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
    def _command_groups(self) -> str | None:
        sandbox_id = self._state.get("sandbox_id")
        if os.name == "nt" or not isinstance(sandbox_id, str):
            return None
        return str(_files_parent() / f"{_stable_slug(sandbox_id)}{_COMMAND_GROUPS_SUFFIX}")

    @property
    def _file_roots(self) -> list[str]:
        roots = self._state.get("file_roots")
        return [root for root in roots if isinstance(root, str)] if isinstance(roots, list) else []

    async def execute(self, request: SandboxExecuteRequest) -> SandboxExecuteResult:
        if not isinstance(self._state.get("host_workspace"), str):
            raise RuntimeError("Local host sandbox is not created")
        shell = self._state.get("shell")
        timeout = self._state.get("timeout_seconds")
        env = with_command_shell(request.env, self._definition.shell or "bash")
        return await self._calls.execute(
            LocalHostExecuteRequest(
                command=request.command,
                cwd=request.cwd,
                shell=cast(Literal["bash", "sh"], shell if shell in {"bash", "sh"} else "bash"),
                timeout_seconds=request.timeout_seconds
                or (timeout if isinstance(timeout, int) else _DEFAULT_EXEC_TIMEOUT_SECONDS),
                env=env,
                command_groups=self._command_groups,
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
    command_groups: str | None = Field(default=None, exclude_if=lambda folder: folder is None)


class LocalHostDeleteRequest(RuntimeModel):
    host_workspace: str
    workspace: str | None = None
    delete_workspace: bool = True
    file_roots: list[str] = Field(default_factory=list)
    command_groups: str | None = Field(default=None, exclude_if=lambda folder: folder is None)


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

    host_workspace = await asyncio.to_thread(_create_local_host_workspace, request)
    if os.name != "nt":
        await _reap_stale_command_groups(
            _files_parent() / f"{_stable_slug(request.sandbox_id)}{_COMMAND_GROUPS_SUFFIX}"
        )
    return LocalHostCreateResult(host_workspace=host_workspace)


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


def _command_env(overrides: Mapping[str, str]) -> dict[str, str] | None:
    """The environment a local host command runs with: this process's, plus the overrides.

    On Windows it also marks this process as the parent of a process server the command starts.
    """
    if os.name == "nt":
        # The fold is a no-op on an empty override, so no overrides needs no special case.
        return process_tree.windows_command_env(
            process_tree.merge_env_case_insensitive(os.environ, overrides)
        )
    return {**os.environ, **overrides} if overrides else None


async def run_local_host_command(
    request: LocalHostExecuteRequest, partial_results: SandboxPartialResults | None
) -> SandboxExecuteResult:
    """Run the command on the host, feeding its stderr to ``partial_results`` as it arrives.

    The local host does not redact its output, partial or final. The command's process groups are
    recorded in a folder of their own in the folder of written files, once
    ``make_private_host_folder`` makes both private to the user. When it refuses either, the
    command runs without records, as when they cannot be written.
    """

    env = _command_env(request.env)
    command_groups = _owned_command_groups(request.command_groups)
    if command_groups is not None:
        try:
            await _posix_spawn.run_in_executor(
                "captured", make_private_host_folder, _files_parent()
            )
            await _posix_spawn.run_in_executor("captured", make_private_host_folder, command_groups)
        except (OSError, HostFolderRefusedError, _posix_spawn.PosixSpawnBackpressureError) as error:
            logger.warning(
                "The local host sandbox cannot record its command's process groups",
                error_type=type(error).__name__,
                error=str(error),
            )
            command_groups = None
    if command_groups is not None:
        env = {**(env or os.environ), sandbox_helpers.COMMAND_GROUPS_ENV: str(command_groups)}
    argv = [
        *_host_shell_args(request.shell),
        # The worker's own interpreter runs the helper only from the harness the worker
        # imported, whatever `python3` the login profile puts first and wherever the harness is
        # installed: that installed copy is a better source than one in the temporary
        # directory. A command another harness version built, such as one an activity retried
        # after an upgrade carries, is not this worker's helper command and runs as given.
        helper_command_on(
            sys.executable, request.command, harness_directory=_WORKER_HARNESS_DIRECTORY
        ),
    ]
    try:
        process = await _spawn_host_command(argv, cwd=request.cwd, env=env)
    except _posix_spawn.PosixSpawnBackpressureError as error:
        raise ApplicationFailure(str(error), retryable=False) from error
    job = await _contain_on_windows(process) if os.name == "nt" else None
    assert process.stdout is not None and process.stderr is not None
    stdout = bytearray()
    reading_stdout = asyncio.create_task(_read_into(process.stdout, stdout))
    stderr = bytearray()
    refreshing: asyncio.Task[None] | None = None
    try:
        if command_groups is not None:
            try:
                await _posix_spawn.run_in_executor(
                    "captured", (command_groups / str(process.pid)).touch
                )
            except OSError:
                pass
            except _posix_spawn.PosixSpawnBackpressureError as error:
                logger.debug(
                    "The local host sandbox's captured executor is saturated: "
                    "skipping this command's process-group touch record",
                    error_type=type(error).__name__,
                )
            refreshing = asyncio.create_task(_refresh_when_shell_ends(process, command_groups))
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
            # command ends: the timeout bounds the wait for it, and leaves the reading on.
            await asyncio.shield(reading_stdout)
    except TimeoutError:
        loop = asyncio.get_running_loop()
        stopping = loop.time()
        await _stop_command(process, job)
        await process.wait()
        # The helper answers as it stops; the pipe may still hold the end of its answer. A process
        # that escaped the stop may keep stdout open: the stop's grace bounds the wait for it.
        await asyncio.wait(
            {reading_stdout}, timeout=max(stopping + _STOP_GRACE_SECONDS - loop.time(), 0)
        )
        return SandboxExecuteResult(
            stdout=_decode(bytes(stdout)),
            stderr="Local host sandbox command timed out",
            exit_code=_TIMEOUT_EXIT_CODE,
        )
    finally:
        # A cancelled activity stops the command instead of leaving it running until its timeout.
        # The reading goes on meanwhile: the stopped helper writes its answer, which must not wait
        # on a full pipe until the stop kills it.
        if process.returncode is None:
            await _stop_command(process, job)
        # A process that escaped the stop may keep stdout open: stop reading what it writes.
        reading_stdout.cancel()
        if job is not None:
            with suppress(OSError):
                job.close()
        if refreshing is not None and command_groups is not None:
            recorded_at_exit = refreshing.done() and not refreshing.cancelled()
            refreshing.cancel()
            try:
                if not recorded_at_exit and process.returncode is not None:
                    await _posix_spawn.run_in_executor(
                        "captured", _refresh_command_groups, command_groups, process.pid
                    )
                await _posix_spawn.run_in_executor(
                    "captured", _refresh_command_groups, command_groups, None
                )
            except OSError:
                pass
            except _posix_spawn.PosixSpawnBackpressureError as error:
                logger.debug(
                    "The local host sandbox's captured executor is saturated: "
                    "skipping command-group bookkeeping at command end",
                    error_type=type(error).__name__,
                )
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


_HostProcess = _posix_spawn.HostProcess


async def _spawn_host_command(
    argv: Sequence[str], *, cwd: str, env: dict[str, str] | None
) -> _HostProcess:
    return await _posix_spawn.spawn_host_command(argv, cwd=cwd, env=env)


async def _contain_on_windows(process: _HostProcess) -> "ProcessTreeJob | None":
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


async def _stop_command(process: _HostProcess, job: "ProcessTreeJob | None" = None) -> None:
    """Stop the shell and every process it started, such as the sandbox helper and its command.

    The shell leads its own process group (``start_new_session``), but the helper runs the agent's
    command in a session of its own. So the group first gets SIGTERM, on which the helper stops its
    command's processes and writes its answer, then SIGKILL for whatever is left once the grace
    passes. A shell that does not run the helper in its own process ends on SIGTERM before the
    helper does: the stop waits for the whole group, as the sandbox's process group stop does.
    """

    if os.name == "nt":
        await _stop_windows_process_tree(process, job)
        return
    # EPERM: see `_kill_process_group`, which logs it when SIGKILL is refused too.
    with suppress(ProcessLookupError, PermissionError):
        os.killpg(process.pid, signal.SIGTERM)
    try:
        with suppress(TimeoutError):
            async with asyncio.timeout(_STOP_GRACE_SECONDS):
                await process.wait()
                while _process_group_is_alive(process.pid):
                    await asyncio.sleep(_STOP_POLL_SECONDS)
    finally:
        # Also when a second cancellation cuts the grace short.
        _kill_process_group(process.pid)


def _process_group_is_alive(group: int) -> bool:
    """Whether a process of the group may still run.

    EPERM counts as ended: on macOS it means a group of only exited processes; otherwise a process
    this worker may not signal, which no wait stops either.
    """

    try:
        os.killpg(group, 0)
    except (ProcessLookupError, PermissionError):
        return False
    return True


def _kill_process_group(group: int) -> None:
    """Send SIGKILL to what is left of a command's process group.

    EPERM does not fail the command: on macOS it means a group of only exited processes, such as a
    shell between its exit and its reaping; otherwise a process this worker may not signal.
    """

    try:
        os.killpg(group, signal.SIGKILL)
    except ProcessLookupError:
        pass
    except PermissionError:
        logger.warning(
            "A local host command's process group refused SIGKILL: on macOS it may hold only "
            "exited processes; otherwise a process this worker may not signal keeps running",
            process_group=group,
        )


async def _stop_windows_process_tree(process: _HostProcess, job: "ProcessTreeJob | None") -> None:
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


def _owned_command_groups(folder: str | None) -> Path | None:
    """Refuse a folder this driver did not name: its groups are stopped when the sandbox ends."""

    if folder is None or os.name == "nt":
        return None
    path = Path(folder)
    if path.parent != _files_parent() or not path.name.endswith(_COMMAND_GROUPS_SUFFIX):
        raise HostFolderRefusedError(
            f"refusing to use unexpected local host command groups folder {path}"
        )
    return path


class _Process(NamedTuple):
    pid: int
    group: int
    started: str


def _list_processes() -> list[_Process] | None:
    """Every process of the host, or None when `ps` cannot list them."""

    env = {**os.environ, "LC_ALL": "C"}
    stdout_text: str | None = None
    if _posix_spawn.posix_spawn_usable():
        ps = shutil.which("ps")
        if ps is not None:
            try:
                posix_result = _posix_spawn.run_posix_captured(
                    [ps, "-A", "-o", "pid=,pgid=,lstart="],
                    env=env,
                    timeout=_PS_TIMEOUT_SECONDS,
                )
            except NotImplementedError:
                pass
            except OSError as error:
                logger.warning(
                    "Listing the host's processes failed: "
                    "leftover command processes are not tracked",
                    error_type=type(error).__name__,
                )
                return None
            else:
                if posix_result is None or posix_result[0] != 0:
                    logger.warning(
                        "Listing the host's processes failed: "
                        "leftover command processes are not tracked",
                        error_type="TimeoutExpired"
                        if posix_result is None
                        else "CalledProcessError",
                    )
                    return None
                stdout_text = posix_result[1].decode("utf-8", errors="replace")
    if stdout_text is None:
        try:
            listed = subprocess.run(  # noqa: S603
                ["ps", "-A", "-o", "pid=,pgid=,lstart="],  # noqa: S607
                capture_output=True,
                text=True,
                timeout=_PS_TIMEOUT_SECONDS,
                check=True,
                env=env,
            )
        except (OSError, subprocess.SubprocessError) as error:
            logger.warning(
                "Listing the host's processes failed: leftover command processes are not tracked",
                error_type=type(error).__name__,
            )
            return None
        stdout_text = listed.stdout
    processes: list[_Process] = []
    for line in stdout_text.splitlines():
        fields = line.split()
        if len(fields) > 2 and fields[0].isdigit() and fields[1].isdigit():
            processes.append(_Process(int(fields[0]), int(fields[1]), " ".join(fields[2:])))
    return processes


def _recorded_group(name: str) -> tuple[int, int] | None:
    """The command's shell group and the group a record named ``name`` holds, or None.

    The host records a command's shell group as `<group>`, the helper the group it runs the
    agent's command in as `<shell group>-<group>`.
    """

    shell, _, group = name.partition("-")
    if not shell.isdigit() or not (group or shell).isdigit():
        return None
    return int(shell), int(group or shell)


def _read_members(path: Path, group: int) -> list[_Process] | None:
    """The members recorded for ``group``, [] for a group not seen yet, or None."""

    try:
        lines = path.read_text(encoding="utf-8").splitlines()
    except (OSError, UnicodeDecodeError):
        return None
    members: list[_Process] = []
    for line in lines:
        pid, _, started = line.partition("\t")
        if not pid.isdigit() or not started:
            return None
        members.append(_Process(int(pid), group, started))
    return members


def _write_members(path: Path, members: list[_Process]) -> None:
    written = path.with_name(f".{path.name}.{uuid.uuid4().hex}")
    written.write_text("".join(f"{pid}\t{started}\n" for pid, _, started in members), "utf-8")
    os.replace(written, path)


def _started_at(process: _Process) -> float | None:
    try:
        return time.mktime(time.strptime(process.started, "%a %b %d %H:%M:%S %Y"))
    except ValueError:
        return None


def _proven_members(
    group: int, recorded: list[_Process], processes: list[_Process], recorded_at: float | None
) -> list[_Process]:
    """The group's members now, when a recorded member still runs, or, for a record with no
    members yet, a member that started no later than the record was written at ``recorded_at``:
    no group id is reused while a process of the group runs. Otherwise none, the group being gone
    or no longer provably the command's."""

    current = [process for process in processes if process.group == group]
    if any(member in current for member in recorded):
        return current
    if not recorded and recorded_at is not None:
        started = [_started_at(process) for process in current]
        if any(at is not None and at <= recorded_at for at in started):
            return current
    return []


def _refresh_command_groups(folder: Path, ended: int | None) -> None:
    """Record who runs in each group, and forget a group that ended or that is no longer provably
    a command's.

    Called as the command whose shell group is ``ended`` ends, it takes every process of that
    group and of each group its helper recorded, whatever an earlier refresh recorded while the
    command ran: their leaders have just ended, so their ids were not reused in between unless the
    group ended at that moment.
    """

    with _COMMAND_GROUPS_LOCK:
        _refresh_command_groups_locked(folder, ended)


def _refresh_command_groups_locked(folder: Path, ended: int | None) -> None:
    listed_at = time.time()
    processes = _list_processes()
    if processes is None:
        return
    for name in os.listdir(folder) if folder.is_dir() else []:
        record = _recorded_group(name)
        if record is None:
            continue
        shell, group = record
        path = folder / name
        try:
            recorded_at = path.stat().st_mtime
        except OSError:
            continue
        if recorded_at > listed_at:
            # Written after this snapshot: what it holds is newer than the processes listed here.
            continue
        recorded = _read_members(path, group)
        if recorded is None:
            continue
        members = _proven_members(group, recorded, processes, recorded_at)
        current = [process for process in processes if process.group == group]
        if shell == ended and not any(process.pid == group for process in current):
            members = current
        if members:
            _write_members(path, members)
        else:
            with suppress(FileNotFoundError):
                path.unlink()


def _proven_groups(folder: Path) -> dict[int, list[_Process]] | None:
    """The folder's recorded groups still proven running, or None when `ps` fails.

    Mirrors `_still_proven`'s convention: `ps` failing is distinct from `ps`
    succeeding with nothing proven (`{}`), so a caller can keep the prior known
    state instead of treating a transient `ps` failure as "all groups ended".
    """

    with _COMMAND_GROUPS_LOCK:
        return _proven_groups_locked(folder)


def _proven_groups_locked(folder: Path) -> dict[int, list[_Process]] | None:
    processes = _list_processes()
    if processes is None:
        return None
    if not folder.is_dir():
        return {}
    groups: dict[int, list[_Process]] = {}
    for name in os.listdir(folder):
        record = _recorded_group(name)
        if record is None:
            continue
        path = folder / name
        recorded = _read_members(path, record[1])
        try:
            recorded_at = path.stat().st_mtime
        except OSError:
            continue
        if recorded is not None:
            members = _proven_members(record[1], recorded, processes, recorded_at)
            if members:
                groups[record[1]] = members
    return groups


async def _run_captured_or_none[T](fn: Callable[..., T], *args: object) -> T | None:
    try:
        return await _posix_spawn.run_in_executor("captured", fn, *args)
    except _posix_spawn.PosixSpawnBackpressureError as error:
        logger.warning(
            "The local host sandbox's captured executor is saturated: "
            "skipping this round of process-group bookkeeping",
            error_type=type(error).__name__,
        )
        return None


class _TeardownDiscoveryTimedOutError(Exception):
    pass


async def _discover_for_teardown[T](fn: Callable[..., T], *args: object) -> T:
    loop = asyncio.get_running_loop()
    cf_future = _posix_spawn.submit_teardown(fn, *args)
    timeout = _posix_spawn.executor_limits().teardown_discovery_timeout_s
    try:
        return await asyncio.wait_for(asyncio.wrap_future(cf_future, loop=loop), timeout=timeout)
    except TimeoutError as error:
        raise _TeardownDiscoveryTimedOutError from error


def _kept_marker(folder: Path) -> Path:
    return folder / _KEPT_COMMAND_GROUPS_MARKER_NAME


_command_groups_folder_locks: dict[str, asyncio.Lock] = {}
_command_groups_folder_lock_refcounts: dict[str, int] = {}


@asynccontextmanager
async def _locked_command_groups_folder(folder: Path) -> AsyncIterator[None]:
    key = os.path.realpath(folder)
    lock = _command_groups_folder_locks.setdefault(key, asyncio.Lock())
    _command_groups_folder_lock_refcounts[key] = (
        _command_groups_folder_lock_refcounts.get(key, 0) + 1
    )
    try:
        async with lock:
            yield
    finally:
        _command_groups_folder_lock_refcounts[key] -= 1
        if _command_groups_folder_lock_refcounts[key] <= 0:
            del _command_groups_folder_lock_refcounts[key]
            _command_groups_folder_locks.pop(key, None)


def kept_command_groups_count() -> int:
    """How many command-groups folders a sweep still keeps on disk.

    A diagnostic for a log line, not a gate on what a caller may touch: it only reads each
    sibling folder's own mode, through ``looks_like_a_private_host_folder``, rather than making
    it private, so counting the kept folders next to one a caller is reusing never changes modes
    those unrelated folders already had.
    """

    parent = _files_parent()
    try:
        if not parent.is_dir():
            return 0
        names = os.listdir(parent)
    except OSError:
        return 0
    count = 0
    for name in names:
        if not name.endswith(_COMMAND_GROUPS_SUFFIX):
            continue
        folder = parent / name
        try:
            if not folder.is_dir():
                continue
        except OSError:
            continue
        if (
            _kept_marker(folder).exists()
            and looks_like_a_private_host_folder(parent)
            and looks_like_a_private_host_folder(folder)
        ):
            count += 1
    return count


def _kept_marker_time(folder: Path) -> float | None:
    try:
        return float(_kept_marker(folder).read_text(encoding="utf-8").strip())
    except (OSError, ValueError):
        return None


def _write_kept_marker(marker: Path, kept_at: float) -> None:
    descriptor, temporary_name = tempfile.mkstemp(
        dir=marker.parent, prefix=f"{marker.name}.", suffix=".tmp"
    )
    temporary = Path(temporary_name)
    try:
        with os.fdopen(descriptor, "w", encoding="utf-8") as stream:
            stream.write(str(kept_at))
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, marker)
    finally:
        with suppress(OSError):
            temporary.unlink()


def _mark_command_groups_kept(folder: Path, *, is_retry: bool) -> None:
    """Record that `folder` is kept pending proof its groups have ended.

    `is_retry` is whether this call is a later sweep's retry of a cutoff it already established
    (`_reap_stale_command_groups` passing its own `kept_before` back into `_stop_command_groups`),
    rather than a fresh teardown call (`kept_before=None`). On a retry, keep the marker's original
    time instead of moving it forward: that time is the cutoff a later sweep preserves a group
    against (`_groups_not_kept_before`), and moving it forward on every inconclusive retry would
    let a command that started after the original cutoff, but before the new one, be swept as if
    it predated the folder being kept. A fresh teardown call always writes the current time, even
    over a marker a previous kept/reused cycle left behind: that marker's cutoff is stale for this
    new teardown, and keeping it would spare a command this teardown should treat as a leftover.
    """

    key = str(folder)
    with _kept_command_groups_lock:
        newly_kept = key not in _kept_command_groups_paths
        _kept_command_groups_paths.add(key)
    marker = _kept_marker(folder)
    kept_at = _kept_marker_time(folder) if is_retry else None
    if kept_at is None:
        if is_retry:
            try:
                kept_at = marker.stat().st_mtime
            except FileNotFoundError:
                kept_at = time.time()
            except OSError:
                kept_at = None
        else:
            kept_at = time.time()
        if kept_at is not None:
            with suppress(OSError):
                _write_kept_marker(marker, kept_at)
    if newly_kept:
        logger.error(
            "Keeping a local host sandbox's command-groups folder on disk until a later sweep "
            "proves its recorded groups have ended",
            folder=key,
        )


def _mark_command_groups_swept(folder: Path) -> None:
    with _kept_command_groups_lock:
        _kept_command_groups_paths.discard(str(folder))
    with suppress(OSError):
        _kept_marker(folder).unlink()


def _groups_not_kept_before(
    groups: dict[int, list[_Process]], kept_before: float
) -> dict[int, list[_Process]]:
    preserved: dict[int, list[_Process]] = {}
    for group, members in groups.items():
        started = [_started_at(process) for process in members]
        if not members or any(at is None or at >= kept_before for at in started):
            preserved[group] = members
    return preserved


async def _stop_command_groups(folder: Path, *, kept_before: float | None = None) -> None:
    async with _locked_command_groups_folder(folder):
        is_retry = kept_before is not None
        try:
            proven = await _discover_for_teardown(_proven_groups, folder)
        except _TeardownDiscoveryTimedOutError:
            logger.error(
                "Teardown could not discover a local host sandbox's process groups in time: "
                "keeping its folder instead of reporting no groups to stop",
            )
            _mark_command_groups_kept(folder, is_retry=is_retry)
            return
        if proven is None:
            logger.error(
                "Teardown could not list processes to discover a local host sandbox's process "
                "groups: keeping its folder instead of reporting no groups to stop",
            )
            _mark_command_groups_kept(folder, is_retry=is_retry)
            return
        groups = proven
        preserved = {} if kept_before is None else _groups_not_kept_before(groups, kept_before)
        groups = {group: members for group, members in groups.items() if group not in preserved}
        stopped = len(groups)
        for group in groups:
            with suppress(ProcessLookupError, PermissionError):
                os.killpg(group, signal.SIGTERM)
        with suppress(TimeoutError):
            async with asyncio.timeout(_STOP_GRACE_SECONDS):
                while groups:
                    await asyncio.sleep(0.1)
                    still = await _run_captured_or_none(_still_proven, groups)
                    groups = groups if still is None else still
        if groups:
            try:
                rechecked = await _discover_for_teardown(_still_proven, groups)
            except _TeardownDiscoveryTimedOutError:
                logger.error(
                    "Teardown could not re-check a local host sandbox's process groups in time: "
                    "keeping its folder instead of reporting no groups to stop",
                )
                _mark_command_groups_kept(folder, is_retry=is_retry)
                return
            if rechecked is None:
                logger.error(
                    "Teardown could not re-list processes to re-check a local host sandbox's "
                    "process groups: keeping its folder instead of reporting its groups ended",
                )
                _mark_command_groups_kept(folder, is_retry=is_retry)
                return
            groups = rechecked
        for group in groups:
            with suppress(ProcessLookupError, PermissionError):
                os.killpg(group, signal.SIGKILL)
        if stopped:
            logger.debug(
                "Stopped the process groups a local host sandbox's commands left running",
                stopped=stopped,
                killed=len(groups),
            )
        if preserved:
            return
        with suppress(OSError):
            await asyncio.to_thread(remove_tree, folder)
        _mark_command_groups_swept(folder)


async def _reap_stale_command_groups(folder: Path) -> None:
    async with _locked_command_groups_folder(folder):
        if not _kept_marker(folder).exists():
            return
        if not private_host_folders((_files_parent(), folder), set()):
            return
        kept_at = _kept_marker_time(folder)
    if kept_at is None:
        logger.warning(
            "Sparing a local host sandbox's kept command-groups folder: its marker's time "
            "could not be parsed",
            folder=str(folder),
            kept_command_groups=await asyncio.to_thread(kept_command_groups_count),
        )
        return
    await _stop_command_groups(folder, kept_before=math.floor(kept_at) - 1)
    if _kept_marker(folder).exists():
        logger.warning(
            "Sparing a local host sandbox's kept command-groups folder: "
            "its recorded groups are not yet provably old enough",
            folder=str(folder),
            kept_command_groups=await asyncio.to_thread(kept_command_groups_count),
        )
    else:
        logger.warning(
            "Reaped a local host sandbox's kept command-groups folder on reuse",
            folder=str(folder),
            kept_command_groups=await asyncio.to_thread(kept_command_groups_count),
        )


def _still_proven(groups: dict[int, list[_Process]]) -> dict[int, list[_Process]] | None:
    """The groups a recorded member still proves are the command's, or None when `ps` fails."""

    processes = _list_processes()
    if processes is None:
        return None
    proven = {
        group: _proven_members(group, members, processes, None) for group, members in groups.items()
    }
    return {group: members for group, members in proven.items() if members}


async def _refresh_when_shell_ends(process: _HostProcess, command_groups: Path) -> None:
    """Record the command's groups once its shell is reaped: ``wait()`` also waits for its pipes."""

    while process.returncode is None:
        await asyncio.sleep(_SHELL_EXIT_POLL_SECONDS)
    try:
        await _posix_spawn.run_in_executor(
            "captured", _refresh_command_groups, command_groups, process.pid
        )
    except OSError:
        pass
    except _posix_spawn.PosixSpawnBackpressureError as error:
        logger.debug(
            "The local host sandbox's captured executor is saturated: "
            "skipping the command-group refresh after its shell ended",
            error_type=type(error).__name__,
        )


def _returncode(process: _HostProcess) -> int:
    returncode = process.returncode
    assert returncode is not None
    return returncode


async def read_local_host_file(request: LocalHostReadFileRequest) -> SandboxReadFileResult:
    """Read a file of the workspace, or of a folder the sandbox wrote files to."""

    try:
        content = await asyncio.to_thread(_read_file, request)
    except FileNotFoundError:
        raise SandboxFileNotFoundError(request.path) from None
    if len(content) > request.max_bytes:
        raise RuntimeError("Sandbox file exceeds max_bytes")
    return SandboxReadFileResult(
        content_base64=base64.b64encode(content).decode("ascii"),
        size_bytes=len(content),
    )


def _read_file(request: LocalHostReadFileRequest) -> bytes:
    """Read the file, after the checks of a folder of written files, in the same call, so no
    wait comes between them."""

    request_path = Path(request.path)
    file_root = next(
        (root for root in request.file_roots if request_path.is_relative_to(Path(root))),
        None,
    )
    if file_root is None:
        host_folder, sandbox_folder = Path(request.host_workspace), request.workspace
    else:
        host_folder, sandbox_folder = _existing_private_file_folder(file_root), file_root
    return read_host_workspace_file(host_folder, sandbox_folder, request.path, request.max_bytes)


async def delete_local_host(request: LocalHostDeleteRequest) -> None:
    """Stop what the sandbox's commands left running, then delete the workspace, when the sandbox
    owns it, and the folders it wrote files to.

    What the commands left running is read from records in a folder of their own in the folder of
    written files. When either folder is refused, a record may name a process group that is not
    the sandbox's, so the delete stops no group, and leaves the refused folder with what it holds.
    The same rule applies to every folder of written files below the files parent.
    """

    command_groups = _owned_command_groups(request.command_groups)
    file_folders = [_owned_file_folder(folder) for folder in request.file_roots]
    refused: set[Path] = set()
    if (
        command_groups is not None
        and os.path.isdir(command_groups)
        and private_host_folders((_files_parent(), command_groups), refused)
    ):
        await _stop_command_groups(command_groups)
    if request.delete_workspace:
        workspace = _deletable_workspace(request.host_workspace, request.workspace)
        # The workspace holds whatever the agent's commands left, which the worker may be unable
        # to delete, so its removal stays best effort.
        with suppress(OSError):
            await asyncio.to_thread(remove_tree, workspace)
    # The file roots sit outside the workspace and belong to the sandbox, so a kept workspace
    # does not keep them. The agent's commands run on the host and can leave there what the worker
    # cannot delete, so a leftover is logged rather than failing the Session at teardown.
    await asyncio.to_thread(_remove_file_folders, file_folders, refused)


def _remove_file_folders(folders: Sequence[Path], refused: set[Path]) -> None:
    """Remove each folder of written files once it and the folders above it are private, checked
    right before its removal, in the same call."""

    for folder in dict.fromkeys(folders):
        if private_host_folders((folder.parent.parent, folder.parent, folder), refused):
            remove_file_root(folder)


async def write_local_host_files(request: LocalHostWriteFilesRequest) -> LocalHostWriteFilesResult:
    """Write files into a folder the sandbox owns."""

    _owned_file_folder(request.host_folder)
    resolved = await resolve_file_source(request.source)
    await asyncio.to_thread(
        _write_file_folder, request.host_folder, resolved.files, replace=request.replace
    )
    return LocalHostWriteFilesResult(source_result=resolved.result)


def _write_file_folder(host_folder: str, files: Sequence[ResolvedFile], *, replace: bool) -> None:
    """Write ``files`` in the folder of written files once it and the folders above it are
    private, checked in the same call as the write, so no wait comes between them."""

    folder = _private_file_folder(host_folder)
    if replace:
        # A file left behind would mix stale content into the new root, so a failure propagates.
        remove_tree(folder)
        make_private_host_folder(folder)
    write_files_to_folder(folder, files)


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
            raise HostFolderRefusedError(
                f"refusing to delete unexpected local host workspace {folder}"
            )
        return folder
    if not Path(caller_workspace).is_absolute():
        raise HostFolderRefusedError(
            f"refusing to delete the relative local host workspace {caller_workspace!r}; "
            "pass an absolute path or delete_on_cleanup=False"
        )
    if folder != Path(os.path.abspath(caller_workspace)):  # noqa: PTH100
        raise HostFolderRefusedError(f"refusing to delete unexpected local host workspace {folder}")
    resolved = folder.resolve()
    if Path.home().resolve().is_relative_to(resolved) or Path.cwd().resolve().is_relative_to(
        resolved
    ):
        raise HostFolderRefusedError(
            f"refusing to delete the local host workspace {folder}: it contains the home folder "
            "or the working folder; pass delete_on_cleanup=False"
        )
    return folder


def _owned_file_folder(host_folder: str) -> Path:
    """Refuse a folder this driver did not create: a restored state must not redirect a delete."""

    folder = Path(host_folder)
    if folder.parent.parent != _files_parent() or ".." in (folder.parent.name, folder.name):
        raise HostFolderRefusedError(f"refusing to use unexpected local host file folder {folder}")
    return folder


def _private_file_folder(host_folder: str) -> Path:
    """Refuse a folder of written files this driver did not create, or one that cannot be made
    private at any level below the files parent: a write must not use a folder another user could
    have made or changed."""

    folder = _owned_file_folder(host_folder)
    for level in (folder.parent.parent, folder.parent, folder):
        make_private_host_folder(level)
    return folder


def _existing_private_file_folder(host_folder: str) -> Path:
    """Refuse a folder of written files this driver did not create, or one that cannot be made
    private at any existing level below the files parent; raise ``FileNotFoundError`` without
    recreating a level that was removed."""

    folder = _owned_file_folder(host_folder)
    for level in (folder.parent.parent, folder.parent, folder):
        make_existing_private_host_folder(level)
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
