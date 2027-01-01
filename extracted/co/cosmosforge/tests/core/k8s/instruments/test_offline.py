"""Admission and grading for offline Compose services."""

import asyncio
import json
from unittest.mock import AsyncMock

import pytest
import tomli_w
import yaml
from harbor.models.trial.paths import TrialPaths

from cosmosforge.core.environment.harbor_task import load_task_config
from cosmosforge.core.k8s import cluster
from cosmosforge.core.k8s.environment import KubernetesEnvironment
from cosmosforge.core.k8s.instruments.layout import layout
from cosmosforge.server.execution import routing


@pytest.fixture
def offline_project(tmp_path):
    environment = tmp_path / "environment"
    helper = environment / "lab"
    helper.mkdir(parents=True)
    (environment / "Dockerfile").write_text("FROM local\n")
    tests = tmp_path / "tests"
    tests.mkdir()
    (tests / "Dockerfile").write_text("FROM local\n")
    (helper / "Dockerfile").write_text(
        'FROM local\nUSER lab\nCMD ["python3", "/srv/lab.py"]\n'
        'HEALTHCHECK --interval=2s --timeout=3s --retries=20 '
        'CMD ["python", "-c", "from urllib.request import urlopen; '
        "urlopen('http://127.0.0.1:8080/health', timeout=2).close()\"]\n"
    )
    doc = {"services": {
        "main": {"build": {"context": ".", "dockerfile": "Dockerfile"},
                 "networks": ["private"], "depends_on": {"lab": {"condition": "service_healthy"}}},
        "lab": {"build": {"context": "lab", "dockerfile": "Dockerfile"},
                "networks": ["private"], "expose": ["8080"]}},
           "networks": {"private": {"internal": True}}}
    (environment / "docker-compose.yaml").write_text(yaml.safe_dump(doc))
    data = {"agent": {"user": "researcher"},
            "environment": {"network_mode": "no-network", "cpus": 2, "memory_mb": 2048},
            "verifier": {"environment_mode": "separate", "environment": {"network_mode": "no-network"},
                         "collect": [{"service": "lab", "command": "python /srv/export.py"}]},
            "artifacts": [{"service": "lab", "source": "/state/ledger.json"}]}
    (tmp_path / "task.toml").write_text(tomli_w.dumps(data))
    return tmp_path


def test_offline_review_requires_verified_platform_policy(offline_project, monkeypatch):
    cfg = {"docker_fallback": True, "public_proxy": "http://proxy"}
    monkeypatch.setattr(cluster, "review_settings", lambda: cfg)
    monkeypatch.setattr(cluster, "settings", lambda: cfg)
    monkeypatch.setattr(routing.store, "find_task_payload", lambda *_: offline_project)
    kwargs = {"review": True, "checks": ["oracle-nop"]}
    assert routing.backend_plan("alice", ["a"], True, **kwargs)["backend"] == "docker"
    cfg.update(offline_service_pods=True, rollout_override_no_network=True,
               images={"alice": {"a": {"instrument": "image"}}})
    assert routing.backend_plan("alice", ["a"], True, **kwargs)["backend"] == "k8s"
    assert routing.backend_plan("alice", ["a"], True, rollout_harness="claude-code")["backend"] == "docker"


def test_no_egress_label_and_image_user(offline_project, monkeypatch):
    task = load_task_config(offline_project)
    side = layout(offline_project / "environment", task).side
    assert side.collect == "python /srv/export.py"
    assert side.interval == 2 and side.retries == 20
    assert side.stage({}) is False
    env = KubernetesEnvironment(cluster={"offline_service_pods": True, "public_proxy": "http://proxy"},
        attempt="test", images={"agent": "main", "instrument": "lab", "guarded": ["main"]},
        environment_dir=offline_project / "environment", environment_name="offline",
        session_id="trial__env", trial_paths=TrialPaths(offline_project / "trial"),
        task_env_config=task.environment, network_policy=task.environment.resolve_baseline())
    assert env._guard(["test"])[1:] == ["--model-loopback", "test"]
    env._upload_environment_dir_after_start = AsyncMock()
    monkeypatch.setattr("cosmosforge.core.environment.cpu_budget.install_cpu_budget", AsyncMock())
    monkeypatch.setattr("cosmosforge.core.k8s.isolation.install_guard", AsyncMock())
    ready = {"status": {"containerStatuses": [{"name": n, "ready": True} for n in ("task", "lab")]}}
    env._call = AsyncMock(side_effect=[(0, b"", b""), (0, json.dumps(ready).encode(), b"")])
    asyncio.run(env.start())
    pod = json.loads(env._call.await_args_list[0].kwargs["data"])
    assert pod["metadata"]["labels"]["network-mode"] == "none"
    assert "env" not in pod["spec"]["containers"][0]
    assert pod["spec"]["containers"][1]["securityContext"]["capabilities"] == {"drop": ["ALL"]}
    env.cluster["offline_service_pods"] = False
    with pytest.raises(ValueError, match="no-egress"):
        asyncio.run(env.start())


def test_compose_shorthand_and_equivalent_probe(offline_project):
    directory = offline_project / "environment"
    path = directory / "docker-compose.yaml"
    doc = yaml.safe_load(path.read_text())
    main, lab = (doc["services"][name] for name in ("main", "lab"))
    doc["networks"]["default"] = {}
    main.update(build=".", networks=["default", "private"])
    lab.update(build="./lab", healthcheck={
        "test": ["CMD", "python", "-c",
                 'import urllib.request; urllib.request.urlopen("http://127.0.0.1:8080/health",timeout=2).close()'],
        "interval": "2s", "timeout": "3s", "retries": 20,
    })
    path.write_text(yaml.safe_dump(doc))
    tc = load_task_config(offline_project)
    assert layout(directory, tc).side.name == "lab"
    doc["networks"]["default"] = {"external": True}
    path.write_text(yaml.safe_dump(doc))
    assert layout(directory, tc) is None


@pytest.mark.parametrize("model", ["deepseek-flash", "DeepSeek-V4.1-Flash-1214-YC"])
def test_offline_rollout_uses_supported_model_and_preserves_named_user(offline_project, monkeypatch, model):

    cfg = {"docker_fallback": True, "public_proxy": "http://proxy",
           "rollout_override_no_network": True, "offline_compose_rollout": True,
           "model_bridge": {"image": "operator-bridge"},
           "images": {"alice": {"a": {"instrument": "lab"}}}}
    monkeypatch.setattr(cluster, "settings", lambda: cfg)
    monkeypatch.setattr(routing.store, "find_task_payload", lambda *_: offline_project)
    channel = "cosmosforge.server.execution.model_channels"
    monkeypatch.setattr(channel + ".require_credentials", lambda *_: None)
    monkeypatch.setattr(channel + ".require_channel", lambda *_: None)
    monkeypatch.setattr(channel + ".unavailable", lambda *_: None)
    plan = routing.backend_plan("alice", ["a"], True, rollout_harness="claude-code", model=model)
    assert plan["task_backends"]["a"] == {"backend": "k8s"}
    assert routing.backend_plan("alice", ["a"], True, rollout_harness="codex", model=model)["backend"] == "docker"
    cfg["offline_compose_rollout"] = False
    assert routing.backend_plan("alice", ["a"], True, rollout_harness="claude-code", model=model)["backend"] == "docker"


@pytest.fixture
def anyio_backend():
    return "asyncio"


@pytest.mark.anyio
async def test_model_exec_relay_is_only_open_during_agent_phase(offline_project, monkeypatch, anyio_backend):
    from harbor.models.task.config import NetworkMode, NetworkPolicy
    from cosmosforge.core.k8s.offline import relay

    task = load_task_config(offline_project)
    env = KubernetesEnvironment(cluster={"kubeconfig": "k", "namespace": "n"},
        attempt="test", images={"agent": "main", "instrument": "lab", "guarded": ["main"]},
        environment_dir=offline_project / "environment", environment_name="offline",
        session_id="trial__env", trial_paths=TrialPaths(offline_project / "trial"),
        task_env_config=task.environment, network_policy=task.environment.resolve_baseline(),
        rollout_agent_user="researcher",
        model_bridge={"image": "bridge", "offline_client_key": "scoped-test-token"})
    fake_relay = AsyncMock()
    monkeypatch.setattr(relay, "Relay", lambda *_: fake_relay)
    assert env.capabilities.dynamic_network_policy
    with pytest.raises(ValueError, match="only access"):
        await env.set_network_policy(NetworkPolicy(network_mode=NetworkMode.PUBLIC))
    with pytest.raises(ValueError, match="only access"):
        await env.set_network_policy(NetworkPolicy(network_mode=NetworkMode.ALLOWLIST, allowed_hosts=["example.com"]))
    await env.set_network_policy(NetworkPolicy(network_mode=NetworkMode.ALLOWLIST, allowed_hosts=["127.0.0.1"]))
    fake_relay.start.assert_awaited_once()
    assert env._guard(["python"])[1:] == ["--model-loopback", "python"]
    await env.set_network_policy(task.environment.resolve_baseline())
    fake_relay.stop.assert_awaited_once()
    await env.stop()
    fake_relay.stop.assert_awaited_once()
