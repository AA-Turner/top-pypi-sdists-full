import asyncio
import json
import socket
import subprocess
import sys
from unittest.mock import AsyncMock

import pytest
import yaml
from harbor.models.task.config import TaskConfig

from cosmosforge.core.k8s.instruments import instrument
from cosmosforge.core.k8s.instruments.pod import attach
from cosmosforge.core.k8s.instruments.services import InstrumentServices
from cosmosforge.core.k8s.isolation import guard_binary


@pytest.fixture
def definition(tmp_path):
    src = "/lab/export/records.json"
    command = f"python server.py --export {src}"
    task = dict(artifacts=["/app/out.json", src],
                environment=dict(cpus=4, memory_mb=8192, network_mode="public",
                                 healthcheck=dict(command="curl http://lab:8080/health")),
                verifier=dict(environment_mode="separate", environment={},
                              collect=[dict(service="lab", command=command, user="root")]))
    (tmp_path / "Dockerfile").touch()
    context = tmp_path / "instruments/lab"
    context.mkdir(parents=True)
    (context / "Dockerfile").touch()
    info = {"version": 1, "services": {"lab": dict(endpoint="http://lab:8080", health="/health",
                                                    cpus=1, memory_mb=1024, state_volume="lab_state")},
            "collect": dict(service="lab", source=src, command=command)}
    (tmp_path / "instrument-provision.json").write_text(json.dumps(info))
    main = dict(build=dict(context=".", dockerfile="Dockerfile"), working_dir="/app",
                command=["sleep", "infinity"], cpus=3, mem_limit="7g",
                depends_on={"lab": {"condition": "service_healthy"}}, networks=["default", "lab_net"],
                volumes=["lab_export:/lab/export:ro"], security_opt=["no-new-privileges:true"])
    probe = ["CMD", "python", "-c", "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8080/health', timeout=2).read()"]
    lab = dict(build=dict(context="instruments/lab", dockerfile="Dockerfile"), command=["python", "server.py"],
               cpus=1, mem_limit="1g", environment={}, expose=["8080"], networks=["lab_net"],
               volumes=["lab_state:/lab/state", "lab_export:/lab/export"], security_opt=["no-new-privileges:true"],
               healthcheck=dict(test=probe, interval="2s", timeout="3s", retries=30))
    doc = dict(services=dict(main=main, lab=lab), networks={"default": {}, "lab_net": {"internal": True}},
               volumes={"lab_state": {}, "lab_export": {}})
    (tmp_path / "docker-compose.yaml").write_text(yaml.safe_dump(doc))
    return tmp_path, task, doc


@pytest.mark.parametrize("change", ["host", "mount", "privileged", "budget", "external", "context"])
def test_unsupported_compose_falls_back(definition, change):
    path, task, doc = definition
    main, lab = doc["services"].values()
    if change == "host":
        main["network_mode"] = "host"
    elif change == "mount":
        main["volumes"] = ["lab_export:/lab/export:rw"]
    elif change == "privileged":
        lab["privileged"] = True
    elif change == "budget":
        main["cpus"] = 4
    elif change == "external":
        lab["networks"].append("default")
    else:
        lab["build"]["context"] = "../data"
    (path / "docker-compose.yaml").write_text(yaml.safe_dump(doc))
    assert instrument(path, TaskConfig.model_validate(task)) is None


def test_readonly_export_and_harbor_source(definition):
    path, task, _ = definition
    side = instrument(path, TaskConfig.model_validate(task))
    assert side.stage(task)
    assert instrument(path, TaskConfig.model_validate(task), staged=True) == side
    assert task["artifacts"][-1] == {"source": "/lab/export/records.json", "service": "lab"}
    res = {"cpu": "4", "memory": "8192Mi", "ephemeral-storage": "10240Mi"}
    main = {"resources": {"limits": res, "requests": res}, "env": [{"name": "NO_PROXY", "value": "localhost"}]}
    pod = {"spec": {"containers": [main]}}
    attach(pod, side, "registry/test")
    lab = pod["spec"]["containers"][1]
    assert main["volumeMounts"] == [{"name": "export", "mountPath": "/lab/export", "readOnly": True}]
    assert main["env"][0]["value"] == "localhost,lab"
    assert main["resources"]["limits"]["cpu"] == "3"
    assert lab["resources"]["requests"]["memory"] == "1024Mi"
    assert lab["securityContext"]["capabilities"]["drop"] == ["ALL"]


def test_failed_export_never_downloads_live_snapshot(definition):
    path, task, _ = definition
    obj = InstrumentServices()
    side = obj.instrument = instrument(path, TaskConfig.model_validate(task))
    obj._main_stopped = False
    obj.pod = "pod"
    obj._call = AsyncMock(return_value=(1, b"", b"failed"))
    with pytest.raises(ValueError, match="stopped"):
        asyncio.run(obj.service_exec(side.collect, service="lab"))
    obj._main_stopped = True
    result = asyncio.run(obj.service_exec(side.collect, service="lab"))
    assert result.return_code == 1
    with pytest.raises(ValueError, match="export"):
        asyncio.run(obj.service_download_file(side.source, path / "result", service="lab"))
    assert obj._call.await_count == 1


def test_guard_accepts_inbound_only(tmp_path):
    guard = tmp_path / "guard"
    guard.write_bytes(guard_binary())
    guard.chmod(0o700)
    program = """import socket
with socket.socket() as server:
    server.bind(('127.0.0.1', 0))
    server.listen()
    print(server.getsockname()[1], flush=True)
    with server.accept()[0] as connection:
        connection.sendall(b'ok')
    try:
        socket.create_connection(server.getsockname(), timeout=1)
    except PermissionError:
        pass
    else:
        raise AssertionError('outgoing connection allowed')
"""
    with subprocess.Popen([str(guard), "--server", sys.executable, "-c", program],
                          stdout=subprocess.PIPE) as proc:
        try:
            with socket.create_connection(("127.0.0.1", int(proc.stdout.readline())), timeout=3) as conn:
                assert conn.recv(2) == b"ok"
            assert proc.wait(timeout=4) == 0
        finally:
            if proc.poll() is None:
                proc.kill()
