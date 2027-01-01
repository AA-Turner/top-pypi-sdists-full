"""Last agent output event for active Harbor runs."""

from __future__ import annotations

import subprocess
from datetime import datetime, timezone
from pathlib import Path

from cosmosforge.server import store


def last_active_at(run_id: str, tasks: list[dict]) -> str | None:
    roots = [root.resolve() for task in tasks if task.get("attempt_id")
             and (root := store.harbor_dir(run_id, task["task_id"], task["attempt_id"])).is_dir()]
    if not roots:
        return None

    # Agent logs are mounted in the container until Harbor downloads them at trial end.
    timestamps = [path.stat().st_mtime for root in roots
                  for filename in ("codex.txt", "claude-code.txt", "pi.txt")
                  for path in root.rglob(f"agent/{filename}") if path.is_file()]
    try:
        containers = subprocess.run(
            ["docker", "ps", "--format",
             '{{.Names}}\t{{.Label "com.docker.compose.project.config_files"}}'],
            capture_output=True, text=True, timeout=5, check=False)
    except (OSError, subprocess.TimeoutExpired):
        containers = None
    if containers is not None and containers.returncode == 0:
        for line in containers.stdout.splitlines():
            name, _, compose_files = line.partition("\t")
            if not any(any(Path(value).is_relative_to(root) for root in roots)
                       for value in compose_files.split(",") if value.startswith("/")):
                continue
            try:
                stat = subprocess.run(
                    ["docker", "exec", name, "stat", "-c", "%Y",
                     "/logs/agent/codex.txt", "/logs/agent/claude-code.txt", "/logs/agent/pi.txt"],
                    capture_output=True, text=True, timeout=3, check=False)
                for value in stat.stdout.splitlines():
                    timestamps.append(float(value.strip()))
            except (OSError, ValueError, subprocess.TimeoutExpired):
                continue
    return (datetime.fromtimestamp(max(timestamps), timezone.utc).isoformat()
            if timestamps else None)
