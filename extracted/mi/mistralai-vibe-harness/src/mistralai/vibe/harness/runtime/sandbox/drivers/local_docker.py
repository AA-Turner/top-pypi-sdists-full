"""Local Docker-backed sandbox driver, and the calls it makes on the host."""

import asyncio
import base64
import hashlib
import io
import os
import re
import shlex
import tarfile
import tempfile
import time
import uuid
from collections.abc import Sequence
from contextlib import suppress
from pathlib import Path, PurePosixPath
from typing import Annotated, Any, Literal, Protocol, cast

from pydantic import Field, JsonValue

from ....sandbox_helpers.shell import with_command_shell
from ...logging import get_logger
from ...model import RuntimeModel
from ..definitions import (
    DEFAULT_WORKSPACE,
    JsonObject,
    LocalDockerContainerOptions,
    LocalDockerSandboxDefinition,
    SandboxDriver,
    SandboxProvisioningIdentity,
    is_default_container,
)
from ..files import (
    SANDBOX_FILES_ROOT,
    FileSource,
    ResolvedFile,
    SandboxWriteFilesRequest,
    SandboxWriteFilesResult,
    files_to_tar,
    normalized_sandbox_root,
    previous_sandbox_files_folder,
    remove_file,
    remove_tree,
    resolve_file_source,
    sandbox_paths_overlap,
)
from ..in_process import InProcessRetry, call_in_process
from ..paths import new_local_sandbox_id, read_host_workspace_file
from ..port import (
    SANDBOX_ADAPTER_SLACK_SECONDS,
    SandboxExecuteRequest,
    SandboxExecuteResult,
    SandboxFileNotFoundError,
    SandboxReadFileRequest,
    SandboxReadFileResult,
    WorkflowSandboxUnavailableError,
    raising_file_not_found,
)
from ..provisioning import SANDBOX_SETUP_SCRIPT_OUTPUT_TAIL_CHARS, SandboxSetupScriptFailedError

logger = get_logger(__name__)

_LOCAL_DOCKER_SANDBOX_ID_PREFIX = "agents-sdk-local-"
_LOCAL_DOCKER_SETUP_POLL_INTERVAL_SECONDS = 0.1
_CONTAINER_FILES_ROOT = PurePosixPath(SANDBOX_FILES_ROOT)
# How long a command that ignores SIGTERM at its time limit keeps running before SIGKILL. It
# stays well under SANDBOX_ADAPTER_SLACK_SECONDS, so the exec returns before the client gives up.
_LOCAL_DOCKER_KILL_GRACE_SECONDS = 5
# The output of `id -u && id -g`: the uid, then the gid.
_ID_OUTPUT = re.compile(rb"\s*([0-9]+)\s+([0-9]+)\s*")
_LOCAL_DOCKER_RUNS_FOLDER = "/tmp/.vibe-harness-runs"  # noqa: S108
_LOCAL_DOCKER_STOP_WAIT_SECONDS = 5
# Runs `$3 -lc "$4"` with a limit of `$1` seconds. Docker's exec API has no deadline, and the
# image's `timeout` differs: BusyBox's signals only the shell, so its children keep running. The
# command gets its own process group, which the watchdog sends SIGTERM at the limit, then SIGKILL
# `$2` seconds later. A command stopped this way exits 124 with a message on stderr, as on the local
# host sandbox; one that exits 124 itself keeps it. The watchdog is killed by PID as well as by
# group: a command that ends at once can end before the watchdog has its own group, and missing it
# would report a timeout after the full limit. POSIX sh only: the image's `sh` may be dash.
# `_LOCAL_DOCKER_STOP_SCRIPT` finds the group in the file named after the run `$5` in folder `$6`.
_LOCAL_DOCKER_EXECUTE_SCRIPT = """\
command -v setsid >/dev/null 2>&1 || {
  echo "The Local Docker sandbox image has no setsid command, which the sandbox needs to stop \
a command at its time limit: use an image with util-linux or BusyBox" >&2
  exit 127
}
runs=$6
mkdir -p "$runs" 2>/dev/null
[ -e "$runs/$5.stop" ] && exit 130
timed_out=
trap 'timed_out=1' USR1
setsid sh -c '{ echo "$$" >"$0"; } 2>/dev/null; exec "$1" -lc "$2"' "$runs/$5" "$3" "$4" &
command=$!
setsid sh -c 'sleep "$1"; kill -s USR1 "$2"
  kill -s TERM -- "-$3"; sleep "$4"; kill -s KILL -- "-$3"' \
  vibe-timeout "$1" "$$" "$command" "$2" </dev/null >/dev/null 2>&1 &
watchdog=$!
while :; do
  wait "$command"
  status=$?
  kill -0 "$command" 2>/dev/null || break
done
rm -f "$runs/$5"
kill -s KILL "$watchdog" 2>/dev/null
kill -s KILL -- "-$watchdog" 2>/dev/null
wait "$watchdog" 2>/dev/null
if [ -n "$timed_out" ]; then
  kill -s KILL -- "-$command" 2>/dev/null
  echo "Local Docker sandbox command timed out after $1 seconds" >&2
  exit 124
fi
exit "$status"
"""
# Stops run `$1` in folder `$3` as its time limit does; a run not started yet never starts.
_LOCAL_DOCKER_STOP_SCRIPT = """\
runs=$3
mkdir -p "$runs" 2>/dev/null
{ : >"$runs/$1.stop"; } 2>/dev/null
tries=0
while [ ! -s "$runs/$1" ] && [ "$tries" -lt $(($4 * 10)) ]; do sleep 0.1; tries=$((tries + 1)); done
command=$(cat "$runs/$1" 2>/dev/null)
[ -n "$command" ] || exit 0
rm -f "$runs/$1.stop"
kill -s TERM -- "-$command" 2>/dev/null
tries=0
while kill -0 "-$command" 2>/dev/null && [ "$tries" -lt $(($2 * 10)) ]; do
  sleep 0.1
  tries=$((tries + 1))
done
kill -s KILL -- "-$command" 2>/dev/null
exit 0
"""


class LocalDockerCalls(Protocol):
    """Where a Local Docker sandbox's calls run: in the calling process, or as activities."""

    @property
    def execution_id(self) -> str | None:
        """The host's stable id for the run that owns the sandbox, which names it; None if none."""
        ...

    async def create(self, request: "LocalDockerCreateRequest") -> None: ...

    async def execute(
        self, request: "LocalDockerExecuteRequest", *, at_most_once: bool
    ) -> SandboxExecuteResult: ...

    async def read_file(self, request: "LocalDockerReadFileRequest") -> SandboxReadFileResult: ...

    async def write_files(
        self, request: "LocalDockerWriteFilesRequest"
    ) -> "LocalDockerWriteFilesResult": ...

    async def delete(self, request: "LocalDockerDeleteRequest") -> None: ...


class LocalDockerInProcessCalls(LocalDockerCalls):
    """A Local Docker sandbox's calls, run in the calling process."""

    def __init__(self, retry: InProcessRetry) -> None:
        self._retry = retry

    @property
    def execution_id(self) -> str | None:
        return None

    async def create(self, request: "LocalDockerCreateRequest") -> None:
        await call_in_process(lambda: create_local_docker(request), retry=self._retry)

    async def execute(
        self, request: "LocalDockerExecuteRequest", *, at_most_once: bool
    ) -> SandboxExecuteResult:
        return await call_in_process(
            lambda: run_local_docker_command(request), retry=self._retry, at_most_once=at_most_once
        )

    async def read_file(self, request: "LocalDockerReadFileRequest") -> SandboxReadFileResult:
        return await call_in_process(lambda: read_local_docker_file(request), retry=self._retry)

    async def write_files(
        self, request: "LocalDockerWriteFilesRequest"
    ) -> "LocalDockerWriteFilesResult":
        return await call_in_process(lambda: write_local_docker_files(request), retry=self._retry)

    async def delete(self, request: "LocalDockerDeleteRequest") -> None:
        await call_in_process(lambda: delete_local_docker(request), retry=self._retry)


class LocalDockerSandboxDriver(SandboxDriver):
    def __init__(
        self,
        definition: LocalDockerSandboxDefinition,
        restored_state: JsonObject | None,
        *,
        calls: LocalDockerCalls,
    ) -> None:
        self._definition = definition
        self._state = dict(restored_state or {})
        self._calls = calls

    @property
    def workspace(self) -> str:
        workspace = self._state.get("workspace")
        return workspace if isinstance(workspace, str) else DEFAULT_WORKSPACE

    @property
    def state(self) -> JsonObject:
        return dict(self._state)

    async def create(self, identity: SandboxProvisioningIdentity) -> None:
        del identity
        if isinstance(self._state.get("container_name"), str):
            return
        sandbox_id = self._state.get("sandbox_id")
        if not isinstance(sandbox_id, str):
            sandbox_id = new_local_sandbox_id(
                _LOCAL_DOCKER_SANDBOX_ID_PREFIX, self._calls.execution_id
            )
        root = Path.home() / ".cache" / "mistral-vibe-harness-local-docker"
        host_workspace = root / _stable_slug(sandbox_id)
        container_name = f"vibe-harness-local-{_stable_slug(sandbox_id)}"
        await self._calls.create(
            LocalDockerCreateRequest(
                sandbox_id=sandbox_id,
                host_workspace=str(host_workspace),
                container_name=container_name,
                image=self._definition.image or "python:3.12-bookworm",
                workspace=DEFAULT_WORKSPACE,
                shell=self._definition.shell or "bash",
                network=self._definition.network,
                setup_script=self._definition.setup_script,
                setup_script_timeout_seconds=self._definition.setup_script_timeout_seconds or 300,
                container=self._definition.container,
            )
        )
        self._state = {
            "sandbox_id": sandbox_id,
            "host_workspace": str(host_workspace),
            "container_name": container_name,
            "workspace": DEFAULT_WORKSPACE,
            "shell": self._definition.shell or "bash",
            "timeout_seconds": self._definition.default_exec_timeout_seconds or 600,
        }

    async def delete(self) -> None:
        container_name = self._state.get("container_name")
        host_workspace = self._state.get("host_workspace")
        if not isinstance(container_name, str) or not isinstance(host_workspace, str):
            return
        await self._calls.delete(
            LocalDockerDeleteRequest(container_name=container_name, host_workspace=host_workspace)
        )
        self._state = {}

    def resolve_files_root(self, namespace: str) -> str:
        namespace = normalized_sandbox_root(namespace)
        if sandbox_paths_overlap(namespace, self.workspace):
            raise ValueError(f"files cannot be written at {namespace!r}: it overlaps the workspace")
        # A skill catalog saved before the files root moved names a folder of the previous root.
        # TODO(previous-files-root): remove once no Session from before the files root moved
        # can run.
        if previous_sandbox_files_folder(namespace) == namespace:
            return namespace
        return str(_CONTAINER_FILES_ROOT / _stable_slug(namespace))

    async def write_files(self, request: SandboxWriteFilesRequest) -> SandboxWriteFilesResult:
        container_name = self._state.get("container_name")
        if not isinstance(container_name, str):
            raise RuntimeError("Local Docker sandbox is not created")
        root = self.resolve_files_root(request.root)
        result = await self._calls.write_files(
            LocalDockerWriteFilesRequest(
                container_name=container_name,
                root=root,
                source=request.source,
                replace=request.replace,
            )
        )
        if root not in self._file_roots:
            self._state = {**self._state, "file_roots": [*self._file_roots, root]}
        return SandboxWriteFilesResult(root=root, source_result=result.source_result)

    @property
    def _file_roots(self) -> list[str]:
        roots = self._state.get("file_roots")
        return [root for root in roots if isinstance(root, str)] if isinstance(roots, list) else []

    async def execute(self, request: SandboxExecuteRequest) -> SandboxExecuteResult:
        container_name = self._state.get("container_name")
        if not isinstance(container_name, str):
            raise WorkflowSandboxUnavailableError("Local Docker sandbox is not created")
        shell = self._state.get("shell")
        timeout = self._state.get("timeout_seconds")
        return await self._calls.execute(
            LocalDockerExecuteRequest(
                container_name=container_name,
                command=request.command,
                cwd=request.cwd,
                shell=cast(Literal["bash", "sh"], shell if shell in {"bash", "sh"} else "bash"),
                timeout_seconds=request.timeout_seconds
                or (timeout if isinstance(timeout, int) else 600),
                env=with_command_shell(request.env, self._definition.shell or "bash"),
            ),
            at_most_once=request.retry_mode == "at_most_once",
        )

    async def read_file(self, request: SandboxReadFileRequest) -> SandboxReadFileResult:
        host_workspace = self._state.get("host_workspace")
        if not isinstance(host_workspace, str):
            raise WorkflowSandboxUnavailableError("Local Docker sandbox is not created")
        with raising_file_not_found(request.path):
            return await self._calls.read_file(
                LocalDockerReadFileRequest(
                    host_workspace=host_workspace,
                    workspace=self.workspace,
                    path=request.path,
                    max_bytes=request.max_bytes,
                    container_name=cast(str | None, self._state.get("container_name")),
                    file_roots=self._file_roots,
                )
            )


class LocalDockerCreateRequest(RuntimeModel):
    sandbox_id: str
    host_workspace: str
    container_name: str
    image: str
    workspace: str
    shell: Literal["bash", "sh"]
    network: Literal["none", "all"] = "all"
    setup_script: str | None = None
    setup_script_timeout_seconds: Annotated[int, Field(ge=1)] = 300
    container: LocalDockerContainerOptions = Field(
        default_factory=LocalDockerContainerOptions, exclude_if=is_default_container
    )


class LocalDockerExecuteRequest(RuntimeModel):
    container_name: str
    command: str
    cwd: str
    shell: Literal["bash", "sh"]
    timeout_seconds: Annotated[int, Field(ge=1)]
    env: dict[str, str] = Field(default_factory=dict)


class LocalDockerDeleteRequest(RuntimeModel):
    container_name: str
    host_workspace: str


class LocalDockerReadFileRequest(RuntimeModel):
    host_workspace: str
    workspace: str
    path: str
    max_bytes: Annotated[int, Field(gt=0)]
    container_name: str | None = None
    file_roots: list[str] = Field(default_factory=list)


class LocalDockerWriteFilesRequest(RuntimeModel):
    container_name: str
    root: str
    source: FileSource
    replace: bool = False


class LocalDockerWriteFilesResult(RuntimeModel):
    source_result: JsonValue = None


async def create_local_docker(request: LocalDockerCreateRequest) -> None:
    """Start the sandbox's container, or reuse it, and run its setup script."""

    await asyncio.to_thread(_create_local_docker, request)


def _create_local_docker(request: LocalDockerCreateRequest) -> None:
    import docker  # type: ignore[reportMissingModuleSource]  # noqa: PLC0415

    workspace = Path(request.host_workspace)
    workspace.mkdir(parents=True, exist_ok=True)
    try:
        docker_api = cast(Any, docker)
        client = docker_api.from_env(timeout=180)
        try:
            container = client.containers.get(request.container_name)
        except docker_api.errors.NotFound:
            container = client.containers.run(
                request.image,
                command=["sleep", "infinity"],
                name=request.container_name,
                detach=True,
                working_dir=request.workspace,
                volumes={str(workspace): {"bind": request.workspace, "mode": "rw"}},
                # --mount, not -v: a missing host folder fails instead of appearing empty.
                mounts=[
                    docker_api.types.Mount(
                        mount.target,
                        mount.source,
                        type=mount.type,
                        read_only=mount.read_only,
                    )
                    for mount in request.container.mounts
                ],
                environment=request.container.env,
                # Docker's default network reaches everything the host reaches; "none" leaves
                # only loopback.
                network_mode="none" if request.network == "none" else None,
                **_container_options(request.container),
            )
        if container.status != "running":
            container.start()
        if request.setup_script:
            _run_local_docker_setup_script(docker_api, container, request, workspace)
    except BaseException as setup_error:
        try:
            _delete_local_docker(
                LocalDockerDeleteRequest(
                    container_name=request.container_name,
                    host_workspace=request.host_workspace,
                )
            )
        except BaseException as cleanup_error:
            setup_error.add_note(f"Local Docker setup cleanup failed: {cleanup_error!r}")
        raise


def _container_options(options: LocalDockerContainerOptions) -> dict[str, Any]:
    """`containers.run` arguments for `options`, leaving out each one Docker should default."""
    arguments: dict[str, Any] = {
        "user": options.user,
        "mem_limit": options.memory,
        "nano_cpus": None if options.cpus is None else round(options.cpus * 1_000_000_000),
        "pids_limit": options.pids_limit,
    }
    if options.drop_privileges:
        arguments |= {"cap_drop": ["ALL"], "security_opt": ["no-new-privileges"]}
    return {name: value for name, value in arguments.items() if value is not None}


def _run_local_docker_setup_script(
    docker_api: Any,
    container: Any,
    request: LocalDockerCreateRequest,
    workspace: Path,
) -> None:
    if request.setup_script is None:
        return
    # Readable by the container's user, and not read-only: Windows refuses to delete a read-only
    # file. Bytes, not text: a text write on Windows ends each line with CRLF, and the container's
    # shell would then read a carriage return at the end of every command.
    setup_path = _new_setup_file(workspace, ".sh", request.setup_script.encode(), 0o644)
    output_path = _new_setup_file(workspace, ".output", b"", 0o666)
    container_workspace = PurePosixPath(request.workspace)
    setup_path_in_container = container_workspace / setup_path.name
    output_path_in_container = container_workspace / output_path.name
    setup_client = docker_api.from_env(timeout=request.setup_script_timeout_seconds + 15)
    execution = setup_client.api.exec_create(
        container.id,
        [
            request.shell,
            "-lc",
            f". {shlex.quote(str(setup_path_in_container))} "
            f"> {shlex.quote(str(output_path_in_container))} 2>&1",
        ],
        workdir=request.workspace,
    )
    execution_id = execution["Id"]
    setup_client.api.exec_start(execution_id, detach=True)
    deadline = time.monotonic() + request.setup_script_timeout_seconds
    while True:
        execution = setup_client.api.exec_inspect(execution_id)
        if not execution["Running"]:
            break
        remaining_seconds = deadline - time.monotonic()
        if remaining_seconds <= 0:
            raise TimeoutError(
                "Local Docker setup script timed out after "
                f"{request.setup_script_timeout_seconds} seconds"
            )
        time.sleep(min(_LOCAL_DOCKER_SETUP_POLL_INTERVAL_SECONDS, remaining_seconds))
    if execution["ExitCode"] != 0:
        # A process the script started can swap the output for a link, a FIFO or an unreadable
        # file: report no output rather than a host file, and keep the exit code.
        try:
            output = read_host_workspace_file(
                workspace,
                request.workspace,
                str(output_path_in_container),
                # UTF-8 takes at most 4 bytes a character.
                4 * SANDBOX_SETUP_SCRIPT_OUTPUT_TAIL_CHARS,
                tail=True,
            )
        except (ValueError, RuntimeError, OSError):
            output = b""
        # As a text-mode read would, end each line with "\n": progress bars print a lone "\r".
        text = output.decode("utf-8", errors="replace").replace("\r\n", "\n").replace("\r", "\n")
        raise SandboxSetupScriptFailedError.from_output("Local Docker", execution["ExitCode"], text)
    remove_file(setup_path)
    remove_file(output_path)


def _new_setup_file(workspace: Path, suffix: str, content: bytes, mode: int) -> Path:
    """Create a setup file in the workspace, holding `content`, with exactly `mode`.

    The container is already running and can put a link at a setup file's name. `mkstemp`
    creates the file under a new random name and never follows a link, and the mode is set
    through its descriptor, never its name, so neither step can reach a file outside the
    workspace.
    """

    descriptor, name = tempfile.mkstemp(dir=workspace, prefix=".vibe-setup-", suffix=suffix)
    with os.fdopen(descriptor, "wb") as file:
        file.write(content)
        if os.name != "nt":
            # The umask may have cleared bits of `mode` at the create. On Windows a new file is
            # already readable and writable, which is all `mode` asks there.
            os.fchmod(file.fileno(), mode)
    return Path(name)


async def run_local_docker_command(
    request: LocalDockerExecuteRequest,
) -> SandboxExecuteResult:
    """Run the command in the container, and stop it there when the call is cancelled."""

    run_id = uuid.uuid4().hex
    try:
        return await asyncio.to_thread(_execute_local_docker, request, run_id)
    except asyncio.CancelledError:
        await asyncio.to_thread(_stop_local_docker_command, request.container_name, run_id)
        raise


def _stop_local_docker_command(container_name: str, run_id: str) -> None:
    import docker  # type: ignore[reportMissingModuleSource]  # noqa: PLC0415

    try:
        container = cast(Any, docker).from_env(timeout=60).containers.get(container_name)
        container.exec_run(
            [
                "sh",
                "-c",
                _LOCAL_DOCKER_STOP_SCRIPT,
                "vibe-stop",
                run_id,
                str(_LOCAL_DOCKER_KILL_GRACE_SECONDS),
                _LOCAL_DOCKER_RUNS_FOLDER,
                str(_LOCAL_DOCKER_STOP_WAIT_SECONDS),
            ]
        )
    except Exception as error:  # noqa: BLE001
        logger.warning(
            "Failed to stop a cancelled Local Docker sandbox command",
            container_name=container_name,
            error_type=type(error).__name__,
        )


def _execute_local_docker(request: LocalDockerExecuteRequest, run_id: str) -> SandboxExecuteResult:
    import docker  # type: ignore[reportMissingModuleSource]  # noqa: PLC0415

    client = cast(Any, docker).from_env(
        timeout=request.timeout_seconds + SANDBOX_ADAPTER_SLACK_SECONDS
    )
    container = client.containers.get(request.container_name)
    result = container.exec_run(
        [
            "sh",
            "-c",
            _LOCAL_DOCKER_EXECUTE_SCRIPT,
            "vibe-execute",
            str(request.timeout_seconds),
            str(_LOCAL_DOCKER_KILL_GRACE_SECONDS),
            request.shell,
            request.command,
            run_id,
            _LOCAL_DOCKER_RUNS_FOLDER,
        ],
        workdir=request.cwd,
        environment=request.env or None,
        demux=True,
    )
    stdout, stderr = result.output or (b"", b"")
    return SandboxExecuteResult(
        stdout=(stdout or b"").decode("utf-8", errors="replace"),
        stderr=(stderr or b"").decode("utf-8", errors="replace"),
        exit_code=result.exit_code,
    )


async def read_local_docker_file(
    request: LocalDockerReadFileRequest,
) -> SandboxReadFileResult:
    """Read a file of the bind-mounted workspace, or of a folder written inside the container."""

    in_file_root = any(
        sandbox_paths_overlap(request.path, root) and request.path != root
        for root in request.file_roots
    )
    if in_file_root and request.container_name is not None:
        # Written files live only inside the container, beside the bind-mounted workspace.
        content = await asyncio.to_thread(
            _read_container_file, request.container_name, request.path, request.max_bytes
        )
    else:
        content = await asyncio.to_thread(
            read_host_workspace_file,
            request.host_workspace,
            request.workspace,
            request.path,
            request.max_bytes,
        )
    if len(content) > request.max_bytes:
        raise RuntimeError("Sandbox file exceeds max_bytes")
    return SandboxReadFileResult(
        content_base64=base64.b64encode(content).decode("ascii"),
        size_bytes=len(content),
    )


def _read_container_file(container_name: str, path: str, max_bytes: int) -> bytes:
    import docker  # type: ignore[reportMissingModuleSource]  # noqa: PLC0415

    container = cast(Any, docker).from_env(timeout=60).containers.get(container_name)
    try:
        stream, stat = container.get_archive(path)
    except cast(Any, docker).errors.NotFound:
        raise SandboxFileNotFoundError(path) from None
    if stat.get("size", 0) > max_bytes:
        raise RuntimeError("Sandbox file exceeds max_bytes")
    with tarfile.open(fileobj=io.BytesIO(b"".join(stream))) as archive:
        # The archive of a folder starts with the folder itself, never with one of its files.
        member = archive.next()
        extracted = archive.extractfile(member) if member is not None and member.isfile() else None
        if extracted is None:
            raise RuntimeError(f"Path is not a file: {path}")
        return extracted.read()


async def write_local_docker_files(
    request: LocalDockerWriteFilesRequest,
) -> LocalDockerWriteFilesResult:
    """Write files into a folder inside the container."""

    resolved = await resolve_file_source(request.source)
    await asyncio.to_thread(
        _put_container_files, request.container_name, request.root, resolved.files, request.replace
    )
    return LocalDockerWriteFilesResult(source_result=resolved.result)


def _put_container_files(
    container_name: str, root: str, files: Sequence[ResolvedFile], replace: bool
) -> None:
    import docker  # type: ignore[reportMissingModuleSource]  # noqa: PLC0415

    container = cast(Any, docker).from_env(timeout=60).containers.get(container_name)
    prepare = f"rm -rf -- {shlex.quote(root)} && " if replace else ""
    result = container.exec_run(["sh", "-c", f"{prepare}mkdir -p -- {shlex.quote(root)}"])
    if result.exit_code != 0:
        raise RuntimeError(f"cannot prepare {root!r} in the container: {result.output!r}")
    # `put_archive` keeps an archive's owners, root, and makes a folder the archive leaves out
    # root's too, so a non-root user could neither change nor remove them.
    archive = files_to_tar(files, owner=_container_user_ids(container))
    if not container.put_archive(root, archive):
        raise RuntimeError(f"cannot write files under {root!r} in the container")


def _container_user_ids(container: Any) -> tuple[int, int] | None:
    """The uid and gid the container runs as, when the sandbox's `user` or the image's `USER`
    sets one, or None for Docker's default, root."""
    if not container.attrs["Config"].get("User"):
        return None
    ids = container.exec_run(["sh", "-c", "id -u && id -g"])
    match = _ID_OUTPUT.fullmatch(ids.output or b"") if ids.exit_code == 0 else None
    if match is None:
        raise RuntimeError(f"cannot read the container user's ids: {ids.output!r}")
    return int(match[1]), int(match[2])


async def delete_local_docker(request: LocalDockerDeleteRequest) -> None:
    """Remove the container and its workspace folder."""

    await asyncio.to_thread(_delete_local_docker, request)


def _delete_local_docker(request: LocalDockerDeleteRequest) -> None:
    try:
        import docker  # type: ignore[reportMissingModuleSource]  # noqa: PLC0415

        docker_api = cast(Any, docker)
        client = docker_api.from_env(timeout=30)
        with suppress(docker_api.errors.NotFound):
            client.containers.get(request.container_name).remove(force=True)
    finally:
        with suppress(OSError):
            remove_tree(Path(request.host_workspace))


def _stable_slug(raw: str) -> str:
    safe = "".join(
        character if character.isalnum() or character in "-_." else "-" for character in raw
    ).strip("-_.")
    return f"{safe[:48] or 'sandbox'}-{hashlib.sha256(raw.encode()).hexdigest()[:8]}"
