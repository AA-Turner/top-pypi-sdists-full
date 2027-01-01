"""Prepare agent/verifier images from the current task snapshot for Kubernetes."""

import hashlib
import json
import os
from concurrent.futures import ThreadPoolExecutor
from contextlib import ExitStack
from pathlib import Path
from time import monotonic, sleep

from cosmosforge import config as server_config
from cosmosforge.core.images import builder, remote as remote_builder
from cosmosforge.core.images.assets import overlay_assets
from cosmosforge.core.images.registry import publish
from cosmosforge.core.images.remote import telemetry
from cosmosforge.core.images.remote.assets import runtime_copy
from cosmosforge.core.images.remote.admission import ImagePublished, build_slot
from cosmosforge.core.images.remote.health import require_capacity
from cosmosforge.core.images.policy.recovery import ImageInfrastructureError
from cosmosforge.core.environment.harbor_task import load_task_config
from cosmosforge.core.environment.mirror_task import stage_task, _mirror_image, _mirror_values, vision_cache


def _build_overlay(image, directory, log, env):
    # This Dockerfile only copies local runtime assets. Restart a stalled
    # BuildKit solve early while keeping the original ten-minute budget.
    command = ["docker", "build", "--pull=false", "-t", image, str(directory)]
    total_timeout = 600
    first_timeout = 120
    delay = 2
    deadline = monotonic() + total_timeout
    try:
        builder.run(command, log, env=env, timeout=first_timeout)
    except builder.BuildTimeout:
        with log.open("a") as stream:
            stream.write(f"\nImage overlay build timed out after {first_timeout}s; retrying in {delay}s\n")
        sleep(delay)
        try:
            builder.run(command, log, env=env, timeout=max(0, deadline - monotonic()))
        except builder.BuildTimeout:
            raise builder.BuildTimeout(command, total_timeout, log) from None


def prepare(config, owner, task_dir, output, harness=None):
    from cosmosforge.core.k8s.capacity_wait import CapacityWait

    try:
        with ExitStack() as pipeline:
            return _prepare(config, owner, task_dir, output, harness, pipeline=pipeline)
    except ImageInfrastructureError as exc:
        output.mkdir(parents=True, exist_ok=True)
        (output / "builder-unavailable.log").write_text(str(exc) + "\n")
        raise CapacityWait("builder") from exc


def _publish_role(role, final, identity, owner, registry, work, remote_env, record):
    with telemetry.track(role, final):
        remote = publish(final, identity, owner, registry, work, env=remote_env)
    temporary = record.with_suffix(".tmp")
    temporary.write_text(json.dumps({"remote": remote, "local": final}))
    temporary.replace(record)
    return remote


def _prepare(config, owner, task_dir, output, harness=None, *, pipeline):
    from harbor.models.task.paths import TaskPaths
    from harbor.models.task.verifier_mode import resolve_verifier_environment_definition
    from harbor.environments.definition import environment_content_hash

    paths = TaskPaths(task_dir)
    task = load_task_config(task_dir)
    if task.steps:
        raise ValueError("Automatic K8s image preparation does not yet support multi-step tasks")
    definition = resolve_verifier_environment_definition(task, paths)
    if not config.get("registry", {}).get("owners", {}).get(owner):
        raise ValueError(f"No registry publication credentials configured for owner {owner}")
    roles = [("agent", paths.environment_dir, task.environment)]
    if definition:
        roles.append(("verifier", definition.directory, definition.config))
    from cosmosforge.core.k8s.instruments.layout import configured, layout
    layouts = {}
    for role, directory, _ in roles:
        if configured(directory):
            plan = layout(directory, task, verifier=role == "verifier")
            if not plan:
                raise ValueError("K8s image preparation does not support this Compose layout")
            layouts[role] = plan
    side = layouts["agent"].side if "agent" in layouts else None
    if side:
        roles.append(("instrument", side.context, task.environment))
    guard = Path(config["build"]["network_guard"])
    if not guard.is_file():
        raise ValueError("Operator-owned verifier network guard is missing")
    binary = config["build"].get("harness_binaries", {}).get(harness) if harness else None
    archive = config["build"].get("harness_archives", {}).get("pi") if harness == "pi" else None
    if archive and not Path(archive).is_file():
        raise ValueError("Operator-owned Pi runtime archive is missing")
    if harness and harness != "pi" and (not binary or not Path(binary).is_file()):
        raise ValueError(f"Operator-owned {harness} binary is required for automatic K8s builds")
    output.mkdir(parents=True, exist_ok=True)
    host = config["build"].get("docker_host")
    remote_env = remote_builder.engine_env(
        host, inspect_host=config["build"].get("inspect_docker_host")) if host is not None else None
    build_timeout_floor = int(config["build"].get("timeout_floor_sec", 0))
    if not 0 <= build_timeout_floor <= 3600:
        raise ValueError("K8s image build timeout floor must be between 0 and 3600 seconds")
    # Mirror the existing transformations without injecting runtime proxy variables.
    if remote_env is None:
        previous = os.environ.get("COSMOSFORGE_DOWNLOAD_PROXY")
        os.environ["COSMOSFORGE_DOWNLOAD_PROXY"] = ""
        try:
            staged = stage_task(task_dir, output / "mirror-task", mirrors=True, dataset_cache=vision_cache())
        finally:
            if previous is None:
                os.environ.pop("COSMOSFORGE_DOWNLOAD_PROXY", None)
            else:
                os.environ["COSMOSFORGE_DOWNLOAD_PROXY"] = previous
    images = {}
    limit = config["build"].get("max_concurrent_builds", 4)
    admitted = False
    agent_push = None
    for role, directory, env in roles:
        if agent_push is not None and agent_push.done():
            images["agent"] = agent_push.result()
            agent_push = None
        contexts = layouts[role].main.contexts if role in layouts else ()
        options = {"local_contexts": contexts} if contexts else {}
        assets = [guard] + ([Path(binary)] if binary and role == "agent" else [])
        if role == "instrument":
            from cosmosforge.core.k8s.isolation import guard_binary
            from cosmosforge.core.k8s import isolation
            assets.append(Path(isolation.__file__).with_name("guard.c"))
        if archive and role == "agent":
            assets.append(Path(archive))
        identity = hashlib.sha256(json.dumps({
            "schema": 2, "owner": owner, "role": role, "source": str(task_dir.resolve()),
            "environment": environment_content_hash(directory, docker_image=env.docker_image),
            "image": env.docker_image, "registry": config["registry"]["push"],
            "assets": [(str(p.resolve()), p.stat().st_size, p.stat().st_mtime_ns) for p in assets],
        }, sort_keys=True).encode()).hexdigest()[:32]
        work = output / role
        work.mkdir(exist_ok=True)
        label = env.docker_image or "cf-base-" + identity + ":v1"
        # Published records are replaced atomically. Do not queue warm tasks.
        # Acquire the task permit before any identity lock to avoid a later
        # role waiting on a duplicate request queued for the same permit.
        record = server_config.SERVER_ROOT / "image-cache" / (identity + ".json")
        if remote_env is None and not admitted:
            try:
                images[role] = json.loads(record.read_text())["remote"]
                continue
            except FileNotFoundError:
                pass
            with telemetry.track(role, label, phase="Waiting for build slot"):
                try:
                    pipeline.enter_context(build_slot(None, limit, pipeline=True, published=record))
                except ImagePublished:
                    images[role] = json.loads(record.read_text())["remote"]
                    continue
            admitted = True
        with ExitStack() as identity_lock, ExitStack() as admission:
            cache = identity_lock.enter_context(builder.build_lock(identity))
            record = cache / (identity + ".json")
            if record.is_file():
                images[role] = json.loads(record.read_text())["remote"]
                continue
            with telemetry.track(role, label, phase="Waiting for build slot"):
                floor = config["build"].get("local_disk_reserve_gib", 0) if remote_env is None else 0
                slot = admission.enter_context(build_slot(remote_env, limit, disk_floor_gb=floor, role=role))
            if agent_push is not None and agent_push.done():
                images["agent"] = agent_push.result()
                agent_push = None
            admission.enter_context(telemetry.track(role, label, slot))
            if remote_env is not None:
                require_capacity(config["build"])
            base = "cf-base-" + identity + ":v1"
            final = "cf-env-" + identity + ":v1"
            cached = builder.cached(final) if remote_env is None else remote_builder.exists(final, remote_env)
            if not cached:
                timeout = max(int(env.build_timeout_sec), build_timeout_floor)
                if remote_env is not None:
                    if env.docker_image:
                        base = env.docker_image
                        if not remote_builder.exists(base, remote_env):
                            remote_builder.pull(base, work, timeout, remote_env)
                    else:
                        if not remote_builder.exists(base, remote_env):
                            remote_builder.build(directory, base, work, timeout, remote_env, **options)
                elif env.docker_image:
                    base = builder.pull(env.docker_image, _mirror_image(env.docker_image, _mirror_values()[0]),
                                        work, timeout=int(env.build_timeout_sec))
                else:
                    builder.build(directory, staged / directory.relative_to(task_dir), base, work,
                                  timeout=timeout, **options)
                extra = work / "overlay"
                extra.mkdir(exist_ok=True)
                inputs = [(guard, "cf-no-network")]
                lines = [f"FROM {base}", "COPY cf-no-network /usr/local/bin/cf-no-network"]
                if role == "instrument":
                    launcher = extra / "cf-instrument"
                    launcher.write_bytes(guard_binary())
                    launcher.chmod(0o755)
                    lines.append("COPY cf-instrument /usr/local/bin/cf-instrument")
                if remote_env is not None and role == "agent" and (archive or binary):
                    lines.append(runtime_copy(archive or binary, harness, work, remote_env))
                elif binary and role == "agent":
                    name = "claude" if harness == "claude-code" else harness
                    inputs.append((binary, name))
                    lines.append(f"COPY {name} /usr/local/bin/{name}")
                if archive and role == "agent" and remote_env is None:
                    inputs.append((archive, "pi-runtime.tar.gz"))
                    lines.append("ADD pi-runtime.tar.gz /opt/cosmosforge-pi/")
                (extra / "Dockerfile").write_text("\n".join(lines) + "\n")
                with overlay_assets(extra, inputs):
                    _build_overlay(final, extra, work / "overlay.log", remote_env)
            # Local registry uploads have their own slot pool. Keep the identity
            # lock but let the next Docker build start while we wait for a push.
            if remote_env is None:
                admission.close()
            args = (role, final, identity, owner, config["registry"], work, remote_env, record)
            registry = config["registry"]
            if (role == "agent" and definition and remote_env is None
                    and (registry.get("publish_helpers") or registry.get("publish_helper"))):
                # Unwind in order: join the upload, unlock its identity, release the task.
                # This also joins on verifier exceptions and submission failures.
                pipeline.enter_context(identity_lock.pop_all())
                executor = pipeline.enter_context(ThreadPoolExecutor(max_workers=1))
                agent_push = executor.submit(_publish_role, *args)
                continue
            if agent_push is not None:
                images["agent"] = agent_push.result()
                agent_push = None
            images[role] = _publish_role(*args)
    if agent_push is not None:
        images["agent"] = agent_push.result()
    images.setdefault("verifier", images["agent"])
    images["guarded"] = list({images["agent"], images["verifier"]})
    (output / "images.json").write_text(json.dumps(images, indent=2))
    return images
