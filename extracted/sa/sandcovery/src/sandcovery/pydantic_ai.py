from __future__ import annotations

import contextlib
import math
import posixpath
import shlex
import uuid
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field

import anyio
from pydantic_ai.capabilities import AbstractCapability
from pydantic_ai.tools import AgentDepsT, RunContext
from pydantic_ai.workspaces import (
    CommandResult,
    FileEntry,
    Workspace,
    WorkspaceBackend,
    WorkspaceCommand,
    WorkspaceError,
    WorkspaceOutputLimitError,
    WorkspaceRef,
    WorkspaceTimeoutError,
    WorkspaceUnavailableError,
)

from ._client import AsyncSandcovery, SandcoveryError, named
from ._models import CreateSandboxRequestDict, ExecResult, UnsupportedError

MAX_OUTPUT_BYTES = 8 * 1024 * 1024

REFUSALS = ("body_too_large", "invalid_request", "unsupported")

STOP_SECONDS = 10


class SandcoverySandboxBackend:
    def __init__(
        self,
        sandcovery: AsyncSandcovery,
        options: CreateSandboxRequestDict,
        ref: WorkspaceRef | None = None,
    ) -> None:
        self._sandboxes = named(sandcovery, "pydantic-ai").sandboxes
        self._options = options
        self._ref = ref
        self._idempotency_key = uuid.uuid4().hex
        self._working_dir: str | None = None
        self._lock = anyio.Lock()
        self._shell = Workspace(_Commands(self))

    @property
    def ref(self) -> WorkspaceRef | None:
        return self._ref

    async def _connect(self) -> tuple[str, str]:
        async with self._lock:
            if self._ref is None:
                sandbox = await self._sandboxes.create(
                    idempotency_key=self._idempotency_key, **self._options
                )
                self._ref = WorkspaceRef(provider="sandcovery", id=sandbox.id)
            if self._working_dir is None:
                result = await self._exec(self._ref.id, ["pwd", "-P"])
                printed = result.stdout.removesuffix("\n")
                if result.exit_code != 0 or not posixpath.isabs(printed):
                    raise WorkspaceError(
                        f"`pwd -P` exited {result.exit_code} and printed {result.stdout!r}."
                    )
                self._working_dir = printed
            return self._ref.id, self._working_dir

    async def _exec(
        self,
        sandbox_id: str,
        argv: Sequence[str],
        env: Mapping[str, str] | None = None,
        timeout: float | None = None,
    ) -> ExecResult:
        command_id = str(uuid.uuid4())
        try:
            return await self._sandboxes.exec(
                sandbox_id,
                f"exec {shlex.join(argv)} </dev/null",
                command_id=command_id,
                env=None if env is None else dict(env),
                timeout_seconds=None if timeout is None else math.ceil(timeout),
            )
        except anyio.get_cancelled_exc_class():
            with (
                anyio.move_on_after(STOP_SECONDS, shield=True),
                contextlib.suppress(Exception),
            ):
                await self._sandboxes.stop_command(sandbox_id, command_id)
            raise
        except SandcoveryError as error:
            if error.code in ("conflict", "not_found"):
                raise WorkspaceUnavailableError(str(error)) from error
            if (
                isinstance(error.body, UnsupportedError)
                and error.body.reason == "output_too_large"
            ):
                raise WorkspaceOutputLimitError(
                    str(error), limit=MAX_OUTPUT_BYTES
                ) from error
            if error.code in REFUSALS and not env:
                raise WorkspaceError(str(error)) from error
            raise

    async def working_dir(self) -> str:
        return (await self._connect())[1]

    async def run(
        self,
        command: WorkspaceCommand,
        *,
        shell: bool = False,
        env: Mapping[str, str] | None = None,
        timeout: float | None = None,
    ) -> CommandResult:
        if shell is not isinstance(command, str):
            raise TypeError(
                "A string command needs shell=True, and an argv sequence needs shell=False."
            )
        argv = ["/bin/sh", "-c", command] if isinstance(command, str) else command
        sandbox_id, _ = await self._connect()
        result = await self._exec(sandbox_id, argv, env, timeout)
        if result.timed_out and timeout is not None:
            raise WorkspaceTimeoutError(
                f"Command timed out after {timeout:g} seconds",
                stdout=result.stdout,
                stderr=result.stderr,
            )
        return CommandResult(
            exit_code=result.exit_code, stdout=result.stdout, stderr=result.stderr
        )

    async def read_bytes(self, path: str) -> bytes:
        if (await self._shell.stat(path)).is_dir:
            raise IsADirectoryError(path)
        sandbox_id, _ = await self._connect()
        return await self._sandboxes.read_file(sandbox_id, path)

    async def write_bytes(self, path: str, data: bytes) -> None:
        with contextlib.suppress(FileNotFoundError):
            if (await self._shell.stat(path)).is_dir:
                raise IsADirectoryError(path)
        sandbox_id, _ = await self._connect()
        try:
            await self._sandboxes.write_file(sandbox_id, path, data)
        except SandcoveryError as error:
            if (
                error.code == "invalid_request"
                and not (await self._shell.stat(posixpath.dirname(path))).is_dir
            ):
                raise NotADirectoryError(path) from error
            if error.code in REFUSALS:
                raise WorkspaceError(str(error)) from error
            raise

    async def stat(self, path: str) -> FileEntry:
        return await self._shell.stat(path)

    async def list_dir(self, path: str) -> Sequence[FileEntry]:
        return await self._shell.list_dir(path)

    async def make_dir(self, path: str) -> None:
        await self._shell.make_dir(path)

    async def remove(self, path: str) -> None:
        await self._shell.remove(path)

    async def exists(self, path: str) -> bool:
        return await self._shell.exists(path)


class _Commands:
    def __init__(self, backend: SandcoverySandboxBackend) -> None:
        self._backend = backend

    @property
    def ref(self) -> WorkspaceRef | None:
        return self._backend.ref

    async def working_dir(self) -> str:
        return await self._backend.working_dir()

    async def run(
        self,
        command: WorkspaceCommand,
        *,
        shell: bool = False,
        env: Mapping[str, str] | None = None,
        timeout: float | None = None,
    ) -> CommandResult:
        return await self._backend.run(command, shell=shell, env=env, timeout=timeout)


@dataclass
class SandcoverySandbox(AbstractCapability[AgentDepsT]):
    sandcovery: AsyncSandcovery
    options: CreateSandboxRequestDict = field(default_factory=CreateSandboxRequestDict)

    def get_workspace(
        self, ctx: RunContext[AgentDepsT], *, ref: WorkspaceRef | None
    ) -> WorkspaceBackend | None:
        if ref is not None and ref.provider != "sandcovery":
            return None
        return SandcoverySandboxBackend(self.sandcovery, self.options, ref)
