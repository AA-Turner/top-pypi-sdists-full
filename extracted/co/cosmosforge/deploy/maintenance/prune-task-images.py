#!/usr/bin/env python3
"""Remove aged local task images while holding the worker's image lock."""

import argparse
import fcntl
import json
import re
import subprocess
from collections import Counter, defaultdict
from datetime import datetime, timedelta, timezone
from pathlib import Path

TASK_REPOSITORY = re.compile(r"cf-(?:base|env)-([0-9a-f]{32})")
TASK_TAG = re.compile(r"[0-9a-f]{32}")
DOCKER = ["docker", "--context", "default", "image"]


def publication_repositories(paths):
    repositories = set()
    for path in paths:
        registry = json.loads(path.read_text())["registry"]
        for owner in registry["owners"].values():
            repositories.add(f"{registry['push']}/{owner['prefix'].strip('/')}")
    return repositories


def candidates(repositories, cutoff):
    output = subprocess.check_output(
        [*DOCKER, "ls", "--no-trunc", "--format", "{{json .}}"], text=True, timeout=30
    )
    groups = defaultdict(dict)
    for line in output.splitlines():
        row = json.loads(line)
        repository, tag = row["Repository"], row["Tag"]
        match = TASK_REPOSITORY.fullmatch(repository)
        if match and tag == "v1":
            identity = match[1]
        elif repository in repositories and TASK_TAG.fullmatch(tag):
            identity = tag
        else:
            continue
        created = datetime.strptime(row["CreatedAt"][:25], "%Y-%m-%d %H:%M:%S %z")
        if created < cutoff:
            groups[identity][f"{repository}:{tag}"] = row["ID"]
    return groups


def collect(cache, repositories, apply):
    cutoff = datetime.now(timezone.utc) - timedelta(hours=1)
    groups = candidates(repositories, cutoff)
    counts = Counter(groups=len(groups))
    for identity, references in sorted(groups.items()):
        with (cache / f"{identity}.lock").open("a") as lock:
            try:
                fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError:
                counts["busy_groups"] += 1
                print(f"Busy image group {identity}; skipped {len(references)} tags", flush=True)
                continue
            for ref, image_id in sorted(references.items()):
                inspected = subprocess.run(
                    [*DOCKER, "inspect", "--format", "{{.Id}}", ref],
                    capture_output=True, text=True, timeout=15,
                )
                if inspected.returncode or inspected.stdout.strip() != image_id:
                    counts["unverified_tags"] += 1
                    print(f"Could not revalidate {ref}; skipped", flush=True)
                    continue
                if not apply:
                    counts["eligible_tags"] += 1
                    print(f"Would remove {ref}", flush=True)
                    continue
                result = subprocess.run(
                    [*DOCKER, "rm", "--no-prune", ref], pass_fds=(lock.fileno(),)
                )
                counts["remove_failed" if result.returncode else "removed_tags"] += 1
    print(json.dumps({"mode": "apply" if apply else "dry-run", **counts}), flush=True)
    return bool(counts["remove_failed"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cache", type=Path, required=True, help="Worker image-cache directory")
    parser.add_argument("--registry-config", type=Path, action="append", required=True)
    parser.add_argument("--apply", action="store_true", help="Remove tags instead of listing them")
    args = parser.parse_args()
    raise SystemExit(collect(args.cache, publication_repositories(args.registry_config), args.apply))
