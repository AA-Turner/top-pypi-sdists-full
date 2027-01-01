"""Harbor Docker backend with a build-only overseas retry."""

import asyncio
import os
import shlex
import time
import subprocess
import uuid
from pathlib import Path
from time import monotonic
from contextlib import suppress

from harbor.environments.docker.docker import DockerEnvironment, _sanitize_docker_compose_project_name
from harbor.environments.base import ExecResult

from cosmosforge.core.images import builder
from cosmosforge.core.images.policy.dependencies import BuildDependencyError
from cosmosforge.core.images.upstream import acr, compose as upstream_compose
from cosmosforge.core.images.network import StaticNetworkIsolation
from cosmosforge.core.environment.mirror_task import _mirror_image, _mirror_values


class DownloadEnvironment(StaticNetworkIsolation, DockerEnvironment):
    _failed_builds: dict[tuple[Path, str], tuple[type[BuildDependencyError], str]] = {}

    @classmethod
    def _egress_control_kernel_support(cls):
        # This runs inside Harbor too: a successful parent-process preflight
        # cannot populate the child's capability cache.
        for attempt in range(3):
            name = "cf-network-probe-" + uuid.uuid4().hex
            command = cls._engine_cmd(
                "container", "run", "--rm", "--network", "none", "--name", name,
                cls._EGRESS_CONTROL_KERNEL_PROBE_IMAGE, "sh", "-c",
                cls._EGRESS_CONTROL_KERNEL_PROBE_SCRIPT)
            try:
                result = subprocess.run(command, capture_output=True, text=True, timeout=60)
                if result.returncode == 0:
                    return True
            except (OSError, subprocess.TimeoutExpired):
                pass
            finally:
                # A killed Docker client can leave a pending container behind.
                try:
                    subprocess.run(cls._engine_cmd("container", "rm", "--force", name),
                                   capture_output=True, timeout=10)
                except (OSError, subprocess.TimeoutExpired):
                    pass
            if attempt < 2:
                time.sleep(3)
        raise RuntimeError("Docker network-policy capability probe unavailable after retries; "
                           "environment startup stopped without weakening network isolation")

    def _compose_env_vars(self, include_os_env=True):
        env = {**super()._compose_env_vars(include_os_env=include_os_env),
               "BUILDKIT_PROGRESS": "plain", "COMPOSE_PROGRESS": "plain"}
        if client := getattr(self, "_buildx_directory", None):
            env["BUILDX_CONFIG"] = client
        return env

    def __init__(self, *, original_task=None, staged_task=None, sequential_stages=False, **kwargs):
        self._sequential_stages = sequential_stages
        if "__verifier__" in kwargs.get("session_id", ""):
            kwargs["extra_docker_compose"] = [
                path for path in kwargs.get("extra_docker_compose", [])
                if Path(path).name != "inference-relay-compose.yaml"]
        self.original_task = Path(original_task) if original_task else None
        self.staged_task = Path(staged_task) if staged_task else None
        self._upstream_compose_overlay = None
        self._upstream_compose_aliases = []
        super().__init__(**kwargs)

    @property
    def _docker_compose_paths(self):
        paths = super()._docker_compose_paths
        if self._upstream_compose_overlay:
            paths.append(self._upstream_compose_overlay)
        return paths

    async def exec(self, command, cwd=None, env=None, timeout_sec=None, user=None):
        image = os.environ.get("COSMOSFORGE_VERIFIER_VM_IMAGE")
        if (image and self._static_no_network and "__verifier__" in self.session_id
                and command.startswith("(/tests/test.sh) > ") and not self._is_windows_container):
            from cosmosforge.core.k8s.isolation.compatibility import landlock_abi
            if landlock_abi(self.environment_dir) >= 3:
                from cosmosforge.core.images.verifier import execute
                return await asyncio.wait_for(execute(self, image, command, cwd, env, user), timeout_sec)
        result = await super().exec(command, cwd, env, timeout_sec, user)
        from cosmosforge.core.environment.diagnostics.verifier import record
        record(self.trial_paths, command, result.return_code, result.stderr)
        return result

    async def upload_file(self, source_path, target_path):
        await super().upload_file(source_path, target_path)
        # An ACK single-file download uses a private temporary file. Restore read
        # access only on the verifier copy of a submitted file for the sandbox UID.
        if (self._static_no_network and "__verifier__" in self.session_id
                and Path(target_path).is_relative_to("/app/results") and ".." not in Path(target_path).parts
                and not self._is_windows_container):
            from cosmosforge.core.k8s.isolation.compatibility import landlock_abi
            from cosmosforge.core.environment.harbor_task import load_task_config
            if not landlock_abi(self.environment_dir):
                return
            task = load_task_config(self.environment_dir.parent)
            if any(str(getattr(a, "source", a)) == target_path for a in (task.artifacts or [])):
                path = shlex.quote(str(target_path))
                result = await self.exec(f"test -f {path} && test ! -L {path} && chmod a+r -- {path}", user="root")
                if result.return_code:
                    raise RuntimeError("Cannot make the uploaded verifier artifact readable")

    async def upload_dir(self, source_dir, target_dir):
        await super().upload_dir(source_dir, target_dir)
        # Compose cp creates root-owned files. Harbor scopes the default user
        # to the oracle during this upload. Preserve private file modes.
        user = self.default_user
        if target_dir != "/solution" or self._is_windows_container or user in (None, 0, "0", "root"):
            return
        owner = shlex.quote(str(user).split(":", 1)[0])
        result = await self.exec(command=f"chown -hR -- {owner} /solution", user="root", timeout_sec=60)
        if result.return_code:
            raise RuntimeError("Could not assign the uploaded oracle solution to the configured agent user")

    async def start(self, force_build=False):
        if self._sequential_stages:
            from cosmosforge.core.images.policy import phases
            await phases.enter(self)
        started = monotonic()
        budget = self.task_env_config.build_timeout_sec
        output = self.trial_paths.trial_dir / "build"
        if (os.environ.get("COSMOSFORGE_UPSTREAM_SSH") and not self._is_windows_container
                and self._environment_docker_compose_path.is_file()):
            self._upstream_compose_overlay = await asyncio.to_thread(
                upstream_compose.prepare, self._environment_docker_compose_path,
                self.original_task, self.staged_task, output, acr.build_relay_budget(budget),
                self._upstream_compose_aliases,
                default_main_build=force_build or not self.task_env_config.docker_image)
        if self.task_env_config.docker_image:
            image = self.task_env_config.docker_image
            # stage_task may already have rewritten the image; restore upstream
            # identity only for the fallback download and tag the selected name.
            registry = _mirror_values()[0]
            original = image.removeprefix(registry + "/")
            output.mkdir(parents=True, exist_ok=True)
            remaining = max(0, budget - (monotonic() - started))
            local = None
            if not self._is_windows_container and not await asyncio.to_thread(builder.cached, image):
                local = await asyncio.to_thread(acr.fetch, original, output, remaining)
            remaining = max(0, budget - (monotonic() - started))
            if local:
                if "@" in image:
                    self.task_env_config = self.task_env_config.model_copy(update={"docker_image": local})
                else:
                    await asyncio.to_thread(builder.run, ["docker", "tag", local, image],
                                            output / "tag.log", timeout=remaining)
            elif os.environ.get("COSMOSFORGE_LOCAL_SERVICE") == "1":
                await asyncio.to_thread(builder.pull_local, image, original, output,
                                        remaining)
            elif not await asyncio.to_thread(builder.cached, image):
                loaded = await asyncio.to_thread(builder.pull, original, _mirror_image(original, registry),
                                                 output, remaining, prefer_relay=False)
                if "@" in image:
                    self.task_env_config = self.task_env_config.model_copy(update={"docker_image": loaded})
                elif image != loaded:
                    await asyncio.to_thread(builder.run, ["docker", "tag", loaded, image],
                                            output / "tag.log")
        await super().start(force_build)
        if self._effective_cpus and "__verifier__" not in self.session_id and not self._is_windows_container:
            from cosmosforge.core.environment.cpu_budget import install_cpu_budget
            await install_cpu_budget(self)

    async def stop(self, delete: bool):
        try:
            await super().stop(delete)
            if self._sequential_stages:
                from cosmosforge.core.images.policy import phases
                await phases.stopped(self)
        finally:
            for image in self._upstream_compose_aliases:
                with suppress(OSError, RuntimeError, builder.BuildTimeout):
                    await asyncio.to_thread(builder.run, ["docker", "image", "rm", image],
                                            self.trial_paths.trial_dir / "build" / "compose-image-tag.log",
                                            timeout=10)

    async def _run_docker_compose_command(self, command, **kwargs):
        if command == ["build"] and self._environment_docker_compose_path.exists():
            from cosmosforge.core.images.policy.compose import guarded_build
            # The Docker driver resolves the aliases from the local engine.
            if self._upstream_compose_aliases:
                command = [*command, "--builder", "default"]
            run = super()._run_docker_compose_command

            async def build():
                from cosmosforge.core.images.upstream.client import isolated_client
                with isolated_client(self._compose_env_vars()) as client:
                    self._buildx_directory = client["BUILDX_CONFIG"]
                    try:
                        return await guarded_build(self, run, command, kwargs)
                    finally:
                        self._buildx_directory = None

            return await self._build_once(build)
        if command and command[0] == "up" and not self._environment_docker_compose_path.exists():
            command = [*command, "--no-build"]
        if command != ["build"] or self._environment_docker_compose_path.exists():
            return await super()._run_docker_compose_command(command, **kwargs)
        original = self.environment_dir
        if self.original_task and self.staged_task:
            original = self.original_task / self.environment_dir.relative_to(self.staged_task)
        output = self.trial_paths.trial_dir / "build"

        def prepare():
            with builder.build_lock(self.environment_id):
                builder.build(original, self.environment_dir, self._main_image_name, output,
                              timeout=int(self.task_env_config.build_timeout_sec))
                project = _sanitize_docker_compose_project_name(self.session_id)
                builder.run(["docker", "tag", self._main_image_name, f"{project}-main:latest"],
                            output / "tag.log")

        await self._build_once(lambda: asyncio.to_thread(prepare))
        return ExecResult(return_code=0, stdout="", stderr="")

    async def _build_once(self, build):
        # The Docker Harbor jobs run trials sequentially and share a job directory.
        key = (self.trial_paths.trial_dir.parent, self.environment_id)
        if failure := self._failed_builds.get(key):
            error_type, message = failure
            raise error_type(message)
        try:
            return await build()
        except BuildDependencyError as exc:
            self._failed_builds[key] = type(exc), str(exc)
            raise
