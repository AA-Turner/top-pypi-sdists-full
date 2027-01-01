import asyncio
import json
from unittest.mock import AsyncMock

import pytest
from harbor.models.task.config import EnvironmentConfig, NetworkPolicy
from harbor.models.trial.paths import TrialPaths
from harbor.trial.network_policy import add_inference_hosts

from cosmosforge.core.k8s.environment import KubernetesEnvironment
from cosmosforge.core.k8s.isolation.model_egress import (
    BRIDGE_HOST,
    BRIDGE_UID,
    CONTAINER,
)


def test_offline_rollout_installs_firewall_and_applies_harbor_phase(tmp_path, monkeypatch):
    offline = NetworkPolicy(network_mode="no-network")
    agent_phase = add_inference_hosts(offline, [BRIDGE_HOST])
    env = KubernetesEnvironment(
        cluster={"kubeconfig": "/test", "namespace": "test"}, attempt="test",
        images={"agent": "task", "guarded": ["task"]}, environment_dir=tmp_path,
        environment_name="test", session_id="test", trial_paths=TrialPaths(tmp_path),
        task_env_config=EnvironmentConfig(network_mode="no-network"),
        network_policy=offline, phase_network_policies=[agent_phase, offline],
        model_bridge={"image": "model"}, firewall_image="nftables",
    )
    env._upload_environment_dir_after_start = AsyncMock()
    monkeypatch.setattr("cosmosforge.core.environment.cpu_budget.install_cpu_budget", AsyncMock())
    monkeypatch.setattr("cosmosforge.core.k8s.isolation.install_guard", AsyncMock())
    monkeypatch.setattr("cosmosforge.core.k8s.model.start_bridge", AsyncMock())
    status = {"status": {"containerStatuses": [
        {"name": name, "ready": True} for name in ("task", "model-bridge")
    ]}}
    env._call = AsyncMock(side_effect=[(0, b"", b""), (0, json.dumps(status).encode(), b""),
                                       (0, b"", b""), (0, b"", b"")])

    async def phases():
        await env.start()
        assert env._guard(["command"])[1:] == ["command"]
        await env.set_network_policy(agent_phase)
        assert env._guard(["command"])[1:] == ["--model-loopback", "command"]
        await env.set_network_policy(offline)
        assert env._guard(["command"])[1:] == ["command"]

    asyncio.run(phases())
    create, _, enable, disable = env._call.await_args_list
    pod = json.loads(create.kwargs["data"])["spec"]
    task, bridge = pod["containers"]
    assert {"SETUID", "SETGID", "MKNOD", "SYS_CHROOT"}.isdisjoint(
        task["securityContext"]["capabilities"]["add"])
    assert bridge["securityContext"]["runAsUser"] == BRIDGE_UID
    assert pod["initContainers"][0]["name"] == CONTAINER
    assert enable.args[0][4] == CONTAINER
    assert b'ip daddr 127.0.0.1 tcp dport 18081' in enable.kwargs["data"]
    assert disable.kwargs["data"] == b"flush chain inet cf_model agent_phase\n"

    for forbidden in [NetworkPolicy(network_mode="public"), add_inference_hosts(offline, ["example.com"])]:
        with pytest.raises(ValueError, match="managed model bridge"):
            env.validate_network_policy_support(forbidden)

    env._call = AsyncMock(side_effect=RuntimeError("control connection lost"))
    with pytest.raises(RuntimeError, match="control connection lost"):
        asyncio.run(env.set_network_policy(agent_phase))
    with pytest.raises(RuntimeError, match="state is unknown"):
        env._guard(["command"])


@pytest.mark.parametrize("role,mode", [
    ("agent", "public"), ("verifier", "public"),
    ("agent", "no-network"), ("verifier", "no-network"),
])
def test_pod_isolation_matches_harbor_role_and_network_policy(tmp_path, monkeypatch, role, mode):
    trial_name = "test__verifier__name"
    session = f"{trial_name}__verifier__env" if role == "verifier" else f"{trial_name}__env"
    env = KubernetesEnvironment(
        cluster={"kubeconfig": "/test", "namespace": "test", "public_proxy": "http://proxy:3128"},
        attempt="test", images={role: "task", "guarded": ["task"]},
        environment_dir=tmp_path, environment_name="test",
        session_id=session, trial_paths=TrialPaths(tmp_path / trial_name),
        task_env_config=EnvironmentConfig(network_mode=mode),
        network_policy=NetworkPolicy(network_mode=mode),
    )
    env._upload_environment_dir_after_start = AsyncMock()
    monkeypatch.setattr("cosmosforge.core.environment.cpu_budget.install_cpu_budget", AsyncMock())
    monkeypatch.setattr("cosmosforge.core.k8s.isolation.install_guard", AsyncMock())
    status = {"status": {"containerStatuses": [{"name": "task", "ready": True}]}}
    env._call = AsyncMock(side_effect=[(0, b"", b""), (0, json.dumps(status).encode(), b"")])
    asyncio.run(env.start())
    pod = json.loads(env._call.await_args_list[0].kwargs["data"])
    security = pod["spec"]["containers"][0]["securityContext"]
    assert security["allowPrivilegeEscalation"] is False
    assert not security.get("privileged")
    assert pod["spec"]["securityContext"]["seccompProfile"]["type"] == "RuntimeDefault"
    assert security["capabilities"]["drop"] == ["ALL"]
    allowed = {"CHOWN", "DAC_OVERRIDE", "FOWNER", "SETUID", "SETGID"}
    if role == "verifier":
        allowed.update({"KILL", "MKNOD", "SYS_CHROOT"})
    assert set(security["capabilities"]["add"]) == allowed
    label = pod["metadata"]["labels"].get("network-mode")
    assert label == ("public" if mode == "public" else None)
    if mode == "no-network":
        assert env._guard(["true"])[0] == "/opt/cosmosforge/no-network"
    else:
        variables = {v["name"]: v["value"] for v in pod["spec"]["containers"][0]["env"]}
        assert variables["HTTPS_PROXY"] == "http://proxy:3128"
