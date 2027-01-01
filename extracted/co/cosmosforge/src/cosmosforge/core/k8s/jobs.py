"""Harbor jobs for model-backed Kubernetes reviews and rollouts."""

import asyncio
import json
from contextlib import contextmanager

import toml

from cosmosforge.core.agents import CODEX, PI, harbor_agent
from cosmosforge.core.checks import rubric_result
from cosmosforge.core.environment.harbor_task import load_task_config, stage_harbor_task
from cosmosforge.core.environment.harbor_timeouts import task_timeouts
from cosmosforge.core.k8s.cluster import cluster_scope, rollout_admission, settings, task_images
from cosmosforge.core.k8s.isolation import model_egress
from cosmosforge.core.k8s.model import model_settings
from cosmosforge.core.rollouts.harbor_runner import rollout_config, run_job

ROLLOUT_START_FLOOR_SEC = 1800


def environment(cluster, attempt, images, lifetime_sec, **kwargs):
    return {"import_path": "cosmosforge.core.k8s.environment:KubernetesEnvironment",
            "kwargs": {"cluster": cluster, "attempt": attempt, "images": images,
                       "lifetime_sec": int(lifetime_sec), **kwargs}}


def agent(spec):
    harness = spec["harness"]
    return harbor_agent(harness, spec["model"], spec["kwargs"], spec["env"],
                        import_path={"codex": CODEX, "pi": PI}.get(harness))


def rollout(owner, task_id, task_dir, output, n, harness, model, *, reserve_retry=None,
            release_retry=None):
    from cosmosforge.core.structure import require_single_stage
    require_single_stage(task_dir)
    config = settings()
    cluster = cluster_scope(config, output)
    images = task_images(config, owner, task_id, task_dir, output, harness)
    from cosmosforge.core.providers.deepseek import configured_route
    route = configured_route(model, "rollout", "k8s")
    spec, bridge = model_settings(config, output, harness, route.model if route else model,
                                  route_resolved=route is not None)
    from cosmosforge.core.k8s.rollout_network import OVERRIDE_KEY, override_eligible, override_transform
    original_task = load_task_config(task_dir)
    from cosmosforge.core.k8s.instruments.layout import layout
    from cosmosforge.core.k8s.isolation.identity import ROOT_USERS
    from cosmosforge.core.k8s.offline import supported as offline_rollout_supported

    compose = layout(task_dir / "environment", original_task) if images.get("instrument") else None
    side = compose.side if compose else None
    offline = offline_rollout_supported(config, original_task, side, spec["harness"], spec["model"])
    if side and original_task.environment.network_mode == "no-network" and not offline:
        raise ValueError("Offline Compose rollout requires the controller model relay")
    if offline:
        from cosmosforge.core.k8s.offline.relay import credentials

        client_key = credentials()
        bridge.update(offline_client_key=client_key)
        spec["env"]["ANTHROPIC_API_KEY"] = client_key
    account = original_task.agent.user
    identity = {} if account in ROOT_USERS else {"rollout_agent_user": account}
    overridden = not offline and config.get(OVERRIDE_KEY) is True and override_eligible(original_task)
    task_dir = stage_harbor_task(task_dir, output / "task" / task_dir.name,
                                 transform=override_transform if overridden else side.stage if side else None)
    network_override = {"reason": OVERRIDE_KEY, "effective_agent_network": "public",
                        "original_environment_network": original_task.environment.network_mode.value,
                        "original_agent_network": original_task.agent.network_mode.value
                        if original_task.agent.network_mode else None,
                        "verifier_network_preserved": True} if overridden else None
    if network_override:
        (output / "network-override.json").write_text(json.dumps(network_override, indent=2))
    task = load_task_config(task_dir)
    firewall_image = config.get(model_egress.CONFIG_KEY) if not offline and model_egress.eligible(task) else None
    agent_timeout, declared, timeout = task_timeouts(task_dir, attempts=n)
    build_budget = task.environment.build_timeout_sec
    start_budget = max(build_budget, ROLLOUT_START_FLOOR_SEC)
    timeout += n * 2 * (start_budget - build_budget)
    payload = rollout_config(task_dir, agent(spec), n, agent_timeout, declared)
    payload["environment_build_timeout_multiplier"] = start_budget / build_budget
    payload["environment"] = environment(
        cluster, output.name, images, timeout, model_bridge=bridge, **identity,
        firewall_image=firewall_image, capacity_start_sec=ROLLOUT_START_FLOOR_SEC,
        verifier_storage_mb=task.environment.storage_mb, verifier_memory_mb=task.environment.memory_mb,
        admission=rollout_admission(config) if n == 1 else None,
        capacity_path=str(output.resolve()) if n == 1 else None,
    )
    proc = run_job(output / "job-config.yaml", payload, timeout, timeout_label="Harbor")
    from cosmosforge.core.rollouts.retry import recover
    from cosmosforge.core.k8s.capacity_wait import check_wait

    @contextmanager
    def retry_setup(retry, selected):
        alternate, target = model_settings(config, output, harness, selected, route_resolved=True)
        if offline:
            target["offline_client_key"] = client_key
            alternate["env"]["ANTHROPIC_API_KEY"] = client_key
        retry["environment"]["kwargs"]["model_bridge"] = target
        retry["agents"][0].update(agent(alternate))
        yield alternate

    report = recover(task_id, output, n, spec, payload, proc, timeout, reserve_retry=reserve_retry,
                     release_retry=release_retry, capacity_check=check_wait if n == 1 else None,
                     route=route, retry_setup=retry_setup)
    for record in (report, *report.get("trials", [])):
        if network_override:
            record["network_override"] = network_override
        if offline:
            record["model_transport"] = "ack-exec"
    return report


def reviewer_images(config, *, tbs=False):
    images = config.get("rubric_images") or {}
    if tbs and images.get("tbs_agent"):
        return {**images, "agent": images["tbs_agent"]}
    return images


def rubrics(task_dir, output, config, cluster, attempt, harness, model, *, analysis=None):
    from cosmosforge.core.images.review import review_job

    output.mkdir(parents=True, exist_ok=True)
    spec, bridge = model_settings(config, output, harness, model, route_resolved=True)
    images = reviewer_images(config, tbs=bool(analysis))
    if not images or not images.get("agent") or images.get("verifier") not in images.get("guarded", []):
        raise ValueError("K8s rubrics requires a rubric agent image and a guarded verifier image")

    def configure_wrapper(path, task):
        # Review agents inspect and execute the task's tooling. The generic
        # checker wrapper's 1 GiB defaults are too small for scientific tasks.
        requested = load_task_config(task_dir).environment
        review_env = task.setdefault('environment', {})
        for field in ('cpus', 'memory_mb', 'storage_mb'):
            value = getattr(requested, field, None)
            if value is not None:
                review_env[field] = max(review_env.get(field) or 0, value)
        task["verifier"].update(environment_mode="separate", network_mode="no-network")
        task["verifier"]["environment"] = {"workdir": "/app", "network_mode": "no-network"}

        path.write_text(toml.dumps(task))
        _, _, timeout = task_timeouts(path.parent)
        return environment(cluster, attempt, images, timeout, model_bridge=bridge), timeout

    report, job_dir = asyncio.run(review_job(task_dir, output, agent(spec),
                                             analysis=analysis, cluster_setup=configure_wrapper))
    return report if analysis else rubric_result(report, job_dir)
