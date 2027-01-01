"""The Docker sandbox runner, with a fake docker CLI. No containers run here."""

import json
import os
import stat
import subprocess
import sys
import zipfile
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import ClassVar

import pytest
from pydantic import ValidationError

import lazaret_ml
from lazaret_ml.config import SandboxConfig
from lazaret_ml.sandbox.audit_source import extract_reference
from lazaret_ml.sandbox.docker import (
    BASE_IMAGE,
    NOBODY,
    Completed,
    DockerSandbox,
    SandboxSetupError,
    clear_exec_bits,
    default_image,
    dockerfile,
    host_nameservers,
    local_image,
    published_image,
)
from lazaret_ml.sandbox.monitor import Event, MonitorReport, MonitorSetupError

GVISOR: dict[str, object] = {"path": "/usr/bin/runsc", "runtimeArgs": ["--directfs=false"]}
MONITORED: dict[str, object] = {
    "path": "/usr/bin/runsc",
    "runtimeArgs": ["--directfs=false", "--pod-init-config=/etc/lazaret/gvisor-trace.json"],
}
RUNTIMES = json.dumps({"runc": {}, "runsc": GVISOR, "runsc-monitor": MONITORED})
RUNSC_VERSION = "runsc version release-20261207.4\nspec: 1.2.1\n"
CID = "ab" * 32
EVENTS = [Event("start", CID, "python", {"args": ["python"]}), Event("start", "other", "x")]


class FakeMonitor:
    instances: ClassVar[list["FakeMonitor"]] = []
    fail: ClassVar[str | None] = None

    def __init__(self, path: Path) -> None:
        self.path = path
        self.running = False
        FakeMonitor.instances.append(self)

    def start(self) -> None:
        if FakeMonitor.fail:
            raise MonitorSetupError(FakeMonitor.fail)
        self.running = True

    def stop(self) -> MonitorReport:
        self.running = False
        return MonitorReport(events=list(EVENTS), connections=1)


@pytest.fixture(autouse=True)
def fake_monitor(monkeypatch: pytest.MonkeyPatch) -> None:
    FakeMonitor.instances = []
    FakeMonitor.fail = None
    monkeypatch.setattr("lazaret_ml.sandbox.docker.Monitor", FakeMonitor)
    monkeypatch.setattr(
        "lazaret_ml.sandbox.docker.endpoint_from_config",
        lambda path: Path("/var/lib/lazaret/m.sock"),
    )


RESULT = json.dumps({"task": "selftest", "ok": True, "checks": []})
PROXY_LOG = (
    '{"allowed": true, "host": "huggingface.co", "port": 443, "reason": "allowed"}\n'
    "not json\n"
    '{"allowed": false, "host": "example.com", "port": 443, "reason": "host not allowed"}\n'
)


class FakeDocker:
    def __init__(self, overrides: Mapping[str, Completed | BaseException] | None = None) -> None:
        self.calls: list[list[str]] = []
        self.overrides = overrides or {}

    def __call__(self, argv: Sequence[str], timeout: float) -> Completed:
        argv = list(argv)
        self.calls.append(argv)
        key = argv[1]
        if key in self.overrides:
            override = self.overrides[key]
            if isinstance(override, BaseException):
                raise override
            return override
        if key == "info":
            return Completed(0, RUNTIMES, "")
        if key == "--version":
            return Completed(0, RUNSC_VERSION, "")
        if key == "image":
            return Completed(0, "sha256:" + "ab" * 32 + "\n", "")
        if key == "start" and argv[-1].endswith("-proxy"):
            assert FakeMonitor.instances[-1].running
        if key == "run":
            cidfile = next(a for a in argv if a.startswith("--cidfile="))
            Path(cidfile.removeprefix("--cidfile=")).write_text(CID + "\n", encoding="utf-8")
            assert FakeMonitor.instances[-1].running, (
                "monitor must listen before the container runs"
            )
            return Completed(0, "some noise\n" + RESULT + "\n", "")
        if key == "logs":
            return Completed(0, PROXY_LOG, "")
        if key == "inspect":
            return Completed(0, "172.18.0.2\n", "")
        return Completed(0, "", "")

    def find(self, verb: str) -> list[str]:
        return next(call for call in self.calls if call[1] == verb)


def sandbox(docker: FakeDocker, **config: object) -> DockerSandbox:
    config.setdefault("dns", ["192.168.1.1"])
    return DockerSandbox(SandboxConfig(**config), run=docker, uid=1000)


def test_describe() -> None:
    docker = FakeDocker()
    described = sandbox(docker).describe()
    assert "docker + gVisor release-20261207.4 (DirectFS off), image lazaret-worker:" in described
    assert described.endswith(f"({IMAGE})")
    assert ["/usr/bin/runsc", "--version"] in docker.calls


IMAGE = "sha256:" + "ab" * 32


def test_containers_start_from_the_checked_image_id(tmp_path: Path) -> None:
    docker = FakeDocker()
    sandbox(docker).run_task({"task": "download"}, tmp_path, True)
    run = docker.find("run")
    create = docker.find("create")
    assert IMAGE in run and IMAGE in create
    assert not any(a.startswith("lazaret-worker") for a in run + create)


def test_an_unreadable_image_id_is_a_setup_error() -> None:
    docker = FakeDocker({"image": Completed(0, "lazaret-worker:latest\n", "")})
    with pytest.raises(SandboxSetupError, match="cannot read the id"):
        sandbox(docker).describe()


@pytest.mark.parametrize("image", ["lazaret-worker:1.0", "ghcr.io/x/lazaret-worker:latest"])
def test_a_configured_image_must_be_pinned_by_digest(image: str) -> None:
    with pytest.raises(ValidationError, match="pinned by digest"):
        SandboxConfig(image=image)
    assert SandboxConfig(image="ghcr.io/x/w@sha256:" + "1" * 64).image


def runtimes(runsc: dict[str, object], monitor: dict[str, object] = MONITORED) -> Completed:
    return Completed(0, json.dumps({"runsc": runsc, "runsc-monitor": monitor}), "")


@pytest.mark.parametrize(
    ("overrides", "message"),
    [
        ({"info": runtimes({"path": "/usr/bin/runsc"})}, "runsc is registered without --directfs"),
        (
            {"info": runtimes(GVISOR, {"path": "/usr/bin/runsc", "runtimeArgs": ["--x"]})},
            "runsc-monitor is registered without --directfs=false",
        ),
        (
            {"info": runtimes({**GVISOR, "runtimeArgs": ["--directfs=true"]})},
            "registered without --directfs=false",
        ),
        (
            {"--version": Completed(0, "runsc version release-20261109.0\n", "")},
            "gVisor release-20261109.0 is older than release-20261130.0",
        ),
        (
            {"--version": Completed(0, "runsc version release-20261116.0\n", "")},
            "is older than release-20261130.0",
        ),
        (
            {"--version": Completed(0, "runsc version VERSION_MISSING\n", "")},
            "cannot read the gVisor",
        ),
        (
            {"--version": Completed(1, "", "boom")},
            "cannot read the gVisor version of runtime runsc",
        ),
        ({"info": Completed(0, "[]", "")}, "cannot read docker's runtimes"),
    ],
)
def test_old_or_directfs_gvisor_is_refused(
    overrides: dict[str, Completed | Exception], message: str
) -> None:
    with pytest.raises(SandboxSetupError, match=message):
        sandbox(FakeDocker(overrides)).describe()


@pytest.mark.parametrize(
    "version", ["release-20261130.0", "release-20261130.3", "release-20270105.0"]
)
def test_new_enough_gvisor_is_accepted(version: str) -> None:
    docker = FakeDocker({"--version": Completed(0, f"runsc version {version}\nspec: 1\n", "")})
    assert version in sandbox(docker).describe()


@pytest.mark.parametrize(
    ("overrides", "message"),
    [
        ({"info": Completed(1, "", "cannot connect")}, "docker is not running"),
        ({"info": Completed(0, json.dumps({"runc": {}}), "")}, "runtime runsc is not registered"),
        (
            {"info": Completed(0, json.dumps({"runsc": GVISOR}), "")},
            "runtime runsc-monitor is not registered",
        ),
        ({"info": Completed(0, "garbage", "")}, "cannot read docker's runtimes"),
        ({"image": Completed(1, "", "no such image")}, "lazaret sandbox build"),
        ({"info": SandboxSetupError("docker is not installed")}, "not installed"),
    ],
)
def test_describe_setup_failures(overrides: dict[str, Completed | Exception], message: str) -> None:
    with pytest.raises(SandboxSetupError, match=message.replace("(", r"\(").replace(")", r"\)")):
        sandbox(FakeDocker(overrides)).describe()


def test_offline_task_is_hardened_and_has_no_network(tmp_path: Path) -> None:
    docker = FakeDocker()
    output = sandbox(docker, memory_gb=2, cpus=1.5).run_task({"task": "selftest"}, tmp_path, False)
    assert output.result == json.loads(RESULT)
    assert output.error is None
    run = docker.find("run")
    for flag in (
        "--rm",
        "--network=none",
        "--runtime=runsc-monitor",
        "--read-only",
        "--cap-drop=ALL",
        "--security-opt=no-new-privileges",
        "--user=1000:1000",
        "--memory=2048m",
        "--memory-swap=2048m",
        "--cpus=1.5",
        "--pids-limit=256",
        f"--volume={tmp_path.resolve()}:/quarantine:rw",
    ):
        assert flag in run, flag
    assert run[-5:] == ["python", "-I", "-m", "lazaret_ml.worker", "/job/job.json"]
    assert not any(c[1] == "network" for c in docker.calls)
    # No environment is passed through except HOME.
    assert [a for a in run if a.startswith(("--env", "-e"))] == ["--env=HOME=/tmp"]


def test_root_host_runs_containers_as_nobody() -> None:
    assert DockerSandbox(SandboxConfig(), run=FakeDocker(), uid=None).uid != 0


def test_egress_task_goes_through_the_proxy(tmp_path: Path) -> None:
    docker = FakeDocker()
    output = sandbox(docker).run_task({"task": "download", "files": []}, tmp_path, True)
    verbs = [c[1:3] for c in docker.calls if c[1] in {"network", "create", "start", "rm"}]
    net = docker.find("network")[-1]
    proxy = docker.find("create")[2].removeprefix("--name=")
    assert verbs == [
        ["network", "create"],
        ["create", f"--name={proxy}"],
        ["network", "connect"],
        ["start", proxy],
        ["rm", "-f"],
        ["network", "rm"],
    ]
    assert "--internal" in docker.find("network")
    assert f"--network={net}" in docker.find("run")
    assert "--network=bridge" in docker.find("create")
    assert any(a.endswith(":/etc/resolv.conf:ro") for a in docker.find("create"))
    assert ["docker", "network", "connect", net, proxy] in docker.calls
    assert "--runtime=runsc-monitor" in docker.find("create")
    assert "--runtime=runsc-monitor" in docker.find("run")
    assert output.proxy_address == "172.18.0.2:3128"
    assert docker.find("create")[-1] == "lazaret_ml.sandbox.proxy"
    assert [e["host"] for e in output.proxy_log] == ["huggingface.co", "example.com"]


def test_job_carries_the_proxy_address(tmp_path: Path) -> None:
    seen: dict[str, object] = {}

    def capture(argv: Sequence[str], timeout: float) -> Completed:
        if argv[1] == "run":
            job_dir = next(a for a in argv if a.endswith(":/job:ro")).removeprefix("--volume=")
            seen.update(json.loads((Path(job_dir[: -len(":/job:ro")]) / "job.json").read_text()))
        return FakeDocker()(argv, timeout)

    DockerSandbox(SandboxConfig(dns=["192.168.1.1"]), run=capture, uid=1000).run_task(
        {"task": "download"}, tmp_path, True
    )
    assert seen["proxy"] == "http://172.18.0.2:3128"


def test_proxy_without_an_address_is_a_setup_error(tmp_path: Path) -> None:
    docker = FakeDocker({"inspect": Completed(0, "\n", "")})
    with pytest.raises(SandboxSetupError, match="no address"):
        sandbox(docker).run_task({"task": "download"}, tmp_path, True)


def test_proxy_without_dns_is_a_setup_error(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr("lazaret_ml.sandbox.docker.host_nameservers", lambda: [])
    docker = FakeDocker()
    with pytest.raises(SandboxSetupError, match=r"sandbox\.dns"):
        sandbox(docker, dns=None).run_task({"task": "download"}, tmp_path, True)
    assert any(c[1:3] == ["network", "rm"] for c in docker.calls)


def test_host_nameservers(tmp_path: Path) -> None:
    resolved = tmp_path / "resolved.conf"
    resolved.write_text("nameserver 127.0.0.53\n", encoding="utf-8")
    plain = tmp_path / "resolv.conf"
    plain.write_text(
        "# comment\nnameserver 10.255.255.254\nnameserver ::1\n"
        "nameserver fe80::1%eth0\nnameserver junk\nsearch lan\n",
        encoding="utf-8",
    )
    assert host_nameservers([tmp_path / "missing", resolved, plain]) == [
        "10.255.255.254",
        "fe80::1",
    ]
    assert host_nameservers([resolved]) == []


def test_cleanup_happens_when_the_proxy_fails(tmp_path: Path) -> None:
    docker = FakeDocker({"start": Completed(1, "", "boom")})
    with pytest.raises(SandboxSetupError, match="egress proxy"):
        sandbox(docker).run_task({"task": "download"}, tmp_path, True)
    assert any(c[1:3] == ["network", "rm"] for c in docker.calls)


def test_timeout_kills_the_container(tmp_path: Path) -> None:
    docker = FakeDocker({"run": subprocess.TimeoutExpired("docker", 1)})
    output = sandbox(docker, timeout_minutes=3).run_task({"task": "x"}, tmp_path, False)
    assert output.result is None
    assert output.error == "timed out after 3 minutes"
    assert docker.find("kill")


@pytest.mark.parametrize(
    ("completed", "error"),
    [
        (Completed(137, "", "Killed"), "worker exited with 137: Killed"),
        (Completed(0, "", ""), "worker printed no result"),
        (Completed(0, "{not json", ""), "worker result is not JSON"),
        (Completed(0, "[1, 2]", ""), "worker result is not a JSON object"),
    ],
)
def test_bad_worker_output_is_an_error(tmp_path: Path, completed: Completed, error: str) -> None:
    output = sandbox(FakeDocker({"run": completed})).run_task({"task": "x"}, tmp_path, False)
    assert output.result is None
    assert output.error == error


def test_audit_reference_only_keeps_source_and_notices(tmp_path: Path) -> None:
    wheel = tmp_path / "reference.whl"
    with zipfile.ZipFile(wheel, "w") as archive:
        for path in ("torch/__init__.py", "torch/_utils.py", "torch/lib.so", "other.py"):
            archive.writestr(path, b"fixture")
        for notice in ("LICENSE", "NOTICE"):
            archive.writestr(f"torch.dist-info/licenses/{notice}", b"notice")
    target = tmp_path / "audit"
    extract_reference(wheel, target)
    assert {p.relative_to(target).as_posix() for p in target.rglob("*") if p.is_file()} == {
        "torch/__init__.py",
        "torch/_utils.py",
        "LICENSE",
        "NOTICE",
    }


def test_audit_reference_fails_closed(tmp_path: Path) -> None:
    wheel = tmp_path / "reference.whl"
    with zipfile.ZipFile(wheel, "w") as archive:
        archive.writestr("torch/__init__.py", b"")
    with pytest.raises(ValueError, match="missing reference"):
        extract_reference(wheel, tmp_path / "incomplete")
    with zipfile.ZipFile(wheel, "w") as archive:
        archive.writestr("torch/../../outside.py", b"")
    with pytest.raises(ValueError, match="invalid source"):
        extract_reference(wheel, tmp_path / "bad")
    assert not (tmp_path / "outside.py").exists()


def test_dockerfile_pins_the_base_image() -> None:
    text = dockerfile()
    assert text.startswith(f"FROM {BASE_IMAGE} AS torch-source\n")
    assert f"\nFROM {BASE_IMAGE}\n" in text
    assert "ADD --checksum=sha256:" in text
    assert "COPY --from=torch-source /reference/ /opt/audit/" in text
    assert "#!/opt/audit/bin/python" in text
    assert "@sha256:" in BASE_IMAGE
    assert "USER 65534:65534" in text
    assert "--require-hashes" in text
    assert "PROMPTFOO_DISABLE_TELEMETRY=1" in text
    assert "ORT_DISABLE_TELEMETRY=1" in text
    assert "PYTHONDONTWRITEBYTECODE=1" in text


def test_build_image_copies_the_package(tmp_path: Path) -> None:
    contexts: list[list[str]] = []

    def build(argv: Sequence[str], timeout: float) -> Completed:
        context = Path(argv[-1])
        root = context / "lazaret_ml"
        contexts.append(sorted(p.relative_to(root).as_posix() for p in root.rglob("*")))
        assert (context / "Dockerfile").exists()
        return Completed(0, "", "")

    image = DockerSandbox(SandboxConfig(), run=build).build_image()
    assert image == local_image()
    for needed in ("worker/main.py", "sandbox/proxy.py", "data/worker-requirements.txt"):
        assert needed in contexts[0]
    assert not any("__pycache__" in name for name in contexts[0])


PINNED = "ghcr.io/sartajbhuvaji/lazaret-worker@sha256:" + "ab" * 32


def published(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, text: str | None) -> None:
    (tmp_path / "data").mkdir(exist_ok=True)
    if text is not None:
        (tmp_path / "data" / "worker-image.txt").write_text(text + "\n", encoding="utf-8")
    monkeypatch.setattr("lazaret_ml.sandbox.docker.package_files", lambda name: tmp_path)


def test_a_release_uses_its_published_image(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    published(tmp_path, monkeypatch, PINNED)
    assert published_image() == PINNED
    assert default_image() == PINNED
    assert DockerSandbox(SandboxConfig()).image == PINNED
    mine = "mine@sha256:" + "1" * 64
    assert DockerSandbox(SandboxConfig(image=mine)).image == mine


def test_a_source_checkout_uses_the_local_build(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    published(tmp_path, monkeypatch, None)
    assert published_image() is None
    assert default_image() == local_image()


@pytest.mark.parametrize(
    "text",
    [
        "ghcr.io/sartajbhuvaji/lazaret-worker:0.16.0",
        "docker.io/someone/lazaret-worker@sha256:" + "ab" * 32,
        PINNED + "0",
    ],
)
def test_an_unpinned_published_image_is_refused(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, text: str
) -> None:
    published(tmp_path, monkeypatch, text)
    with pytest.raises(SandboxSetupError, match="digest-pinned"):
        published_image()


def test_pull_and_the_missing_image_hint(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    calls: list[list[str]] = []

    def docker(argv: Sequence[str], timeout: float) -> Completed:
        calls.append(list(argv))
        return Completed(0, "", "")

    sandbox = DockerSandbox(SandboxConfig(image=PINNED), run=docker)
    assert sandbox.pull_image() == PINNED
    assert calls[-1][1:] == ["pull", PINNED]
    failing = DockerSandbox(
        SandboxConfig(image=PINNED), run=lambda a, t: Completed(1, "", "denied")
    )
    with pytest.raises(SandboxSetupError, match="denied"):
        failing.pull_image()


def test_the_build_leaves_out_the_published_digest(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    package = Path(lazaret_ml.__file__).parent
    marker = package / "data" / "worker-image.txt"
    assert not marker.exists()
    marker.write_text(PINNED + "\n", encoding="utf-8")
    seen: list[bool] = []

    def build(argv: Sequence[str], timeout: float) -> Completed:
        seen.append((Path(argv[-1]) / "lazaret_ml" / "data" / "worker-image.txt").exists())
        return Completed(0, "", "")

    try:
        DockerSandbox(SandboxConfig(), run=build).build_image()
    finally:
        marker.unlink()
    assert seen == [False]


def test_build_failure_is_a_setup_error() -> None:
    failing = DockerSandbox(SandboxConfig(), run=lambda argv, t: Completed(1, "", "x\nboom"))
    with pytest.raises(SandboxSetupError, match="boom"):
        failing.build_image()


def test_monitor_report_is_attached(tmp_path: Path) -> None:
    output = sandbox(FakeDocker()).run_task({"task": "selftest"}, tmp_path, False)
    assert output.monitor is not None
    assert [e.container_id for e in output.monitor.for_container(CID)] == [CID]
    assert FakeMonitor.instances[-1].path == Path("/var/lib/lazaret/m.sock")
    assert not FakeMonitor.instances[-1].running


def test_monitor_that_cannot_listen_is_a_setup_error(tmp_path: Path) -> None:
    FakeMonitor.fail = "another monitor is listening"
    docker = FakeDocker()
    with pytest.raises(SandboxSetupError, match="another monitor"):
        sandbox(docker).run_task({"task": "selftest"}, tmp_path, False)
    assert not any(c[1] == "run" for c in docker.calls)


def test_missing_trace_config_is_a_setup_error(monkeypatch: pytest.MonkeyPatch) -> None:
    def missing(path: Path) -> Path:
        raise MonitorSetupError(f"cannot read the trace socket from {path}")

    monkeypatch.setattr("lazaret_ml.sandbox.docker.endpoint_from_config", missing)
    with pytest.raises(SandboxSetupError, match="trace socket"):
        sandbox(FakeDocker()).describe()


def test_timeout_still_returns_what_the_monitor_saw(tmp_path: Path) -> None:
    docker = FakeDocker({"run": subprocess.TimeoutExpired("docker", 1)})
    output = sandbox(docker).run_task({"task": "x"}, tmp_path, False)
    assert output.error is not None
    assert output.monitor is not None


def test_program_runs_as_the_container_process_read_only(tmp_path: Path) -> None:
    docker = FakeDocker({"run": Completed(1, "{}", "warning")})
    box = sandbox(docker)
    output = box.run_program(["modelscan", "scan"], tmp_path, env={"COLUMNS": "1000000"})
    assert (output.exit_code, output.stdout, output.stderr, output.error) == (
        1,
        "{}",
        "warning",
        None,
    )
    run = docker.find("run")
    assert f"--volume={tmp_path.resolve()}:/quarantine:ro" in run
    assert "--network=none" in run
    assert "--runtime=runsc-monitor" in run
    assert "--tmpfs=/tmp:rw,noexec,nosuid,nodev,size=1024m" in run
    assert [a for a in run if a.startswith("--env")] == ["--env=HOME=/tmp", "--env=COLUMNS=1000000"]
    assert run[-2:] == ["modelscan", "scan"]
    assert output.monitor is not None


def test_program_timeout(tmp_path: Path) -> None:
    docker = FakeDocker({"run": subprocess.TimeoutExpired("docker", 1)})
    output = sandbox(docker, timeout_minutes=2).run_program(["modelaudit"], tmp_path)
    assert output.exit_code is None
    assert output.error == "timed out after 2 minutes"
    assert docker.find("kill")


def test_read_only_task_mounts_quarantine_read_only(tmp_path: Path) -> None:
    docker = FakeDocker()
    sandbox(docker).run_task({"task": "headers"}, tmp_path, False, read_only=True)
    assert f"--volume={tmp_path.resolve()}:/quarantine:ro" in docker.find("run")


def test_one_folder_of_a_read_only_quarantine_can_be_writable(tmp_path: Path) -> None:
    docker = FakeDocker()
    sandbox(docker).run_task(
        {"task": "rebuild"}, tmp_path, False, read_only=True, writable="rebuilt"
    )
    run = docker.find("run")
    quarantine = run.index(f"--volume={tmp_path.resolve()}:/quarantine:ro")
    rebuilt = run.index(f"--volume={(tmp_path / 'rebuilt').resolve()}:/quarantine/rebuilt:rw")
    assert quarantine < rebuilt  # the writable folder is mounted over the read-only one
    assert (tmp_path / "rebuilt").is_dir()


def test_as_root_the_writable_folder_goes_to_the_container_user(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """On a remote machine the agent is root and containers run as nobody: a folder it
    makes for the task must be nobody's, or the rebuild cannot write to it."""
    owners: list[tuple[str, int, int]] = []
    monkeypatch.setattr(os, "geteuid", lambda: 0, raising=False)
    monkeypatch.setattr(
        os,
        "lchown",
        lambda path, uid, gid: owners.append((Path(path).name, uid, gid)),
        raising=False,
    )
    DockerSandbox(SandboxConfig(dns=["192.168.1.1"]), run=FakeDocker(), uid=NOBODY).run_task(
        {"task": "rebuild"}, tmp_path, False, read_only=True, writable="rebuilt"
    )
    assert ("rebuilt", NOBODY, NOBODY) in owners


@pytest.mark.parametrize(
    ("read_only", "writable"), [(False, "rebuilt"), (True, "../x"), (True, "files/x")]
)
def test_a_writable_folder_needs_a_read_only_quarantine_and_a_plain_name(
    tmp_path: Path, read_only: bool, writable: str
) -> None:
    with pytest.raises(SandboxSetupError, match="only writable folder"):
        sandbox(FakeDocker()).run_task(
            {"task": "rebuild"}, tmp_path, False, read_only=read_only, writable=writable
        )


@pytest.mark.skipif(sys.platform == "win32", reason="no exec bits on Windows")
def test_clear_exec_bits(tmp_path: Path) -> None:
    (tmp_path / "files" / "sub").mkdir(parents=True)
    run = tmp_path / "files" / "sub" / "run.sh"
    run.write_text("#!/bin/sh\n", encoding="utf-8")
    run.chmod(0o4755)
    plain = tmp_path / "files" / "model.bin"
    plain.write_bytes(b"x")
    plain.chmod(0o640)
    link = tmp_path / "files" / "link"
    link.symlink_to(run)
    clear_exec_bits(tmp_path)
    assert run.stat().st_mode & 0o7777 == 0o644
    assert plain.stat().st_mode & 0o7777 == 0o640
    assert (tmp_path / "files" / "sub").stat().st_mode & 0o111
    assert link.is_symlink()


def test_clear_exec_bits_failure_is_a_setup_error(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    (tmp_path / "x").write_bytes(b"x")

    def refuse(self: Path, mode: int) -> None:
        raise PermissionError("no")

    monkeypatch.setattr(Path, "chmod", refuse)
    monkeypatch.setattr(stat, "S_IMODE", lambda mode: 0o755)
    with pytest.raises(SandboxSetupError, match="exec bits"):
        clear_exec_bits(tmp_path)


def test_an_interrupted_run_removes_its_container(tmp_path: Path) -> None:
    docker = FakeDocker({"run": KeyboardInterrupt()})
    with pytest.raises(KeyboardInterrupt):
        sandbox(docker).run_task({"task": "x"}, tmp_path, False)
    name = next(a for a in docker.find("run") if a.startswith("--name=")).removeprefix("--name=")
    assert ["rm", "-f", name] in [c[1:] for c in docker.calls]
