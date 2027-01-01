#!/usr/bin/env python3
"""Maintain the dedicated Singapore Docker engine and read its status."""

import datetime as dt
import json
import os
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

STATE = Path("/var/lib/cosmosforge-builder/cleanup.json")
TASK_IMAGE = re.compile(r"cf-(base|env)-([0-9a-f]{32})")
PUSH_ALIAS = re.compile(r"[^/]+/cosmosforge/cf-review-[^/]+")


def docker(*args, timeout=15):
    return subprocess.check_output(["docker", "--context", "default", *args],
                                   text=True, timeout=timeout)


def rows(*args):
    return [json.loads(line) for line in docker(*args, "--format", "{{json .}}").splitlines()]


def cleanup():
    state = {"last_started": time.time(), "removed_tags": 0, "ok": False}
    try:
        if not os.path.ismount("/mnt/hot") or docker("info", "--format", "{{.DockerRootDir}}").strip() != "/mnt/hot/cosmosforge-docker":
            raise RuntimeError("Unexpected Singapore Docker storage")
        images = rows("image", "ls", "--no-trunc")
        cutoff = dt.datetime.now(dt.timezone.utc) - dt.timedelta(hours=2)
        published = {(row["ID"], row["Tag"]): row["Repository"] for row in images
                     if PUSH_ALIAS.fullmatch(row["Repository"])}
        completed = {row["Repository"].removeprefix("cf-env-") for row in images
                     if row["Repository"].startswith("cf-env-") and row["Tag"] == "v1"}
        # Cached builds retain the original image creation time. A freshly
        # tagged base can therefore look old while its overlay is still building.
        # Only collect bases with a completed overlay, before collecting any
        # overlays: removing an overlay can allow a worker to rebuild its base.
        for row in sorted(images, key=lambda row: not row["Repository"].startswith("cf-base-")):
            repo, tag = row["Repository"], row["Tag"]
            match = TASK_IMAGE.fullmatch(repo)
            if not match or tag != "v1" or dt.datetime.strptime(row["CreatedAt"][:25], "%Y-%m-%d %H:%M:%S %z") >= cutoff:
                continue
            identity = match[2]
            if match[1] == "base" and identity not in completed:
                continue
            alias = published.get((row["ID"], identity))
            # A finished image without a publication alias may be waiting to push.
            if match[1] == "env" and not alias:
                continue
            refs = [f"{repo}:{tag}"]
            if alias:
                refs.append(f"{alias}:{identity}")
            for ref in refs:
                try:
                    docker("image", "rm", ref)
                except subprocess.CalledProcessError:
                    state["skipped_tags"] = state.get("skipped_tags", 0) + 1
                    continue
                state["removed_tags"] += 1
        result = docker("buildx", "prune", "--builder", "default", "--all", "--filter",
                        "until=1h", "--force", timeout=240)
        state["cache_reclaimed"] = next((line.split(":", 1)[1].strip()
                                         for line in result.splitlines() if line.startswith("Total:")), None)
        state["ok"] = True
    finally:
        state["last_finished"] = time.time()
        temp = STATE.with_suffix(".tmp")
        temp.write_text(json.dumps(state))
        temp.replace(STATE)
        print(json.dumps(state), flush=True)


def cpu():
    with open("/proc/stat") as stream:
        ticks = [int(value) for value in stream.readline().split()[1:9]]
    return sum(ticks), ticks[3] + ticks[4]


def status():
    total, idle = cpu()
    time.sleep(0.25)
    new_total, new_idle = cpu()
    with open("/proc/meminfo") as stream:
        memory = {parts[0]: int(parts[1]) for line in stream if len(parts := line.split()) > 1}
    disks = {}
    for path in ("/", "/mnt/hot"):
        if path == "/mnt/hot" and not os.path.ismount(path):
            continue
        usage = shutil.disk_usage(path)
        disks[path] = {"available_bytes": usage.free,
                       "used_percent": 100 * usage.used / (usage.used + usage.free)}
    data = {
        "cpu_percent": 100 * (1 - (new_idle - idle) / max(1, new_total - total)),
        "memory_percent": 100 * (1 - memory["MemAvailable:"] / memory["MemTotal:"]),
        "memory_available_bytes": memory["MemAvailable:"] * 1024,
        "memory_total_bytes": memory["MemTotal:"] * 1024,
        "disks": disks,
        "docker_active": subprocess.run(["systemctl", "is-active", "--quiet", "docker"], timeout=3).returncode == 0,
        "cleanup_active": subprocess.run(["systemctl", "is-active", "--quiet", "cosmosforge-builder-gc.timer"], timeout=3).returncode == 0,
        "cleanup": json.loads(STATE.read_text()) if STATE.is_file() else None,
    }
    print(json.dumps(data))


if __name__ == "__main__":
    {"cleanup": cleanup, "status": status}[sys.argv[1]]()
