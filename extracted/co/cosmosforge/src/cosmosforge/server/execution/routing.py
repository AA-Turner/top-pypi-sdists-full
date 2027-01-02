"""Select an execution pool before enqueueing, preserving task resource requests."""

from pathlib import Path

from cosmosforge.core.internal_analysis import MODEL_CHECKS
from cosmosforge.core.environment.harbor_task import load_task_config
from cosmosforge.server import store


def review_images_only(checks):
    """These checks inspect the submission inside a service-owned environment."""
    return bool(checks) and set(checks) <= {"format", "ngrams", *MODEL_CHECKS}


def _resource_reasons(role, environment, limits, fields=("cpus", "memory_mb", "storage_mb", "gpus")):
    for field in fields:
        requested = getattr(environment, field, None)
        maximum = limits.get(field)
        if maximum is not None and requested is not None and requested > maximum:
            yield f"{role} {field}={requested} exceeds K8s limit {maximum}"


def rollout_image_error(cluster, owner, task_id, harness):
    if cluster.get("images", {}).get(owner, {}).get(task_id):
        return None
    build = cluster.get("build", {})
    registry = cluster.get("registry", {})
    account = registry.get("owners", {}).get(owner, {})
    if not build or not account.get("prefix"):
        return "K8s task images are unregistered and automatic image builds are unavailable for this account"
    helpers = registry.get("publish_helpers") or [registry.get("publish_helper")]
    if not any(helper and Path(helper).is_file() for helper in helpers):
        if build.get("docker_host") is not None or not Path(account.get("credentials", "")).is_file():
            return "K8s image publication is unavailable for this account"
    if not Path(build.get("network_guard", "")).is_file():
        return "K8s image builder is missing the verifier network guard"
    if harness == "pi":
        archive = build.get("harness_archives", {}).get(harness)
        if archive and not Path(archive).is_file():
            return "K8s image builder is missing the Pi runtime archive"
    elif not Path(build.get("harness_binaries", {}).get(harness, "")).is_file():
        return f"K8s image builder is missing the {harness} binary"
    return None


def backend_plan(owner, task_ids, k8s, *, model=None, review=False, rollout_harness=None, checks=()):
    from cosmosforge.server.execution import model_channels
    if model:
        model_channels.require_credentials(model)
    if not k8s:
        if model:
            model_channels.require_channel(model, "docker")
        return {}
    from cosmosforge.core.k8s.cluster import review_settings, settings
    cluster = review_settings() if review else settings()
    if "docker_fallback" not in cluster:
        if rollout_harness:
            for task_id in task_ids:
                if issue := rollout_image_error(cluster, owner, task_id, rollout_harness):
                    raise ValueError(f"{task_id}: {issue}. Use --docker to run this rollout.")
        return {"backend": "k8s"}
    reason = model_channels.unavailable(model, "k8s") if model else None
    if reason:
        if not cluster.get("docker_fallback", False):
            raise ValueError(reason + "; Docker fallback is disabled; request was not queued")
        model_channels.require_channel(model, "docker")
        return {"requested_backend": "k8s", "backend": "docker", "task_backends": {
            task_id: {"backend": "docker", "fallback_reason": reason} for task_id in task_ids}}
    from harbor.models.task.paths import TaskPaths
    from harbor.models.task.verifier_mode import resolve_verifier_environment_definition
    from cosmosforge.core.k8s.isolation.identity import ROOT_USERS, named_user
    from cosmosforge.core.k8s.isolation.model_egress import CONFIG_KEY

    limits = cluster.get("container_limits", {})
    plans = {}
    shared_review = review and review_images_only(checks)
    for task_id in task_ids:
        if shared_review:
            # Only the rubric wrapper inherits resources from the submitted task.
            reasons = []
            if set(checks).intersection(MODEL_CHECKS):
                task = load_task_config(store.find_task_payload(owner, task_id))
                reasons.extend(_resource_reasons("agent", task.environment, limits,
                                                 ("cpus", "memory_mb", "storage_mb")))
            plans[task_id] = ({"backend": "docker", "fallback_reason": "; ".join(reasons)}
                              if reasons else {"backend": "k8s"})
            continue
        task_dir = store.find_task_payload(owner, task_id).resolve()
        paths = TaskPaths(task_dir)
        task = load_task_config(task_dir)
        roles = [("agent", paths.environment_dir, task.environment)]
        verifier = resolve_verifier_environment_definition(task, paths)
        if verifier:
            roles.append(("verifier", verifier.directory, verifier.config))
        from cosmosforge.core.k8s.rollout_network import network_fallback_reason, OVERRIDE_KEY, override_eligible
        network_reason = network_fallback_reason(
            task, public_proxy=cluster.get("public_proxy"), review=review,
            offline_model_egress=bool(cluster.get(CONFIG_KEY) and cluster.get("model_bridge")),
            override_no_network=cluster.get(OVERRIDE_KEY) is True,
        )
        reasons = [network_reason] if network_reason else []
        from cosmosforge.core.k8s.instruments.layout import configured, layout
        from cosmosforge.core.k8s.offline import supported as offline_rollout_supported
        compose = layout(paths.environment_dir, task) if configured(paths.environment_dir) else None
        offline_rollout = False
        if compose and compose.side and task.environment.network_mode == "no-network":
            offline_rollout = not review and offline_rollout_supported(
                cluster, task, compose.side, rollout_harness, model)
            if (review and cluster.get("offline_service_pods") is True) or offline_rollout:
                reasons = []
            else:
                reasons.append("Offline Compose requires a verified no-egress reviewer or a separate model bridge")
        if rollout_harness:
            if issue := rollout_image_error(cluster, owner, task_id, rollout_harness):
                reasons.append(issue)
        for role in ("agent", "verifier"):
            user = getattr(getattr(task, role, None), "user", None)
            oracle_user = role == "agent" and review and "oracle-nop" in checks and named_user(user)
            rollout_user = (role == "agent" and rollout_harness and named_user(user)
                            and (task.environment.network_mode == "public" or offline_rollout)
                            and not task.steps)
            if user not in ROOT_USERS and not (oracle_user or rollout_user):
                reasons.append(f"{role} user={user} requires Docker user switching")
        if task.steps:
            reasons.append("K8s does not support multi-step tasks")
        for role, directory, environment in roles:
            if role == 'verifier':
                from cosmosforge.core.k8s.isolation.compatibility import requires_chroot, requires_loopback
                if environment.network_mode == 'no-network' and requires_loopback(directory):
                    reasons.append('offline verifier requires Docker loopback networking')
                if requires_chroot(directory):
                    reasons.append('verifier requires Docker chroot support')
            if configured(directory):
                supported = compose if role == "agent" else layout(directory, task, verifier=True)
                if not supported:
                    reasons.append(f"{role} requires Docker Compose")
                elif supported.side:
                    registered = cluster.get("images", {}).get(owner, {}).get(task_id)
                    if registered and not registered.get("instrument"):
                        reasons.append("Kubernetes instrument image is missing")
            reasons.extend(_resource_reasons(role, environment, limits))
        plans[task_id] = {"backend": "docker" if reasons else "k8s"}
        if (not reasons and not review and not offline_rollout
                and cluster.get(OVERRIDE_KEY) is True and override_eligible(task)):
            plans[task_id]["network_override"] = {"agent": "public", "reason": OVERRIDE_KEY}
        if reasons:
            plans[task_id]["fallback_reason"] = "; ".join(reasons)
    backends = {plan["backend"] for plan in plans.values()}
    if "docker" in backends and cluster.get("docker_fallback", True) is False:
        reasons = "; ".join(f"{task_id}: {plan['fallback_reason']}"
                             for task_id, plan in plans.items()
                             if plan["backend"] == "docker")
        raise ValueError(f"K8s cannot run the requested task ({reasons}); Docker fallback is disabled")
    if model and "docker" in backends:
        model_channels.require_channel(model, "docker")
    return {"requested_backend": "k8s", "backend": next(iter(backends)) if len(backends) == 1 else "mixed",
            "task_backends": plans}


def k8s_capability_error(cluster, *, static, model, rubrics, harness, require_advertised_harness=False):
    """Validate the shared image requirements for K8s admission and fallback."""
    if static and not cluster.get("review_image"):
        return "K8s static review image is not configured"
    bridge = cluster.get("model_bridge")
    if model and (not isinstance(bridge, dict) or not bridge.get("image")):
        return "K8s model bridge is not configured"
    if rubrics:
        images = cluster.get("rubric_images")
        if (not isinstance(images, dict) or not images.get("agent")
                or not images.get("verifier") or images["verifier"] not in images.get("guarded", [])):
            return "K8s rubric images are not configured"
        supported = images.get("harnesses", [] if require_advertised_harness else None)
        if (supported is not None or require_advertised_harness) and (
                not isinstance(supported, list) or harness not in supported):
            return f"K8s rubric image does not advertise harness={harness!r}"
    return None
