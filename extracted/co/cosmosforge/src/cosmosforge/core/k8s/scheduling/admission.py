"""Serialize Pod admission and reserve CPU for waiting verifier Pods."""

import asyncio
import fcntl
import json
import logging
import time
import random
from contextlib import asynccontextmanager, contextmanager
from decimal import Decimal
from pathlib import Path


from cosmosforge.core.k8s.scheduling.transport import KubernetesTransportError

API_OUTAGE_LIMIT_SEC = 600
_LOG = logging.getLogger(__name__)


class AdmissionWait(RuntimeError):
    pass


def _cpu(value):
    value = str(value)
    units = {"m": 1, "u": Decimal(".001"), "n": Decimal(".000001")}
    return (Decimal(value[:-1]) * units[value[-1]] if value[-1] in units
            else Decimal(value) * 1000)


def requested_cpu(spec):
    def cpu(container):
        return _cpu(container.get("resources", {}).get("requests", {}).get("cpu", "0"))

    sidecars = peak = 0
    for container in spec.get("initContainers", []):
        peak = max(peak, sidecars + cpu(container))
        if container.get("restartPolicy") == "Always":
            sidecars += cpu(container)
    regular = sum(cpu(c) for c in spec.get("containers", [])) + sidecars
    pod = spec.get("resources", {}).get("requests", {}).get("cpu")
    return (_cpu(pod) if pod is not None else max(regular, peak)) + _cpu(
        spec.get("overhead", {}).get("cpu", "0"))


BASELINE_CPU = "cosmosforge.io/admission-cpu-millis"


def admission_cpu(pod):
    actual = requested_cpu(pod["spec"])
    baseline = pod.get("metadata", {}).get("annotations", {}).get(BASELINE_CPU, "")
    if baseline.isascii() and baseline.isdigit() and len(baseline) <= 12:
        return max(actual, int(baseline))
    return actual


def apply_agent_requests(pod, selected):
    """Apply after the existing review policy, preserving its admission charge."""
    spec = pod["spec"]
    containers = spec["containers"]
    if selected is None or [c["name"] for c in containers] != ["task", "model-bridge"]:
        return
    metadata = pod["metadata"]
    metadata["labels"]["cosmosforge-agent-request"] = "reduced" if selected else "control"
    if not selected:
        return
    from math import ceil

    metadata.setdefault("annotations", {})[BASELINE_CPU] = str(ceil(requested_cpu(spec)))
    for container in containers:
        resources = container["resources"]
        request, limit = resources["requests"], resources["limits"]
        if container["name"] == "task":
            cpu = max(500, ceil(_cpu(limit["cpu"]) / 2))
            memory = max(1024, (int(limit["memory"].removesuffix("Mi")) + 3) // 4)
        else:
            cpu, memory = 100, 256
        # Requests and limits may refer to the same dict.
        updated = request.copy()
        if _cpu(request["cpu"]) > cpu:
            updated["cpu"] = f"{cpu}m"
        if int(request["memory"].removesuffix("Mi")) > memory:
            updated["memory"] = f"{memory}Mi"
        resources["requests"] = updated


def admission_block(pods, incoming, role, budget, reserve, waiting=False):
    active = [pod for pod in pods if pod.get("status", {}).get("phase")
              not in {"Succeeded", "Failed"}]
    def verifier(pod):
        return pod.get("metadata", {}).get("labels", {}).get("cosmosforge-role") == "verifier"

    if role == "agent" and (waiting or any(
        verifier(p) and not p["spec"].get("nodeName")
        and p.get("status", {}).get("phase") != "Running"
        and not p.get("metadata", {}).get("deletionTimestamp") for p in active
    )):
        return "a verifier is waiting for Kubernetes"
    used = sum(admission_cpu(p) for p in active)
    if used + incoming > budget:
        return "the configured Kubernetes CPU budget is full"
    agent_cpu = sum(admission_cpu(p) for p in active if not verifier(p))
    if role == "agent" and agent_cpu + incoming > budget - reserve:
        return "CPU is reserved for verifiers"
    return None


@asynccontextmanager
async def _lock(path):
    with path.open("a") as handle:
        while True:
            try:
                fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
                break
            except BlockingIOError:
                await asyncio.sleep(random.uniform(.05, .15))
        yield


@contextmanager
def _verifier_waiter(directory, pod_name, role):
    if role != "verifier":
        yield
        return
    path = directory / f"{pod_name}.waiting"
    with path.open("a") as handle:
        fcntl.flock(handle, fcntl.LOCK_EX)
        try:
            yield
        finally:
            path.unlink(missing_ok=True)


def _has_waiter(directory):
    for path in directory.glob("*.waiting"):
        try:
            with path.open("r") as handle:
                try:
                    fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
                except BlockingIOError:
                    return True
        except FileNotFoundError:
            continue
    return False


async def create_pod(call, manifest, role, policy, on_wait, *, wait_for_agent=False):
    if not policy:
        await call(["create", "-f", "-"], data=json.dumps(manifest).encode())
        return
    directory = Path(policy["directory"])
    directory.mkdir(parents=True, exist_ok=True)
    pod = manifest["metadata"]["name"]
    outage_since = None
    with _verifier_waiter(directory, pod, role):
        while True:
            transport_wait = False
            async with _lock(directory / "admission.lock"):
                if role == "agent" and _has_waiter(directory):
                    reason = "a verifier is waiting for Kubernetes"
                else:
                    try:
                        _, out, _ = await call(["get", "pods", "-o", "json"], timeout=10)
                    except (KubernetesTransportError, TimeoutError):
                        if outage_since is None:
                            outage_since = time.monotonic()
                        if time.monotonic() - outage_since >= API_OUTAGE_LIMIT_SEC:
                            raise
                        transport_wait = True
                        reason = "Kubernetes admission API temporarily unavailable"
                        _LOG.warning("%s; preserving %s and retrying", reason, role)
                    else:
                        outage_since = None
                        reason = admission_block(
                            json.loads(out)["items"], admission_cpu(manifest), role,
                            policy["cpu_millis"], policy["verifier_reserve_millis"],
                        )
                if transport_wait:
                    pass  # Release the admission lock before waiting for the API.
                elif reason is None:
                    try:
                        await call(["create", "-f", "-"], data=json.dumps(manifest).encode())
                        return
                    except RuntimeError as exc:
                        if ((role != "verifier" and not wait_for_agent) or "(Forbidden)" not in str(exc)
                                or "exceeded quota:" not in str(exc)):
                            raise
                        on_wait("quota")
                elif role == "agent" and not wait_for_agent:
                    raise AdmissionWait(reason)
                else:
                    on_wait("reserved")
            await asyncio.sleep(random.uniform(2, 4))
