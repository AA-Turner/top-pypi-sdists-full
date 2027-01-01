"""One validated scheduler policy for API admission and both queue backends."""

import json
import os
from collections import Counter
from functools import lru_cache
from pathlib import Path

from cosmosforge import config

DEFAULT_ROLLOUT = {"global": 64, "per_user": 24}


def config_path():
    explicit = os.environ.get("COSMOSFORGE_SCHEDULER_CONFIG")
    if explicit:
        return Path(explicit)
    deployed = config.SERVER_ROOT / "scheduler.json"
    if deployed.exists():
        return deployed
    return Path(__file__).parents[2] / "data" / "scheduler.json"


def _positive(value, name):
    if type(value) is not int or value < 1:
        raise ValueError(f"{name} must be a positive integer")
    return value


@lru_cache(maxsize=8)
def _read(path, modified, size):
    data = json.loads(Path(path).read_text())
    required = {"priority_users", "pools", "users"}
    if not isinstance(data, dict) or not required <= data.keys() <= required | {"rollout", "tbs"}:
        raise ValueError("Scheduler config requires priority_users, pools, and users, with optional rollout")
    # Accept older scheduler files while all TBS jobs use normal Review capacity.
    data.pop("tbs", None)
    rollout = data.setdefault("rollout", DEFAULT_ROLLOUT.copy())
    if not isinstance(rollout, dict) or set(rollout) != {"global", "per_user"}:
        raise ValueError("rollout requires global and per_user")
    if _positive(rollout["per_user"], "rollout.per_user") > _positive(rollout["global"], "rollout.global"):
        raise ValueError("rollout.per_user exceeds global capacity")
    priority = data["priority_users"]
    if (not isinstance(priority, list) or any(not isinstance(x, str) or not x for x in priority)
            or len(priority) != len(set(priority))):
        raise ValueError("priority_users must contain unique nonempty user names")
    if not isinstance(data["pools"], dict) or set(data["pools"]) != {"docker", "k8s"}:
        raise ValueError("Scheduler pools must contain docker and k8s")
    for backend, pool in data["pools"].items():
        if not isinstance(pool, dict) or set(pool) != {"global", "default_user"}:
            raise ValueError(f"{backend} requires global and default_user")
        total = _positive(pool["global"], f"{backend}.global")
        if _positive(pool["default_user"], f"{backend}.default_user") > total:
            raise ValueError(f"{backend}.default_user exceeds global capacity")
    if not isinstance(data["users"], dict):
        raise ValueError("users must map user names to backend limits")
    for user, values in data["users"].items():
        if not user or not isinstance(values, dict) or set(values) - {"docker", "k8s", "rollout"}:
            raise ValueError(f"Invalid user limits for {user}")
        for backend, value in values.items():
            if backend == "rollout":
                if _positive(value, f"{user}.rollout") > rollout["global"]:
                    raise ValueError(f"{user}.rollout exceeds global capacity")
                continue
            if _positive(value, f"{user}.{backend}") > data["pools"][backend]["global"]:
                raise ValueError(f"{user}.{backend} exceeds global capacity")
    return data


def policy(global_limit=None, user_limit=None):
    path = config_path()
    stat = path.stat()
    # Return a private copy so callers cannot mutate the cached configuration.
    data = json.loads(json.dumps(_read(str(path.resolve()), stat.st_mtime_ns, stat.st_size)))
    if global_limit is not None or user_limit is not None:
        # Explicit limits remain available for embedded queues and tests only.
        total = _positive(global_limit, "global_limit")
        ordinary = _positive(user_limit, "user_limit")
        if ordinary > total:
            raise ValueError("user_limit exceeds global_limit")
        data["pools"]["docker"] = {"global": total, "default_user": ordinary}
        for user in data["users"]:
            data["users"][user].pop("docker", None)
        for user in data["priority_users"]:
            data["users"].setdefault(user, {})["docker"] = total
    return data


def user_budget(data, owner, k8s):
    backend = "k8s" if k8s else "docker"
    return data["users"].get(owner, {}).get(backend, data["pools"][backend]["default_user"])


def pools(data):
    return {backend == "k8s": values["global"] for backend, values in data["pools"].items()}


def worker_count():
    return sum(pool["global"] for pool in policy()["pools"].values())


def task_settings(settings, task_id):
    """Resolve a submission's per-task routing before queue capacity is counted."""
    resolved = {key: value for key, value in settings.items() if key != "task_backends"}
    plan = settings.get("task_backends", {}).get(task_id)
    if plan:
        resolved.update(plan, requested_backend="k8s", k8s=plan["backend"] == "k8s")
    return resolved


def available_pools(data, usage, owners, last_owner, budgets):
    """Yield each owner in dispatch order and the pools with a free slot."""
    total, by_owner = Counter(), {}
    for row in usage:
        pool = row["k8s"]
        total[pool] += row["n"]
        by_owner[row["owner"], pool] = row["n"]
    priority = set(data["priority_users"])
    groups = [[], [], [], []]
    for owner in owners:
        groups[2 * (owner not in priority) + (owner <= last_owner)].append(owner)
    ordered = [owner for group in groups for owner in group]
    open_pools = [pool for pool, budget in budgets.items() if total[pool] < budget]
    for owner in ordered:
        yield owner, [pool for pool in open_pools if
                      by_owner.get((owner, pool), 0) < user_budget(data, owner, pool)]


def rollout_slots(policy, usage):
    by_owner = Counter()
    for row in usage:
        by_owner[row["owner"]] += row["rollout_n"]
    return policy["rollout"]["global"] - sum(by_owner.values()), by_owner


def rollout_budget(data, owner):
    return data["users"].get(owner, {}).get("rollout", data["rollout"]["per_user"])
