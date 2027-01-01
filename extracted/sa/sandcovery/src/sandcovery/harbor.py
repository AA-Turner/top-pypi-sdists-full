from __future__ import annotations

import asyncio
import contextlib
import shlex
from collections.abc import Awaitable, Callable, Coroutine
from decimal import Decimal
from functools import wraps
from pathlib import Path
from typing import Any

import anyio
import httpx2
from harbor.environments.base import BaseEnvironment, ExecResult
from harbor.environments.definition import effective_exec_cwd, parse_dockerfile_workdir
from harbor.environments.options import EnvironmentOptions

from ._client import AsyncSandcovery, SandcoveryError, named
from ._models import LATE_CREATE_SECONDS, CreateSandboxRequest


class RuntimeRequestError(Exception):
    """Harbor looks its error policy up by class name, and under this one it records a trial without grading it."""


def _ungraded[**P, R](
    method: Callable[P, Awaitable[R]],
) -> Callable[P, Coroutine[Any, Any, R]]:
    @wraps(method)
    async def ungraded(*args: P.args, **kwargs: P.kwargs) -> R:
        try:
            return await method(*args, **kwargs)
        except (SandcoveryError, httpx2.HTTPError) as error:
            raise RuntimeRequestError(f"{type(error).__name__}: {error}") from error

    return ungraded


class SandcoveryEnvironmentOptions(CreateSandboxRequest, EnvironmentOptions):
    pass


class SandcoveryEnvironment(BaseEnvironment):
    options_model = SandcoveryEnvironmentOptions
    _sandbox_id: str
    _ttl_seconds: int

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        self._sandcovery = named(AsyncSandcovery(), "harbor")
        self._workdir = parse_dockerfile_workdir(self.environment_dir / "Dockerfile")

    @staticmethod
    def type() -> str:
        return "sandcovery"

    def _validate_definition(self) -> None:
        options = SandcoveryEnvironmentOptions.model_validate(self.options)
        if (
            not self.task_env_config.docker_image
            and "image" not in options.model_fields_set
        ):
            raise ValueError(
                "Sandcovery starts a task from [environment].docker_image. Set it in task.toml, or pass the image "
                "environment kwarg. Setting it to null starts the provider's default image."
            )

    @_ungraded
    async def start(self, force_build: bool) -> None:
        options = SandcoveryEnvironmentOptions.model_validate(self.options).model_dump(
            mode="json",
            exclude_unset=True,
            exclude=set(EnvironmentOptions.model_fields),
        )
        memory = self._effective_memory_mb
        size = f"{self._effective_cpus or 'n'}x{'n' if memory is None else f'{Decimal(memory) / 1024:f}'}"
        spec: dict[str, Any] = {"image": self.task_env_config.docker_image}
        if "slugs" not in options:
            spec["slug"] = f"sandcovery/{size}"
        creating = asyncio.ensure_future(
            self._sandcovery.sandboxes.create(**spec | options)
        )
        try:
            sandbox = await asyncio.shield(creating)
        except asyncio.CancelledError:
            with contextlib.suppress(Exception):
                late = await asyncio.wait_for(creating, LATE_CREATE_SECONDS)
                self._sandbox_id, self._ttl_seconds = late.id, late.ttl_seconds
            raise
        self._sandbox_id, self._ttl_seconds = sandbox.id, sandbox.ttl_seconds
        self.logger.info(f"Started Sandcovery sandbox {sandbox.id} ({sandbox.slug})")
        workdir = effective_exec_cwd(None, self.task_env_config.workdir, self._workdir)
        dirs = self._ensure_dirs_command(
            [*self._mount_targets(writable_only=True), *filter(None, [workdir])]
        )
        result = await self._sandcovery.sandboxes.exec(
            self._sandbox_id,
            shlex.join(["bash", "-c", dirs]),
            cwd="/",
            timeout_seconds=self._ttl_seconds,
            cap_timeout=True,
        )
        if result.exit_code != 0:
            raise RuntimeError(result.stderr)
        await self._upload_environment_dir_after_start()

    async def stop(self, delete: bool) -> None:
        if delete and hasattr(self, "_sandbox_id"):
            await self._sandcovery.sandboxes.destroy(self._sandbox_id)
        await self._sandcovery.aclose()

    @_ungraded
    async def exec(
        self,
        command: str,
        cwd: str | None = None,
        env: dict[str, str] | None = None,
        timeout_sec: int | None = None,
        user: str | int | None = None,
    ) -> ExecResult:
        user = self._resolve_user(user)
        if user is not None and str(user) not in ("root", "0"):
            raise ValueError(
                f"Sandcovery runs every command as the image's user, so it can't run one as {user!r}."
            )
        result = await self._sandcovery.sandboxes.exec(
            self._sandbox_id,
            shlex.join(["bash", "-c", command]),
            cwd=effective_exec_cwd(cwd, self.task_env_config.workdir, self._workdir),
            env=self._merge_env(env),
            timeout_seconds=timeout_sec or self._ttl_seconds,
            cap_timeout=not timeout_sec,
        )
        return ExecResult(
            stdout=result.stdout, stderr=result.stderr, return_code=result.exit_code
        )

    @_ungraded
    async def upload_file(self, source_path: Path | str, target_path: str) -> None:
        await self._sandcovery.sandboxes.write_file(
            self._sandbox_id, target_path, Path(source_path).read_bytes()
        )

    @_ungraded
    async def upload_dir(self, source_dir: Path | str, target_dir: str) -> None:
        await self._sandcovery.sandboxes.upload_dir(
            self._sandbox_id, source_dir, target_dir
        )

    @_ungraded
    async def download_file(self, source_path: str, target_path: Path | str) -> None:
        target = Path(target_path)
        target.parent.mkdir(parents=True, exist_ok=True)
        try:
            async with await anyio.open_file(target, "wb") as out:
                async for chunk in self._sandcovery.sandboxes.download_file(
                    self._sandbox_id, source_path
                ):
                    await out.write(chunk)
        except BaseException:
            target.unlink(missing_ok=True)
            raise

    @_ungraded
    async def download_dir(self, source_dir: str, target_dir: Path | str) -> None:
        await self._sandcovery.sandboxes.download_dir(
            self._sandbox_id, source_dir, target_dir
        )
