"""Bounded live log tails from attempt-owned containers; never command environments."""

import json
import re
import subprocess
import threading
import time
from collections import defaultdict
from concurrent.futures import Future

from .progress import read

_CACHE = {}
_LOCK = threading.Lock()
FILES = {
    "/logs/verifier/test-stdout.txt": "Verifier",
    "/logs/verifier/test-stderr.txt": "Verifier",
    "/logs/agent/oracle.txt": "Oracle",
    "/logs/agent/codex.txt": "Agent",
    "/logs/agent/claude-code.txt": "Agent",
    "/logs/agent/pi.txt": "Agent",
}
SCRIPT = """
for f in /logs/verifier/test-stdout.txt /logs/verifier/test-stderr.txt /logs/agent/oracle.txt /logs/agent/codex.txt /logs/agent/claude-code.txt /logs/agent/pi.txt; do
  if [ -f "$f" ] && [ ! -L "$f" ]; then
    printf '\\nCFLOG %s ' "$f"
    stat -c '%Y %s' "$f" 2>/dev/null || continue
    tail -c 4096 "$f" 2>/dev/null
  fi
done
"""


def clean(lines):
    result = []
    for line in lines:
        line = re.sub(r"\x1b\[[0-?]*[ -/]*[@-~]", "", line)
        line = "".join(c for c in line if c.isprintable() or c == "\t")
        if not line.strip():
            continue
        if re.search(r"(?i)(authorization|api[_-]?key|password|token|secret|credential)\s*[:=]", line):
            line = "[credential-bearing log line omitted]"
        line = re.sub(r"https?://[^/\s@]+@", "https://[redacted]@", line)
        line = re.sub(r"\b(?:sk|llmg)-[A-Za-z0-9_-]{12,}", "[redacted]", line)
        result.append(line[-260:])
    return result[-3:]


def parse(body):
    entries = []
    for chunk in body.split("\nCFLOG ")[1:]:
        header, _, text = chunk.partition("\n")
        fields = header.split()
        if len(fields) != 3 or fields[0] not in FILES:
            continue
        try:
            stamp, size = int(fields[1]), int(fields[2])
        except ValueError:
            continue
        if size:
            entries.append({"stage": FILES[fields[0]], "step": fields[0],
                            "log_source": fields[0], "log_lines": clean(text.splitlines()),
                            "updated_at": stamp, "log_bytes": size})
    return max(entries, key=lambda x: (x["stage"] == "Verifier", x["updated_at"])) if entries else None


def run(args, timeout=3):
    return subprocess.check_output(args, timeout=timeout, stderr=subprocess.DEVNULL).decode(errors="replace")


class ContainerInventory:
    """Discover containers once per backend in a results request."""

    def __init__(self):
        self._listings = {}
        self._lock = threading.Lock()

    def _once(self, key, load):
        with self._lock:
            listing = self._listings.get(key)
            if listing is None:
                listing = self._listings[key] = Future()
                first = True
            else:
                first = False
        if first:
            try:
                listing.set_result(load())
            except Exception as exc:
                listing.set_exception(exc)
        return listing.result()

    def pods(self, base, attempt):
        def load():
            attempts = defaultdict(list)
            body = run([*base, "get", "pods", "-l", "cosmosforge-attempt", "-o", "json"])
            for pod in json.loads(body)["items"]:
                metadata = pod["metadata"]
                labels = metadata.get("labels", {})
                if pod.get("status", {}).get("phase") == "Running":
                    attempts[labels.get("cosmosforge-attempt")].append(
                        (labels.get("cosmosforge-role") != "verifier", metadata["name"]))
            return attempts

        return self._once(tuple(base), load).get(attempt, ())

    def docker(self):
        def load():
            body = run(["docker", "ps", "--format", "{{json .}}"])
            return [json.loads(line) for line in body.splitlines()]

        return self._once(("docker",), load)


def sample(root, inventory):
    key = str(root)
    with _LOCK:
        old = _CACHE.get(key)
        if old and time.monotonic() - old[0] < 10:
            return old[1]
    result = None
    try:
        config = read(root / "k8s-attempt.json", root)
        if isinstance(config, dict):
            base = ["kubectl", "--kubeconfig", config["kubeconfig"], "-n", config["namespace"],
                    "--request-timeout=2s"]
            pods = sorted(inventory.pods(base, root.name), key=lambda pod: pod[0])
            commands = [[*base, "exec", name, "-c", "task", "--", "sh", "-c", SCRIPT]
                        for _, name in pods[:2]]
        else:
            commands = []
            # Labels include the attempt-specific Compose config file paths.
            for container in inventory.docker():
                labels = container.get("Labels", "")
                if str(root) + "/" in labels:
                    commands.append(["docker", "exec", container["ID"], "sh", "-c", SCRIPT])
            commands = commands[:2]
        for command in commands:
            found = parse(run(command))
            if found and (result is None or found["stage"] == "Verifier"
                          or found["updated_at"] > result["updated_at"]):
                result = found
            if result and result["stage"] == "Verifier":
                break
    except (OSError, ValueError, KeyError, subprocess.SubprocessError):
        pass
    with _LOCK:
        if len(_CACHE) > 256:
            _CACHE.clear()
        _CACHE[key] = (time.monotonic(), result)
    return result
