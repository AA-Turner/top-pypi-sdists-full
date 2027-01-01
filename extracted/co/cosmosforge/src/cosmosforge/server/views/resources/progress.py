"""Small, bounded artifact and Pod observations for live progress."""

import json
import subprocess
import threading
import time

_CACHE = {}
_LOCK = threading.Lock()


def read(path, root):
    try:
        if path.is_symlink() or not path.resolve().is_relative_to(root):
            return None
        with path.open("rb") as stream:
            body = stream.read(65537)
        return json.loads(body) if len(body) <= 65536 else None
    except (OSError, ValueError, RuntimeError):
        return None


def verifier(root):
    config = read(root / "k8s-attempt.json", root)
    if not isinstance(config, dict):
        return None
    key = (config.get("kubeconfig"), config.get("namespace"))
    if not all(isinstance(part, str) and part for part in key):
        return None
    now = time.time()
    with _LOCK:
        cached = _CACHE.get(key)
        if cached and now - cached[0] < 15:
            pods = cached[1]
        else:
            try:
                result = subprocess.run(
                    ["kubectl", "--kubeconfig", key[0], "-n", key[1],
                     "--request-timeout=2s", "get", "pods",
                     "-l", "cosmosforge-role=verifier", "-o", "json"],
                    capture_output=True, timeout=3, check=True)
                pods = json.loads(result.stdout)["items"]
            except (OSError, ValueError, KeyError, subprocess.SubprocessError):
                pods = []
            if len(_CACHE) > 8:
                _CACHE.clear()
            _CACHE[key] = (now, pods)
    for pod in pods:
        if pod.get("metadata", {}).get("labels", {}).get("cosmosforge-attempt") == root.name:
            phase = pod.get("status", {}).get("phase")
            if phase in {"Pending", "Running", "Succeeded", "Failed", "Unknown"}:
                return phase
    return None


def artifacts(root, trial):
    manifest = trial / "artifacts" / "manifest.json"
    entries = read(manifest, root)
    if not isinstance(entries, list) or not entries:
        return None
    ok = sum(isinstance(entry, dict) and entry.get("status") == "ok" for entry in entries)
    out = {"stage": "Verify / finalize",
           "step": f"Artifacts collected: {ok}/{len(entries)} entries; awaiting verifier/result",
           "updated_at": manifest.stat().st_mtime}
    if phase := verifier(root):
        out["step"] = f"Artifacts collected: {ok}/{len(entries)} entries; verifier Pod {phase}"
    return out
