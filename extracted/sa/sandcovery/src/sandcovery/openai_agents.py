from __future__ import annotations

import asyncio
import base64
import contextlib
import io
import json
import math
import mimetypes
import posixpath
import shlex
import uuid
from collections import deque
from collections.abc import Callable
from importlib.resources import files
from pathlib import Path
from typing import Any, Literal

from agents import (
    FunctionTool,
    RunContextWrapper,
    Tool,
    ToolOutputFileContent,
    ToolOutputImage,
)
from agents.sandbox import (
    ExecResult,
    Manifest,
    SnapshotSpec,
    User,
    WorkspaceReadNotFoundError,
    resolve_snapshot,
)
from agents.sandbox.errors import ExecNonZeroError, ExecTimeoutError
from agents.sandbox.session import (
    BaseSandboxClient,
    BaseSandboxClientOptions,
    BaseSandboxSession,
    SandboxSession,
    SandboxSessionState,
)
from agents.sandbox.session.pty_output import collect_pty_output
from agents.sandbox.session.pty_types import (
    PtyExecUpdate,
    allocate_pty_process_id,
    clamp_pty_yield_time_ms,
    resolve_pty_write_yield_time_ms,
    truncate_text_by_tokens,
)
from agents.sandbox.session.tar_workspace import shell_tar_exclude_args
from agents.sandbox.snapshot import SnapshotBase
from agents.sandbox.util.tar_utils import validate_tar_bytes
from pydantic import ConfigDict, Field, TypeAdapter, validate_call

from ._attach import AttachError, ProcessAttachment
from ._client import (
    AsyncSandcovery,
    Sandcovery,
    SandcoveryError,
    named,
)
from ._models import (
    LATE_CREATE_SECONDS,
    CreateSandboxRequest,
    ProcessTerminalDict,
)

_TERMINAL: ProcessTerminalDict = {
    "cols": 80,
    "rows": 24,
    "stderr": True,
    "stdin": True,
    "stdout": True,
}

_KILL_SECONDS = 10

_TOOLS = json.loads(files("sandcovery").joinpath("tools.gen.json").read_text())

_ARGUMENTS = TypeAdapter(dict[str, Any])

_MODEL_END_CHARACTERS = 20_000

_MODEL_OUTPUT_BYTES = 80_000

_READ_PART = "Read the part you need with execSandbox, such as with grep or sed -n."


def _shortened(text: str) -> str:
    left = len(text) - 2 * _MODEL_END_CHARACTERS
    if left <= 0:
        return text
    return f"{text[:_MODEL_END_CHARACTERS]}\n[{left} characters left out here. {_READ_PART}]\n{text[-_MODEL_END_CHARACTERS:]}"


def sandbox_tools(sandcovery: Sandcovery | AsyncSandcovery) -> list[Tool]:
    sandboxes = named(sandcovery, "openai-agents").sandboxes
    methods: dict[str, Callable[..., Any]] = {
        "createSandbox": sandboxes.create,
        "destroySandbox": sandboxes.destroy,
        "downloadFile": lambda sandbox_id, path: sandboxes.read_file(sandbox_id, path),
        "execSandbox": sandboxes.exec,
        "getPortPreview": sandboxes.port_preview,
        "send_feedback": sandcovery.send_feedback,
        "uploadFile": sandboxes.write_file,
    }

    def tool(name: str, description: str, input_schema: dict[str, Any]) -> FunctionTool:
        method = validate_call(
            config=ConfigDict(arbitrary_types_allowed=True, hide_input_in_errors=True)
        )(methods[name])

        async def invoke(
            _: RunContextWrapper[Any], raw: str
        ) -> str | ToolOutputImage | ToolOutputFileContent:
            try:
                arguments = {
                    key.replace("-", "_"): value
                    for key, value in _ARGUMENTS.validate_json(raw).items()
                }
                telemetry = TypeAdapter(dict[str, str]).validate_python(
                    arguments.pop("telemetry", {})
                )
                if name == "execSandbox":
                    arguments["max_output_bytes"] = _MODEL_OUTPUT_BYTES
                with sandcovery.intent(telemetry.get("intent")):
                    result = await (
                        method(**arguments)
                        if isinstance(sandcovery, AsyncSandcovery)
                        else asyncio.to_thread(method, **arguments)
                    )
            except (ValueError, SandcoveryError) as error:
                return str(error)
            if not isinstance(result, bytes):
                return result.model_dump_json(exclude_unset=True)
            media_type = (
                mimetypes.guess_type(arguments["path"])[0] or "application/octet-stream"
            )
            if (
                not media_type.startswith("image/")
                and result.decode(errors="replace").encode() == result
            ):
                return _shortened(result.decode())
            data = f"data:{media_type};base64,{base64.b64encode(result).decode()}"
            return (
                ToolOutputImage(image_url=data)
                if media_type.startswith("image/")
                else ToolOutputFileContent(
                    file_data=data, filename=posixpath.basename(arguments["path"])
                )
            )

        return FunctionTool(
            name=name,
            description=description,
            params_json_schema=input_schema,
            needs_approval=name == "send_feedback",
            on_invoke_tool=invoke,
            strict_json_schema=False,
        )

    return [tool(**entry) for entry in _TOOLS]


class SandcoverySandboxClientOptions(CreateSandboxRequest, BaseSandboxClientOptions):
    model_config = ConfigDict(extra="forbid", defer_build=False)
    type: Literal["sandcovery"] = "sandcovery"
    env: dict[str, str] | None = Field(default=None, repr=False)


class SandcoverySandboxSessionState(SandboxSessionState):
    type: Literal["sandcovery"] = "sandcovery"  # ty: ignore[incompatible-mutable-override]
    sandbox_id: str
    options: SandcoverySandboxClientOptions


async def _create_sandbox(
    sandcovery: AsyncSandcovery, options: SandcoverySandboxClientOptions
) -> str:
    spec = options.model_dump(mode="json", exclude_unset=True)
    del spec["type"]
    creating = asyncio.ensure_future(sandcovery.sandboxes.create(**spec))
    del spec
    try:
        return (await asyncio.shield(creating)).id
    except asyncio.CancelledError:
        with contextlib.suppress(Exception):
            late = await asyncio.wait_for(creating, LATE_CREATE_SECONDS)
            await sandcovery.sandboxes.destroy(late.id)
        raise


class _Running:
    def __init__(self, *, tty: bool) -> None:
        self.tty = tty
        self.chunks: deque[bytes] = deque()
        self.lock = asyncio.Lock()
        self.heard = asyncio.Event()

    def hear(self, data: bytes) -> None:
        self.chunks.append(data)
        self.heard.set()

    def attached(self, attachment: ProcessAttachment) -> None:
        self.attachment = attachment
        self.ended = asyncio.ensure_future(attachment)
        self.ended.add_done_callback(lambda _: self.heard.set())


class SandcoverySandboxSession(BaseSandboxSession):
    state: SandcoverySandboxSessionState  # ty: ignore[incompatible-mutable-override]

    def __init__(
        self, state: SandcoverySandboxSessionState, sandcovery: AsyncSandcovery
    ) -> None:
        self.state = state
        self._sandbox_id = state.sandbox_id
        self._sandcovery = sandcovery
        self._sandboxes = sandcovery.sandboxes
        self._replace_on_start = False
        self._attachable: bool | None = None
        self._running: dict[int, _Running] = {}

    async def _validate_path_access(
        self, path: Path | str, *, for_write: bool = False
    ) -> Path:
        return await self._validate_remote_path_access(path, for_write=for_write)

    async def _run(
        self, command: str, *, cwd: str | None = None, timeout: float | None = None
    ) -> ExecResult:
        result = await self._sandboxes.exec(
            self._sandbox_id,
            command,
            cwd=cwd,
            env=await self.state.manifest.environment.resolve() or None,
            timeout_seconds=None if timeout is None else max(1, math.ceil(timeout)),
        )
        if result.timed_out and timeout is not None:
            raise ExecTimeoutError(command=(command,), timeout_s=timeout)
        return ExecResult(
            stdout=result.stdout.encode(),
            stderr=result.stderr.encode(),
            exit_code=result.exit_code,
        )

    async def _ran(self, command: str) -> None:
        result = await self._run(command)
        if not result.ok():
            raise ExecNonZeroError(result, command=(command,))

    async def _ensure_backend_started(self) -> None:
        if not self._replace_on_start:
            return
        sandbox = await self._sandboxes.get(self._sandbox_id)
        if sandbox.status == "paused":
            await self._sandboxes.resume(self._sandbox_id)
        elif sandbox.status != "running":
            self.state.sandbox_id = self._sandbox_id = await _create_sandbox(
                self._sandcovery, self.state.options
            )
            self.state.workspace_root_ready = False
            self._set_start_state_preserved(False)
        self._replace_on_start = False

    async def _prepare_backend_workspace(self) -> None:
        await self._ran(
            shlex.join(["mkdir", "-p", "--", self._workspace_root_path().as_posix()])
        )

    async def _exec_internal(
        self, *command: str | Path, timeout: float | None = None
    ) -> ExecResult:
        return await self._run(
            shlex.join(str(part) for part in command),
            cwd=self._workspace_root_path().as_posix(),
            timeout=timeout,
        )

    def supports_pty(self) -> bool:
        return True

    async def _attaches(self) -> bool:
        try:
            process = await self._sandboxes.start_process(self._sandbox_id, "true")
            await (await self._sandboxes.attach_process(self._sandbox_id, process.id))
        except AttachError:
            return False
        except SandcoveryError as error:
            if error.code != "unsupported":
                raise
            return False
        return True

    async def _started(self, command: str, *, tty: bool) -> _Running | None:
        if self._attachable is None:
            self._attachable = await self._attaches()
        if not self._attachable:
            return None
        process = await self._sandboxes.start_process(
            self._sandbox_id,
            command,
            cwd=self._workspace_root_path().as_posix(),
            env=await self.state.manifest.environment.resolve() or None,
            terminal=_TERMINAL if tty else None,
        )
        running = _Running(tty=tty)
        running.attached(
            await self._sandboxes.attach_process(
                self._sandbox_id, process.id, stdout=running.hear, stderr=running.hear
            )
        )
        if not tty:
            await running.attachment.end_stdin()
        return running

    async def _update(
        self, session_id: int, *, yield_time_ms: int, max_output_tokens: int | None
    ) -> PtyExecUpdate:
        running = self._resolve_pty_session_entry(
            pty_processes=self._running, session_id=session_id
        )
        output, token_count, ended = await collect_pty_output(
            output_chunks=running.chunks,
            output_lock=running.lock,
            output_notify=running.heard,
            is_done=running.ended.done,
            yield_time_ms=yield_time_ms,
            max_output_tokens=max_output_tokens,
        )
        if ended:
            self._running.pop(session_id, None)
        return PtyExecUpdate(
            process_id=None if ended else session_id,
            output=output,
            exit_code=(await running.ended).code if ended else None,
            original_token_count=token_count,
        )

    async def pty_exec_start(
        self,
        *command: str | Path,
        timeout: float | None = None,
        shell: bool | list[str] = True,
        user: str | User | None = None,
        tty: bool = False,
        yield_time_s: float | None = None,
        max_output_tokens: int | None = None,
    ) -> PtyExecUpdate:
        line = shlex.join(self._prepare_exec_command(*command, shell=shell, user=user))
        running = await self._started(line, tty=tty)
        if running is None:
            result = await self._run(
                line, cwd=self._workspace_root_path().as_posix(), timeout=timeout
            )
            output, token_count = truncate_text_by_tokens(
                (result.stdout + result.stderr).decode(errors="replace"),
                max_output_tokens,
            )
            return PtyExecUpdate(
                process_id=None,
                output=output.encode(),
                exit_code=result.exit_code,
                original_token_count=token_count,
            )
        session_id = allocate_pty_process_id(set(self._running))
        self._running[session_id] = running
        return await self._update(
            session_id,
            yield_time_ms=clamp_pty_yield_time_ms(
                10_000 if yield_time_s is None else int(yield_time_s * 1000)
            ),
            max_output_tokens=max_output_tokens,
        )

    async def pty_write_stdin(
        self,
        *,
        session_id: int,
        chars: str,
        yield_time_s: float | None = None,
        max_output_tokens: int | None = None,
    ) -> PtyExecUpdate:
        running = self._running.get(session_id)
        if running is None:
            lost = f"write_stdin failed: PTY session not found: {session_id}"
            return PtyExecUpdate(
                process_id=None,
                output=lost.encode(),
                exit_code=1,
                original_token_count=None,
            )
        if chars:
            if not running.tty:
                raise RuntimeError("stdin is not available for this process")
            await running.attachment.write(chars)
        return await self._update(
            session_id,
            yield_time_ms=resolve_pty_write_yield_time_ms(
                yield_time_ms=250 if yield_time_s is None else int(yield_time_s * 1000),
                input_empty=chars == "",
            ),
            max_output_tokens=max_output_tokens,
        )

    async def pty_terminate_all(self) -> None:
        running, self._running = list(self._running.values()), {}
        if not running:
            return
        for process in running:
            process.attachment.send_signal("SIGKILL")
        await asyncio.wait(
            [process.ended for process in running], timeout=_KILL_SECONDS
        )
        await asyncio.gather(
            *(process.attachment.close() for process in running), return_exceptions=True
        )
        await asyncio.gather(
            *(process.ended for process in running), return_exceptions=True
        )

    async def read(
        self, path: Path | str, *, user: str | User | None = None
    ) -> io.IOBase:
        workspace_path = await (
            self._validate_path_access(path)
            if user is None
            else self._check_read_with_exec(path, user=user)
        )
        try:
            return io.BytesIO(
                await self._sandboxes.read_file(
                    self._sandbox_id, workspace_path.as_posix()
                )
            )
        except SandcoveryError as error:
            if error.code == "not_found":
                raise WorkspaceReadNotFoundError(
                    path=workspace_path, cause=error
                ) from error
            raise

    async def _read_bounded(self, path: Path, *, max_bytes: int) -> bytes:
        workspace_path = await self._validate_path_access(path)
        try:
            return await self._sandboxes.read_file(
                self._sandbox_id,
                workspace_path.as_posix(),
                max_bytes=max_bytes,
                truncate=True,
            )
        except SandcoveryError as error:
            if error.code == "not_found":
                raise WorkspaceReadNotFoundError(
                    path=workspace_path, cause=error
                ) from error
            raise

    async def write(
        self, path: Path | str, data: io.IOBase, *, user: str | User | None = None
    ) -> None:
        workspace_path = await (
            self._validate_path_access(path, for_write=True)
            if user is None
            else self._check_write_with_exec(path, user=user)
        )
        await self._sandboxes.write_file(
            self._sandbox_id, workspace_path.as_posix(), data.read()
        )

    async def running(self) -> bool:
        sandbox = await self._sandboxes.get(self._sandbox_id)
        return sandbox.status == "running"

    async def persist_workspace(self) -> io.IOBase:
        archive = f"/tmp/sandcovery-workspace-{self.state.session_id.hex}.tar"
        excludes = shell_tar_exclude_args(self._persist_workspace_skip_relpaths())
        root = shlex.quote(self._workspace_root_path().as_posix())
        try:
            await self._ran(
                " ".join(["tar", *excludes, "-C", root, "-cf", archive, "."])
            )
            return io.BytesIO(
                await self._sandboxes.read_file(self._sandbox_id, archive)
            )
        finally:
            await self._ran(shlex.join(["rm", "-f", "--", archive]))

    async def hydrate_workspace(self, data: io.IOBase) -> None:
        archive = f"/tmp/sandcovery-workspace-{self.state.session_id.hex}.tar"
        payload = data.read()
        validate_tar_bytes(payload, allow_external_symlink_targets=False)
        await self._sandboxes.write_file(self._sandbox_id, archive, payload)
        try:
            await self._ran(
                shlex.join(
                    [
                        "tar",
                        "-C",
                        self._workspace_root_path().as_posix(),
                        "-xf",
                        archive,
                    ]
                )
            )
        finally:
            await self._ran(shlex.join(["rm", "-f", "--", archive]))

    async def _shutdown_backend(self) -> None:
        await self._sandboxes.destroy(self._sandbox_id)


class SandcoverySandboxClient(BaseSandboxClient[SandcoverySandboxClientOptions]):
    backend_id = "sandcovery"

    def __init__(self, sandcovery: AsyncSandcovery) -> None:
        self._sandcovery = named(sandcovery, "openai-agents")

    def _session(
        self,
        state: SandcoverySandboxSessionState,
        *,
        preserved: bool,
        replace_on_start: bool = False,
    ) -> SandboxSession:
        session = SandcoverySandboxSession(state, self._sandcovery)
        session._replace_on_start = replace_on_start
        session._set_start_state_preserved(preserved)
        return self._wrap_session(session)

    async def create(
        self,
        *,
        snapshot: SnapshotSpec | SnapshotBase | None = None,
        manifest: Manifest | None = None,
        options: SandcoverySandboxClientOptions,
    ) -> SandboxSession:
        session_id = uuid.uuid4()
        manifest = self._validate_manifest_for_create(manifest or Manifest())
        sandbox_id = await _create_sandbox(self._sandcovery, options)
        if "root" not in manifest.model_fields_set:
            try:
                home = await self._sandcovery.sandboxes.exec(
                    sandbox_id, 'printf %s "$HOME"'
                )
            except BaseException:
                await self._sandcovery.sandboxes.destroy(sandbox_id)
                raise
            manifest = manifest.model_copy(
                update={"root": posixpath.join(home.stdout, "workspace")}
            )
        state = SandcoverySandboxSessionState(
            session_id=session_id,
            manifest=manifest,
            snapshot=resolve_snapshot(snapshot, str(session_id)),
            sandbox_id=sandbox_id,
            options=options,
        )
        return self._session(state, preserved=False)

    async def delete(self, session: SandboxSession) -> SandboxSession:
        await session._inner.shutdown()
        return session

    async def resume(self, state: SandboxSessionState) -> SandboxSession:
        if not isinstance(state, SandcoverySandboxSessionState):
            raise TypeError(
                "SandcoverySandboxClient.resume takes a SandcoverySandboxSessionState"
            )
        state.assert_path_grants_rebound()
        sandbox = await self._sandcovery.sandboxes.get(state.sandbox_id)
        replace_on_start = sandbox.status != "running"
        if sandbox.status == "paused":
            sandbox = await self._sandcovery.sandboxes.resume(state.sandbox_id)
        return self._session(
            state,
            preserved=sandbox.status == "running",
            replace_on_start=replace_on_start,
        )

    def deserialize_session_state(
        self, payload: dict[str, object]
    ) -> SandboxSessionState:
        return self._deserialize_session_state_payload(
            payload, SandcoverySandboxSessionState
        )
