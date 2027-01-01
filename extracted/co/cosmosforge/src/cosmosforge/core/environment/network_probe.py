"""Prepare Harbor's Docker network-policy probe before restricted task runs."""

import subprocess
import tomllib
import os
import re
from pathlib import Path

from cosmosforge.core.environment.mirror_task import _mirror_image
from cosmosforge.core.environment.download_proxy import proxy_env
from cosmosforge.core.environment.harbor_task import load_task_config


def _ensure_image(image: str) -> None:
    inspected = subprocess.run(["docker", "image", "inspect", image],
                               capture_output=True, timeout=15, check=False)
    if inspected.returncode:
        subprocess.run(["docker", "pull", image], timeout=300, check=True,
                       capture_output=True)


def _oracle_nop_needs_probe(task_dir: Path) -> bool:
    from harbor.models.task.config import NetworkMode, TaskOS
    from harbor.models.task.verifier_mode import (
        resolve_effective_verifier_env_config, resolve_step_verifier_mode,
        resolve_task_verifier_mode,
    )
    from harbor.models.trial.config import AgentConfig, EnvironmentConfig, VerifierConfig
    from harbor.trial.network_policy import resolve_trial_network_plan

    task = load_task_config(task_dir)
    agent, environment, verifier = AgentConfig(), EnvironmentConfig(), VerifierConfig()
    main_modes = set()
    for step in task.steps or [None]:
        mode = (resolve_step_verifier_mode(task, step) if step is not None
                else resolve_task_verifier_mode(task))
        plan = resolve_trial_network_plan(task, agent, environment, verifier, step,
                                          verifier_mode=mode)
        main_modes.update((plan.agent_env_baseline.network_mode, plan.agent_phase.network_mode))
        if plan.verifier_env_baseline is None:
            main_modes.add(plan.verifier_phase.network_mode)
        else:
            verifier_env = resolve_effective_verifier_env_config(task, step)
            verifier_modes = {plan.verifier_env_baseline.network_mode,
                              plan.verifier_phase.network_mode}
            if (verifier_modes != {NetworkMode.PUBLIC}
                    and (verifier_modes != {NetworkMode.NO_NETWORK}
                         or verifier_env.os == TaskOS.WINDOWS
                         or task.environment.os == TaskOS.WINDOWS)):
                return True
    return (main_modes != {NetworkMode.PUBLIC}
            and (main_modes != {NetworkMode.NO_NETWORK} or task.environment.os == TaskOS.WINDOWS))


def prepare_docker_network_probe(task_dir: Path, *, oracle_nop: bool = False) -> None:
    if oracle_nop:
        # These agents never add model egress. Harbor's effective policies can
        # use native Docker isolation when every phase in a container is offline.
        if not _oracle_nop_needs_probe(task_dir):
            return
    elif not _rollout_needs_probe(task_dir):
        return

    from harbor.environments.docker.docker import DockerEnvironment

    _ensure_image(DockerEnvironment._EGRESS_CONTROL_KERNEL_PROBE_IMAGE)
    sidecar_file = DockerEnvironment._EGRESS_CONTROL_SIDECAR_CONTEXT_PATH / "Dockerfile"
    base = re.search(r"^FROM\s+(\S+)", sidecar_file.read_text(), re.MULTILINE)
    if base:
        mirror = os.environ.get("COSMOSFORGE_DOCKER_MIRROR", "docker.1ms.run")
        image = base.group(1)
        _ensure_image(image if proxy_env() else _mirror_image(image, mirror.rstrip("/")))
    from cosmosforge.core.images.docker import DownloadEnvironment

    supported = DownloadEnvironment._egress_control_kernel_support()
    if not supported:
        raise RuntimeError("Docker could not verify Harbor network-policy support. "
                           "The probe can fail if Docker cannot start its probe container "
                           "or the daemon kernel lacks nftables support.")


def _rollout_needs_probe(task_dir: Path) -> bool:
    config = tomllib.loads((task_dir / "task.toml").read_text())
    verifier = config.get('verifier', {})
    if (config.get('environment', {}).get('network_mode', 'public') == 'public'
            and config.get('agent', {}).get('network_mode', 'public') == 'public'
            and verifier.get('environment_mode') == 'separate'
            and verifier.get('environment', {}).get('network_mode') == 'no-network'
            and verifier.get('network_mode', 'no-network') == 'no-network'):
        # DownloadEnvironment uses Docker's static network namespace here.
        return False
    policies = (config.get("environment", {}),
                config.get("verifier", {}).get("environment", {}))
    return any(policy.get("network_mode") in {"no-network", "allowlist"}
               for policy in policies)
