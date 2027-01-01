"""Preserve evidence before retrying cleanup of abandoned attempts."""

import json
import subprocess


def preserve(root):
    """Return false on an unconfirmed copy; never delete the only copy of logs."""
    from cosmosforge.server.execution.worker_runtime import _attempt_containers
    from cosmosforge.core.k8s.cluster import kubectl, selector

    destination = root / "recovered-artifacts"
    destination.mkdir(parents=True, exist_ok=True)
    try:
        marker = root / "k8s-attempt.json"
        if marker.is_file():
            args = kubectl(json.loads(marker.read_text())) + ["--request-timeout=10s"]
            pods = json.loads(subprocess.check_output(
                args + ["get", "pods", "-l", selector(root.name), "-o", "json"],
                timeout=15))["items"]
            for pod in pods:
                name = pod["metadata"]["name"]
                (destination / f"{name}.json").write_text(json.dumps(pod, indent=2))
                if pod["status"].get("phase") == "Running":
                    archive = destination / f"{name}.logs.tar"
                    temporary = archive.with_suffix(".partial")
                    with temporary.open("wb") as stream:
                        subprocess.run(args + ["exec", name, "-c", "task", "--",
                                               "tar", "-C", "/logs", "-cf", "-", "."],
                                       stdout=stream, stderr=subprocess.PIPE, timeout=90, check=True)
                    temporary.replace(archive)
            return True
        containers = _attempt_containers(root)
        if containers is None:
            return False
        for container in containers:
            target = destination / container
            target.mkdir(exist_ok=True)
            subprocess.run(["docker", "cp", f"{container}:/logs", str(target)],
                           capture_output=True, timeout=90, check=True)
        return True
    except (OSError, ValueError, KeyError, subprocess.SubprocessError):
        return False
