from __future__ import annotations

import errno
import json
import shlex
import uuid
from typing import Any, Literal, overload

import anyio
from inspect_ai.util import (
    ExecResult,
    OutputLimitExceededError,
    SandboxEnvironment,
    SandboxEnvironmentConfigType,
    SandboxEnvironmentLimits,
    SandboxTimeoutError,
    SandboxUserUnsupportedError,
    sandboxenv,
)
from pydantic import ConfigDict

from ._client import (
    AsyncSandcovery,
    FileTooLargeError,
    SandcoveryError,
    named,
)
from ._models import CreateSandboxRequest, InvalidRequestError, UnsupportedError


def _is_directory(error: SandcoveryError) -> bool:
    return (
        isinstance(error.body, InvalidRequestError)
        and error.body.reason == "is_directory"
    )


class SandcoverySandboxConfig(CreateSandboxRequest):
    model_config = ConfigDict(extra="forbid")

    def __hash__(self) -> int:
        return hash(json.dumps(self.model_dump(mode="json"), sort_keys=True))


@sandboxenv(name="sandcovery")
class SandcoverySandboxEnvironment(SandboxEnvironment):
    def __init__(self, sandcovery: AsyncSandcovery, sandbox_id: str) -> None:
        super().__init__()
        self._sandcovery = sandcovery
        self.sandbox_id = sandbox_id

    @classmethod
    def config_deserialize(cls, config: dict[str, Any]) -> SandcoverySandboxConfig:
        return SandcoverySandboxConfig.model_validate(config)

    @classmethod
    async def sample_init(
        cls,
        task_name: str,
        config: SandboxEnvironmentConfigType | None,
        metadata: dict[str, str],
    ) -> dict[str, SandboxEnvironment]:
        sandcovery = named(AsyncSandcovery(), "inspect-ai")
        spec = SandcoverySandboxConfig.model_validate(config or {}).model_dump(
            mode="json", exclude_unset=True
        )
        with anyio.CancelScope(shield=True):
            sandbox = await sandcovery.sandboxes.create(**spec)
        return {"default": cls(sandcovery, sandbox.id)}

    @classmethod
    async def sample_cleanup(
        cls,
        task_name: str,
        config: SandboxEnvironmentConfigType | None,
        environments: dict[str, SandboxEnvironment],
        interrupted: bool,
    ) -> None:
        for environment in environments.values():
            sandbox = environment.as_type(cls)
            await sandbox._sandcovery.sandboxes.destroy(sandbox.sandbox_id)
            await sandbox._sandcovery.aclose()

    async def exec(
        self,
        cmd: list[str],
        input: str | bytes | None = None,
        cwd: str | None = None,
        env: dict[str, str] | None = None,
        user: str | None = None,
        timeout: int | None = None,
        timeout_retry: bool = True,
        concurrency: bool = True,
    ) -> ExecResult[str]:
        if user is not None:
            raise SandboxUserUnsupportedError(
                f"Sandcovery runs every command as the sandbox's user, not {user!r}."
            )
        command = shlex.join(cmd)
        if input is not None:
            stdin = f"/tmp/sandcovery-stdin-{uuid.uuid4().hex}"
            await self._sandcovery.sandboxes.write_file(self.sandbox_id, stdin, input)
            command = f"{command} < {stdin}; status=$?; rm -f -- {stdin}; exit $status"
        try:
            result = await self._sandcovery.sandboxes.exec(
                self.sandbox_id, command, cwd=cwd, env=env, timeout_seconds=timeout
            )
        except SandcoveryError as error:
            if (
                isinstance(error.body, UnsupportedError)
                and error.body.reason == "output_too_large"
            ):
                raise OutputLimitExceededError(
                    f"one command ({error})", None
                ) from error
            raise
        if result.timed_out and timeout is not None:
            raise SandboxTimeoutError(
                f"Command timed out after {timeout} seconds",
                result.stdout + result.stderr,
                reason="command",
            )
        return ExecResult(
            success=result.exit_code == 0,
            returncode=result.exit_code,
            stdout=result.stdout,
            stderr=result.stderr,
        )

    async def write_file(
        self, file: str, contents: str | bytes, *, user: str | None = None
    ) -> None:
        if user is not None:
            raise SandboxUserUnsupportedError(
                f"Sandcovery writes every file as the sandbox's user, not {user!r}."
            )
        try:
            await self._sandcovery.sandboxes.write_file(self.sandbox_id, file, contents)
        except SandcoveryError as error:
            if _is_directory(error):
                raise IsADirectoryError(errno.EISDIR, "Is a directory", file) from error
            raise

    @overload
    async def read_file(
        self, file: str, text: Literal[True] = True, *, user: str | None = None
    ) -> str: ...

    @overload
    async def read_file(
        self, file: str, text: Literal[False], *, user: str | None = None
    ) -> bytes: ...

    async def read_file(
        self, file: str, text: bool = True, *, user: str | None = None
    ) -> str | bytes:
        if user is not None:
            raise SandboxUserUnsupportedError(
                f"Sandcovery reads every file as the sandbox's user, not {user!r}."
            )
        try:
            contents = await self._sandcovery.sandboxes.read_file(
                self.sandbox_id,
                file,
                max_bytes=SandboxEnvironmentLimits.MAX_READ_FILE_SIZE,
            )
        except FileTooLargeError:
            raise OutputLimitExceededError(
                SandboxEnvironmentLimits.MAX_READ_FILE_SIZE_STR, None
            ) from None
        except SandcoveryError as error:
            if error.code == "not_found":
                raise FileNotFoundError(file) from error
            if _is_directory(error):
                raise IsADirectoryError(errno.EISDIR, "Is a directory", file) from error
            if error.code == "unsupported" and str(error).startswith(
                "Sandcovery downloads at most "
            ):
                raise OutputLimitExceededError(
                    "the provider's download limit", None
                ) from error
            raise
        return contents.decode() if text else contents
