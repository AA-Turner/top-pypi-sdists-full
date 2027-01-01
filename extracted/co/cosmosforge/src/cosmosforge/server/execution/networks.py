"""Owned Docker networks with bounded subnets and attempt-scoped cleanup."""

import ipaddress
import json
import os
import subprocess
import uuid
from contextlib import contextmanager
from pathlib import Path


def _docker(*args):
    return subprocess.run(["docker", *args], capture_output=True, text=True,
                          timeout=30, check=False)


def _networks():
    listed = _docker("network", "ls", "-q")
    if listed.returncode:
        return None
    if not listed.stdout.strip():
        return []
    result = _docker("network", "inspect", *listed.stdout.split())
    return None if result.returncode else json.loads(result.stdout)


def _project_names(trial_log):
    trial = trial_log.parent.name.lower()
    return trial + "__env", trial + "__verifier__trial"


def cleanup(root: Path) -> bool:
    """Remove only empty networks belonging to a stopped attempt."""
    try:
        return _cleanup(root)
    except (OSError, subprocess.TimeoutExpired, json.JSONDecodeError):
        return False


def _cleanup(root: Path) -> bool:
    projects = {name for path in root.rglob("trial.log") for name in _project_names(path)}
    nets = _networks()
    if nets is None:
        return False
    success = True
    for net in nets:
        labels = net.get("Labels") or {}
        owned = labels.get("com.cosmosforge.attempt-root") == str(root.resolve())
        legacy = labels.get("com.docker.compose.project") in projects
        if not (owned or legacy):
            continue
        if net.get("Containers"):
            success = False
            continue
        removed = _docker("network", "rm", net["Id"])
        if removed.returncode:
            # Another cancellation/reconciliation thread may have removed it.
            check = _docker("network", "inspect", net["Id"])
            success &= check.returncode != 0 and "not found" in check.stderr.lower()
    return success


@contextmanager
def attempt_network(root: Path):
    """Reserve one isolated /24 per task; reuse it for sequential trials."""
    pool = ipaddress.ip_network(os.environ.get("COSMOSFORGE_NETWORK_POOL", "10.240.0.0/16"))
    if pool.version != 4 or pool.prefixlen > 24:
        raise ValueError("COSMOSFORGE_NETWORK_POOL must be an IPv4 pool of /24 or larger")
    name = "cf-" + uuid.uuid4().hex[:20]
    # Docker atomically rejects overlaps, including concurrent reservations.
    subnets = list(pool.subnets(new_prefix=24))
    offset = int(uuid.uuid4()) % len(subnets)
    for subnet in subnets[offset:] + subnets[:offset]:
        result = _docker("network", "create", "--driver", "bridge", "--subnet", str(subnet),
                         "--opt", "com.docker.network.driver.mtu=1400",
                         "--label", "com.cosmosforge.attempt-root=" + str(root.resolve()), name)
        if result.returncode == 0:
            break
        if "overlap" not in result.stderr.lower():
            raise RuntimeError("Docker network allocation failed: " + result.stderr[-1000:])
    else:
        raise RuntimeError("CosmosForge network pool exhausted")
    previous = os.environ.get("COSMOSFORGE_ATTEMPT_NETWORK")
    os.environ["COSMOSFORGE_ATTEMPT_NETWORK"] = name
    try:
        yield
    finally:
        if previous is None:
            os.environ.pop("COSMOSFORGE_ATTEMPT_NETWORK", None)
        else:
            os.environ["COSMOSFORGE_ATTEMPT_NETWORK"] = previous
        cleanup(root)


def recover_networks() -> int:
    """Recover historical attempt networks before accepting new work."""
    from cosmosforge import config
    from cosmosforge.server.execution.worker_runtime import _attempt_process_groups, _attempt_containers

    if not (nets := _networks()):
        return 0
    projects = {n.get("Labels", {}).get("com.docker.compose.project")
                for n in nets if n.get("Labels") and not n.get("Containers")}
    candidates = set()
    for net in nets:
        owned = (net.get("Labels") or {}).get("com.cosmosforge.attempt-root")
        if owned and not net.get("Containers"):
            root = Path(owned)
            if root.is_relative_to(config.RUNS_DIR):
                candidates.add(root)
    if projects:
        for trial in config.RUNS_DIR.glob("*/harbor/*/*/**/trial.log"):
            if projects.intersection(_project_names(trial)):
                relative = trial.relative_to(config.RUNS_DIR)
                candidates.add(config.RUNS_DIR.joinpath(*relative.parts[:4]))
    recovered = 0
    for root in candidates:
        if _attempt_process_groups(root, root.name) or _attempt_containers(root) != []:
            continue
        if cleanup(root):
            recovered += 1
    return recovered
