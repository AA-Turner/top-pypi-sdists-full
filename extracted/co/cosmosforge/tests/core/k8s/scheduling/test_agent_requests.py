import asyncio
import json
from uuid import UUID

import pytest

from cosmosforge.core.k8s.cluster import cluster_scope
from cosmosforge.core.k8s.scheduling import admission as gate


@pytest.mark.parametrize("kind", [None, "review", "trace-audit"])
def test_half_attempts(tmp_path, kind):
    config = dict(kubeconfig="/test", namespace="test", agent_request_percent=50)
    for i in range(100):
        root = tmp_path / str(UUID(int=i))
        scope = cluster_scope(config, root, review_kind=kind)
        assert scope["agent_request_reduced"] is (i < 50)
        assert json.loads((root / "k8s-attempt.json").read_text()) == scope
    assert "agent_request_reduced" not in cluster_scope(config, tmp_path)
    assert "agent_request_reduced" not in cluster_scope(config, root, review_kind="tbs-analyze")
    config["agent_request_percent"] = 0
    assert "agent_request_reduced" not in cluster_scope(config, root)
    config["agent_request_percent"] = True
    with pytest.raises(ValueError):
        cluster_scope(config, root)


def manifest(cpu="4", memory="8192Mi"):
    def container(name, cpu, memory):
        values = {"cpu": cpu, "memory": memory, "ephemeral-storage": "128Mi"}
        return dict(name=name, resources=dict(requests=values, limits=values))
    return dict(metadata=dict(name="example", labels={}), spec=dict(containers=[
        container("task", cpu, memory), container("model-bridge", "250m", "1024Mi")]))


@pytest.mark.parametrize("cpu,memory,target,ram", [
    ("4", "8192Mi", "2000m", "2048Mi"), ("2", "4096Mi", "1000m", "1024Mi"),
    ("1", "4096Mi", "500m", "1024Mi"), ("250m", "512Mi", "250m", "512Mi")])
def test_limits_and_charge(cpu, memory, target, ram):
    pod = manifest(cpu, memory)
    baseline = gate.admission_cpu(pod)
    gate.apply_agent_requests(pod, True)
    task, proxy = [c["resources"] for c in pod["spec"]["containers"]]
    assert task["requests"] == dict(task["limits"], cpu=target, memory=ram)
    assert proxy["requests"] == dict(proxy["limits"], cpu="100m", memory="256Mi")
    assert task["limits"] == {"cpu": cpu, "memory": memory, "ephemeral-storage": "128Mi"}
    assert proxy["limits"]["memory"] == "1024Mi" and proxy["limits"]["cpu"] == "250m"
    assert gate.admission_cpu(pod) == baseline


def test_existing_review_baseline_and_exclusions():
    pod = manifest()
    task = pod["spec"]["containers"][0]["resources"]
    task["requests"] = dict(task["limits"], cpu="2", memory="4096Mi")
    gate.apply_agent_requests(pod, False)
    assert gate.requested_cpu(pod["spec"]) == 2250
    gate.apply_agent_requests(pod, True)
    assert gate.admission_cpu(pod) == 2250
    assert gate.requested_cpu(pod["spec"]) == 2100
    for name in ("relay", "instrument", None):
        pod = manifest()
        if name:
            pod["spec"]["containers"][1]["name"] = name
        else:
            pod["spec"]["containers"].pop()
        before = json.dumps(pod)
        gate.apply_agent_requests(pod, True)
        assert json.dumps(pod) == before


def test_admission_preserves_reserve_for_incoming_and_running(tmp_path):
    pod = manifest()
    gate.apply_agent_requests(pod, True)
    assert gate.admission_block([pod], 4000, "agent", 10000, 2000)
    assert not gate.admission_block([pod], 4000, "verifier", 10000, 2000)

    async def call(args, **kwargs):
        assert args[0] == "get"
        return 0, json.dumps({"items": [manifest()]}).encode(), b""

    policy = dict(directory=str(tmp_path), cpu_millis=10000, verifier_reserve_millis=2000)
    with pytest.raises(gate.AdmissionWait):
        asyncio.run(gate.create_pod(call, pod, "agent", policy, lambda _: None))
