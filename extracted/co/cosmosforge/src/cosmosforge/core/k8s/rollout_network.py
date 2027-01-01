"""Select a backend that can honor the submitted task network policy."""

from harbor.models.task.config import NetworkMode

from cosmosforge.core.k8s.isolation.model_egress import eligible


def network_fallback_reason(task, *, public_proxy=None, review=False, offline_model_egress=False, override_no_network=False):
    mode = task.environment.resolve_baseline().network_mode
    if not review and override_no_network and public_proxy and override_eligible(task):
        return None
    if not review and offline_model_egress and eligible(task):
        return None
    if public_proxy and (mode == NetworkMode.PUBLIC or (review and mode == NetworkMode.NO_NETWORK)):
        return None
    if mode == NetworkMode.PUBLIC:
        return (
            "Kubernetes task Pods have restricted egress; public task network "
            "access requires Docker"
        )
    if public_proxy and mode == NetworkMode.NO_NETWORK:
        return "Kubernetes offline rollout agents cannot reach the local model bridge"
    return (
        f"Kubernetes cannot enforce the task agent {mode.value!r} network policy; "
        "Docker is required"
    )


OVERRIDE_KEY = "rollout_override_no_network"


def override_eligible(task):
    from harbor.models.task.verifier_mode import resolve_task_verifier_mode
    # A shared verifier cannot switch back to offline without a Pod firewall.
    return (not task.steps
            and task.environment.network_mode in (NetworkMode.NO_NETWORK, NetworkMode.PUBLIC)
            and (task.environment.network_mode == NetworkMode.NO_NETWORK
                 or task.agent.network_mode == NetworkMode.NO_NETWORK)
            and task.agent.network_mode in (None, NetworkMode.NO_NETWORK, NetworkMode.PUBLIC)
            and str(resolve_task_verifier_mode(task).value) == "separate")


def override_transform(data):
    """Only mutate an execution copy; preserve the verifier's inherited baseline."""
    from harbor.models.task.config import TaskConfig
    from harbor.models.task.verifier_mode import resolve_effective_verifier_env_config
    task = TaskConfig.model_validate(data)
    if not override_eligible(task):
        return False
    verifier = resolve_effective_verifier_env_config(task, None)
    if verifier is not None:
        data.setdefault("verifier", {}).setdefault("environment", {}).setdefault(
            "network_mode", verifier.network_mode.value)
    for section in ("environment", "agent"):
        policy = data.get(section, {})
        if policy.get("network_mode") == "no-network":
            policy["network_mode"] = "public"
            policy.pop("allowed_hosts", None)
    return True
