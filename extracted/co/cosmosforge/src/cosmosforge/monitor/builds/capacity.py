"""Observed image demand and current admission limits for the fleet."""
import json
import os
import re
import shutil
from pathlib import Path


def annotate(row, pid, cache):
    image = re.fullmatch(r"cf-base-([0-9a-f]{32}):v1", row.get("image", ""))
    if image and row["phase"] == "Waiting for build slot":
        row["cache_ready"] = (cache / (image[1] + ".json")).is_file()
    try:
        group = Path(f"/proc/{pid}/cgroup").read_text()
    except OSError:
        group = ""
    worker = re.search(r"cosmosforge-worker-([0-9]{4,6})[-.]", group)
    if worker:
        row["worker"] = worker[1]
    if "cosmosforge-sg-warm-" in group:
        row["builder"] = "Singapore"
    elif row.get("slot"):
        row["builder"] = "Local" if row["slot"]["pool"] == "local" else "Remote"


def capacity_sample(rows, now, truncated):
    waiting = [r for r in rows if r["phase"] == "Waiting for build slot"]
    result = {
        "cache_ready": sum(r.get("cache_ready") is True for r in waiting),
        "oldest_wait": max((max(0, int(now - r["phase_at"])) for r in waiting if r.get("phase_at")), default=0),
        "local_slots": sum(bool(r.get("slot")) and r["slot"]["pool"] == "local" for r in rows),
        "sg_slots": sum(bool(r.get("slot")) and r.get("builder") == "Singapore" for r in rows),
    }
    remote_limits = [r["slot"]["limit"] for r in rows if r.get("builder") == "Singapore" and r.get("slot")]
    if remote_limits:
        result["sg_limit"] = max(remote_limits)
    if truncated:
        result["oldest_wait"] = None
    # Only read the two admission settings. Never forward registry configuration.
    try:
        settings = []
        for kind in ("REVIEW", "ROLLOUT"):
            path = Path(os.environ[f"COSMOSFORGE_MONITOR_{kind}_CONFIG"])
            build = json.loads(path.read_text())["build"]
            if build.get("docker_host"):
                return result
            settings.append((build["max_concurrent_builds"], build.get("local_disk_reserve_gib", 0)))
        limit, floor = settings[0]
        if settings[1] != settings[0] or type(limit) is not int or type(floor) is not int:
            return result
        if 1 <= limit <= 32 and floor >= 0:
            free = shutil.disk_usage("/var/lib/docker").free
            allowed = max(0, min(limit, (free // 2**30 - floor) // 3)) if floor else limit
            result.update(local_limit=limit, local_allowed=allowed, docker_free=free,
                          full_capacity_gib=floor + 3 * limit if floor else 0)
    except (KeyError, ValueError, TypeError, OSError, AttributeError):
        pass
    return result
