"""Check operator-owned builder health before starting another expensive build."""

import json
import subprocess

from cosmosforge.core.images.policy.recovery import ImageInfrastructureError


def require_capacity(policy):
    command = policy.get("health_command")
    if command is None:
        return
    if not isinstance(command, list) or not command or any(not isinstance(x, str) or not x for x in command):
        raise ValueError("build.health_command must be a nonempty argument list")
    try:
        result = subprocess.run(command, capture_output=True, timeout=15, check=True)
        status = json.loads(result.stdout)
        memory = status["memory_available_bytes"]
        disks = status["disks"]
        if not status["docker_active"]:
            raise ImageInfrastructureError("Remote Docker daemon is unavailable")
        if not disks or memory < policy.get("min_available_memory_mb", 2048) * 1024**2:
            raise ImageInfrastructureError("Remote builder has insufficient available memory")
        floor = policy.get("min_free_disk_gb", 20) * 1024**3
        if any(disk["available_bytes"] < floor for disk in disks.values()):
            raise ImageInfrastructureError("Remote builder has insufficient free disk space")
    except (OSError, subprocess.SubprocessError, ValueError, KeyError, TypeError) as exc:
        raise ImageInfrastructureError(f"Remote builder health check unavailable ({type(exc).__name__})") from exc
