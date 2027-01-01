"""Regressions for Harbor task selection and Pod construction."""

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
def task(tmp_path):
    agent = tmp_path / "environment"
    verifier = tmp_path / "tests"
    for path in [agent, verifier]:
        path.mkdir()
        (path / "Dockerfile").write_text("FROM python:3.12\nWORKDIR /app\n")
    spec = {"agent": {"user": "runner"}, "environment": {"cpus": 2, "memory_mb": 2048,
            "network_mode": "public"}, "verifier": {"environment_mode": "separate",
            "environment": {"network_mode": "no-network"}}}
    (tmp_path / "task.toml").write_text(tomli_w.dumps(spec))
    return tmp_path, spec, {"build": {"context": ".", "dockerfile": "Dockerfile"},
                            "working_dir": "/app", "command": ["sleep", "infinity"]}


def save(directory, main):
    (directory / "docker-compose.yaml").write_text(yaml.safe_dump({"services": {"main": main}}))


def test_routing_preserves_verifier_restrictions(task, monkeypatch):
    root, _, main = task
    save(root / "environment", main)
    save(root / "tests", {"build": "."})
    monkeypatch.setattr(routing.store, "find_task_payload", lambda *_: root)
    monkeypatch.setattr(cluster, "settings", lambda: {"docker_fallback": True, "public_proxy": "http://proxy",
                        "images": {"owner": {"item": {"agent": "img"}}}})

    def route():
        return routing.backend_plan("owner", ["item"], True, rollout_harness="claude-code")["task_backends"]["item"]

    assert route() == {"backend": "k8s"}
    save(root / "tests", {"build": ".", "cap_add": ["SYS_ADMIN"], "security_opt": ["seccomp=unconfined"]})
    assert route() == {"backend": "docker", "fallback_reason": "verifier requires Docker Compose"}


@pytest.mark.parametrize("extra", [
    {"build": {"additional_contexts": {"outside": "../private"}}},
    {"build": {"context": "https://example.org/image.git"}},
    {"environment": {"URL": "${PRIVATE}"}},
    {"command": ["server"]}, {"network_mode": "host"}, {"privileged": True},
    {"volumes": ["./host:/work"]}, {"ports": ["9090:9090"]}, {"entrypoint": ["/custom"]},
])
def test_unhandled_semantics_retain_docker(task, extra):
    root, _, main = task
    save(root / "environment", {**main, **extra})
    assert layout(root / "environment", load_task_config(root)) is None


def test_single_service_keeps_context_and_environment(task):
    root, _, main = task
    main["build"]["additional_contexts"] = {"inputs": "${CONTEXT_DIR}"}
    main["environment"] = {"PROFILE": "${PROFILE:-strict}"}
    save(root / "environment", main)
    plan = layout(root / "environment", load_task_config(root))
    assert plan.main.contexts == ("inputs",)
    assert plan.main.environment == {"PROFILE": "strict"}


def test_project_network_template_rejects_external_override(task, monkeypatch):
    root, _, main = task
    path = root / "environment" / "docker-compose.yaml"
    path.write_text(yaml.safe_dump({"services": {"main": main}, "networks": {"default": {
        "name": "${INVERSE_DOCKER_NETWORK:-${COMPOSE_PROJECT_NAME}_default}",
        "external": "${INVERSE_DOCKER_NETWORK_EXTERNAL:-false}",
    }}}))
    for key in ("INVERSE_DOCKER_NETWORK", "INVERSE_DOCKER_NETWORK_EXTERNAL"):
        monkeypatch.delenv(key, raising=False)
    config = load_task_config(root)
    assert layout(path.parent, config)
    monkeypatch.setenv("INVERSE_DOCKER_NETWORK", "other-network")
    assert layout(path.parent, config) is None


def test_instrument_rollout_keeps_bridge_distinct_and_collects_only_declared_files(task, monkeypatch):
    root, spec, main = task
    directory = root / "environment"
    lab = directory / "lab"
    lab.mkdir()
    (lab / "Dockerfile").write_text('FROM python:3.12\nUSER lab\nCMD ["python3", "/srv/lab.py"]\n')
    spec["artifacts"] = [{"service": "lab", "source": "/state/log.json"},
                         {"service": "lab", "source": "/state/answer.js"}]
    (root / "task.toml").write_text(tomli_w.dumps(spec))
    main.update(depends_on={"lab": {"condition": "service_healthy"}},
                networks=["default", "internal"], environment={"LAB_URL": "http://lab:8080"})
    side = dict(build={"context": "lab", "dockerfile": "Dockerfile"}, networks=["internal"],
                expose=["8080"], healthcheck={"test": ["CMD", "python3", "-c",
                "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8080/health', timeout=2).read()"],
                "interval": "2s", "timeout": "3s", "retries": 30})
    doc = dict(services={"main": main, "lab": side}, networks={"default": {}, "internal": {"internal": True}})
    (directory / "docker-compose.yaml").write_text(yaml.safe_dump(doc))
    env = KubernetesEnvironment(cluster={"namespace": "test", "kubeconfig": "/test", "public_proxy": "http://proxy"},
        attempt="test", images={"agent": "main-img", "instrument": "lab-img"}, environment_dir=directory,
        environment_name="demo", session_id="trial__env", trial_paths=TrialPaths(root / "trial"),
        task_env_config=load_task_config(root).environment, model_bridge={"image": "bridge-img"},
        rollout_agent_user="runner")
    env._upload_environment_dir_after_start = AsyncMock()
    monkeypatch.setattr("cosmosforge.core.environment.cpu_budget.install_cpu_budget", AsyncMock())
    identity = AsyncMock()
    monkeypatch.setattr("cosmosforge.core.k8s.isolation.identity.prepare", identity)
    monkeypatch.setattr("cosmosforge.core.k8s.model.start_bridge", AsyncMock())
    names = ("task", "lab", "model-bridge")
    ready = {"status": {"containerStatuses": [{"name": name, "ready": True} for name in names]}}
    env._call = AsyncMock(side_effect=[(0, b"", b""), (0, json.dumps(ready).encode(), b"")])
    asyncio.run(env.start())
    identity.assert_awaited_once_with(env, "runner")
    spec = json.loads(env._call.await_args_list[0].kwargs["data"])["spec"]
    containers = {c["name"]: c for c in spec["containers"]}
    assert set(containers) == set(names)
    assert containers["model-bridge"]["image"] == "bridge-img"
    assert containers["lab"]["image"] == "lab-img"
    assert "runAsUser" not in containers["lab"]["securityContext"]
    assert containers["task"]["workingDir"] == "/app"
    assert {"name": "LAB_URL", "value": "http://lab:8080"} in containers["task"]["env"]
    env._main_stopped = True
    with pytest.raises(ValueError):
        asyncio.run(env.service_download_file("/state/other", root / "forbidden", service="lab"))

    async def download(args, *, stdout, **kwargs):
        assert args[args.index("-c") + 1] == "lab"
        stdout.write(b"result")

    env._call = download
    asyncio.run(env.service_download_file("/state/answer.js", root / "output", service="lab"))
    assert (root / "output").read_bytes() == b"result"
