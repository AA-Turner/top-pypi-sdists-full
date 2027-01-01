"""Server-owned cluster configuration and attempt-scoped cleanup."""

import json
import os
import re
import subprocess
from pathlib import Path
from uuid import UUID

from cosmosforge import config as paths
from cosmosforge.core.k8s.isolation.model_egress import CONFIG_KEY
from cosmosforge.core.k8s.offline import CONFIG_KEY as OFFLINE_COMPOSE_KEY


MAX_REVIEW_SLOTS = 280


def validate_review_limit(limit: int) -> None:
    if type(limit) is not int or not 1 <= limit <= MAX_REVIEW_SLOTS:
        raise ValueError(f"max_concurrent_reviews must be an integer from 1 to {MAX_REVIEW_SLOTS}")


def settings() -> dict:
    path = Path(os.environ.get("COSMOSFORGE_K8S_CONFIG", paths.SERVER_ROOT / "k8s.json"))
    return _load_settings(path)


def review_settings() -> dict:
    path = os.environ.get("COSMOSFORGE_K8S_REVIEW_CONFIG")
    return _load_settings(Path(path)) if path else settings()


def _load_settings(path: Path) -> dict:
    if not path.is_file():
        raise ValueError("K8s is not configured on this server")
    config = json.loads(path.read_text())
    if not isinstance(config, dict) or not Path(config["kubeconfig"]).is_file() or not config["namespace"]:
        raise ValueError("K8s review requires a kubeconfig and namespace")
    validate_review_limit(config.get("max_concurrent_reviews", 1))
    if CONFIG_KEY in config and (
        not isinstance(config[CONFIG_KEY], str) or not config[CONFIG_KEY].strip()
    ):
        raise ValueError(f"{CONFIG_KEY} must name an operator-owned Kubernetes image")
    if OFFLINE_COMPOSE_KEY in config and type(config[OFFLINE_COMPOSE_KEY]) is not bool:
        raise ValueError(f"{OFFLINE_COMPOSE_KEY} must be a boolean")
    return config


def cluster_scope(config, root: Path, *, review_kind: str | None = None) -> dict:
    cluster = {key: config[key] for key in ("kubeconfig", "namespace")}
    for key in ("public_proxy", "cpu_memory_ratio", "name", "offline_service_pods"):
        if key in config:
            cluster[key] = config[key]
    percent = config.get("agent_request_percent", 0)
    if type(percent) is not int or not 0 <= percent <= 100:
        raise ValueError("agent_request_percent must be an integer from 0 to 100")
    if percent and review_kind != "tbs-analyze":
        try:
            bucket = UUID(root.name).int % 100
        except ValueError:
            pass  # Only scheduler attempts participate.
        else:
            cluster["agent_request_reduced"] = bucket < percent
    if review_kind:
        percent = config.get("review_request_canary_percent", 0)
        if type(percent) is not int or not 0 <= percent <= 100:
            raise ValueError("review_request_canary_percent must be an integer from 0 to 100")
        if percent:
            try:
                bucket = UUID(root.name).int % 100
            except ValueError:
                # Standalone invocations do not have a scheduler-assigned attempt UUID.
                pass
            else:
                cluster["review_request_canary"] = {
                    "kind": review_kind, "selected": bucket < percent,
                }
                if config.get("review_request_standard_tier") is True:
                    cluster["review_request_canary"]["standard_tier"] = True
    root.mkdir(parents=True, exist_ok=True)
    temporary = root / "k8s-attempt.tmp"
    temporary.write_text(json.dumps(cluster))
    temporary.replace(root / "k8s-attempt.json")
    return cluster


def rollout_admission(config):
    policy = config.get("rollout_cpu_admission")
    if policy is None:
        return None
    if not isinstance(policy, dict):
        raise ValueError("rollout CPU admission must be an object")
    budget = policy.get("cpu_millis")
    reserve = policy.get("verifier_reserve_millis")
    if (type(budget) is not int or type(reserve) is not int or not 0 < reserve < budget):
        raise ValueError("rollout CPU admission requires 0 < verifier reserve < CPU budget")
    # All worker generations on this host share the same gate.
    return {**policy, "directory": str(paths.SERVER_ROOT / "k8s-admission")}


def task_images(config, owner, task_id, task_dir=None, output=None, harness=None):
    images = config.get("images", {}).get(owner, {}).get(task_id)
    if images:
        return images
    if config.get("build") and task_dir is not None and owner in config.get("registry", {}).get("owners", {}):
        from cosmosforge.core.images.tasks import prepare
        return prepare(config, owner, task_dir, output / "build", harness=harness)
    detail = config.get("unavailable", {}).get(owner, {}).get(task_id)
    raise ValueError(detail or "Task images are not registered for K8s")


def kubectl(config) -> list[str]:
    return ["kubectl", "--kubeconfig", config["kubeconfig"], "-n", config["namespace"]]


def selector(attempt: str) -> str:
    if not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9-]{0,62}", attempt):
        raise ValueError("Invalid K8s attempt identifier")
    return f"cosmosforge-attempt={attempt}"


def attempt_resources(root: Path, *, delete: bool = False) -> bool | None:
    """Return whether owned Pods remain, or None if ownership cannot be checked."""
    marker = root / "k8s-attempt.json"
    if not marker.is_file():
        return False
    try:
        config = json.loads(marker.read_text())
        args = kubectl(config) + ["--request-timeout=10s"]
        owner = selector(root.name)
        def list_pods():
            result = subprocess.run([*args, "get", "pods", "-l", owner, "-o", "json"],
                                    capture_output=True, check=True, timeout=15)
            return json.loads(result.stdout)["items"]
        pods = list_pods()
        if delete and pods:
            names = [pod["metadata"]["name"] for pod in pods]
            subprocess.run([*args, "delete", "pods", *names, "--ignore-not-found", "--wait=false"],
                           capture_output=True, check=True, timeout=15)
            pods = list_pods()
        return bool(pods)
    except (OSError, ValueError, KeyError, subprocess.SubprocessError):
        return None
