"""The remote sandbox: a fake machine runs the real agent against a local folder."""

import base64
import io
import json
import re
import tarfile
from collections.abc import Callable, Iterator, Sequence
from contextlib import contextmanager
from pathlib import Path
from typing import IO, Any, ClassVar

import pytest
from pydantic import ValidationError

from lazaret_ml.cli import _sandbox as real_cli_sandbox
from lazaret_ml.config import SandboxConfig, Secrets
from lazaret_ml.gpu.machine import GpuSetupError, Keys, Session, user_data
from lazaret_ml.sandbox import agent
from lazaret_ml.sandbox.docker import (
    Completed,
    ProgramOutput,
    SandboxSetupError,
    TaskOutput,
)
from lazaret_ml.sandbox.monitor import Event, MonitorReport
from lazaret_ml.sandbox.remote import (
    REMOTE_BASE,
    RUNSC_DEB_SHA256,
    RUNSC_RELEASE,
    RemoteSandbox,
    boot_script,
    extract,
    package_files_to_copy,
)

IMAGE = "ghcr.io/example/lazaret-worker@sha256:" + "a" * 64
REPO = Path(__file__).parents[1]


class FakeSandbox:
    """Stands in for DockerSandbox on the machine."""

    calls: ClassVar[list[dict[str, Any]]] = []

    def __init__(self, config: SandboxConfig) -> None:
        self.config = config

    def describe(self) -> str:
        return f"docker + gVisor, image {self.config.image}"

    def run_task(
        self,
        job: dict[str, Any],
        quarantine: Path,
        egress: bool,
        read_only: bool = False,
        writable: str | None = None,
    ) -> TaskOutput:
        FakeSandbox.calls.append(
            {"job": job, "egress": egress, "read_only": read_only, "writable": writable}
        )
        seen = sorted(
            p.relative_to(quarantine).as_posix() for p in quarantine.rglob("*") if p.is_file()
        )
        if job["task"] == "download":
            (quarantine / "files").mkdir(exist_ok=True)
            (quarantine / "files" / "model.safetensors").write_bytes(b"weights" * 1000)
            (quarantine / "files" / "config.json").write_text("{}")
        if job["task"] == "rebuild":
            (quarantine / "files" / "config.json").write_text('{"rebuilt": true}')
            (quarantine / "files" / "model.safetensors").unlink()
        monitor = MonitorReport(
            [Event("exec", "c1", "python", {"path": "/usr/bin/python"})], 0, [], 1
        )
        return TaskOutput({"ok": True, "seen": seen}, None, [], monitor, "c1", None)

    def run_program(
        self,
        command: list[str],
        quarantine: Path,
        env: dict[str, str] | None = None,
        tmpfs_mb: int = 1024,
    ) -> ProgramOutput:
        return ProgramOutput(0, " ".join(command), "", None, MonitorReport(), "c2")


class FakeMachine:
    """A machine reached over 'SSH': the quarantine lives in a local folder."""

    def __init__(self, root: Path) -> None:
        self.root = root
        self.sudo = ""
        self.commands: list[str] = []
        self.uploads: list[list[str]] = []
        self.fail_install = False

    def local(self, remote: str) -> Path:
        assert remote.startswith(REMOTE_BASE) or remote.startswith("/opt/")
        return self.root / remote.lstrip("/")

    def run(self, command: str, timeout: float) -> Completed:
        self.commands.append(command)
        if "pip install" in command:
            return Completed(
                1 if self.fail_install else 0, "", "no network" if self.fail_install else ""
            )
        match = re.match(r"echo (\S+) \| base64 -d \| .*lazaret_ml\.sandbox\.agent$", command)
        assert match, command
        request = json.loads(base64.b64decode(match.group(1)))
        if "quarantine" in request:
            request["quarantine"] = str(self.local(request["quarantine"]))
        try:
            reply = agent.handle(request, make=FakeSandbox)
        except SandboxSetupError as exc:
            reply = {"setup_error": str(exc)}
        return Completed(0, "boot noise\n" + agent.MARKER + json.dumps(reply) + "\n", "")

    def upload(
        self, files: Sequence[tuple[str, Path]], dest: str, timeout: float, as_root: bool = False
    ) -> None:
        self.uploads.append([name for name, _ in files])
        for name, path in files:
            target = self.local(dest) / name
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(path.read_bytes())

    def stream(self, command: str, consume: Callable[[IO[bytes]], None], timeout: float) -> None:
        match = re.match(r"echo (\S+) \| base64 -d \| tar -C (\S+) --null -T - -cf -$", command)
        assert match, command
        names = base64.b64decode(match.group(1)).decode().split("\0")
        buffer = io.BytesIO()
        with tarfile.open(fileobj=buffer, mode="w") as archive:
            for name in names:
                archive.add(self.local(match.group(2)) / name, arcname=name)
        buffer.seek(0)
        consume(buffer)


class Renter:
    def __init__(self, machine: FakeMachine, fail: str | None = None) -> None:
        self.machine = machine
        self.fail = fail
        self.created = 0
        self.destroyed = 0
        self.script = ""
        self.destroy_fails = False

    @contextmanager
    def __call__(
        self, machines: object, name: str, max_minutes: int, session: Session, script: str = ""
    ) -> Iterator[FakeMachine]:
        session.teardown = "no machine was created"
        if self.fail:
            raise GpuSetupError(self.fail)
        self.created += 1
        self.script = script
        session.teardown = "machine m-1"
        try:
            yield self.machine
        finally:
            self.destroyed += 1
            session.minutes = 3.0
            if self.destroy_fails:
                session.teardown_ok = False
                session.teardown = "machine m-1 may still be running: boom; destroy it by hand"
            else:
                session.teardown = "machine m-1 destroyed"


def make(tmp_path: Path, **config: Any) -> tuple[RemoteSandbox, FakeMachine, Renter]:
    FakeSandbox.calls = []
    machine = FakeMachine(tmp_path / "vm")
    renter = Renter(machine)
    settings = SandboxConfig(provider="digitalocean", image=IMAGE, **config)
    sandbox = RemoteSandbox(
        settings,
        Secrets(),
        log_path=tmp_path / "runs" / "gpu_sessions.jsonl",
        machines=lambda c, s: object(),  # type: ignore[arg-type,return-value]
        renter=renter,  # type: ignore[arg-type]
    )
    return sandbox, machine, renter


def test_the_quarantine_goes_both_ways(tmp_path: Path) -> None:
    sandbox, machine, renter = make(tmp_path)
    quarantine = tmp_path / "run" / "quarantine"
    assert "fresh remote machine" in sandbox.describe()
    assert "digitalocean" not in sandbox.describe()

    out = sandbox.run_task({"task": "download"}, quarantine, egress=True)
    assert out.result == {"ok": True, "seen": []}
    assert out.monitor is not None and out.monitor.events[0].detail["path"] == "/usr/bin/python"
    assert (quarantine / "files" / "model.safetensors").read_bytes() == b"weights" * 1000

    # A file this machine adds (a gated file the host fetched) goes up before the next task.
    (quarantine / "files" / "tokenizer.json").write_text("{}")
    out = sandbox.run_task({"task": "scan"}, quarantine, egress=False, read_only=True)
    assert "files/tokenizer.json" in out.result["seen"]  # type: ignore[index]
    assert machine.uploads[-1] == ["files/tokenizer.json"]  # only what changed

    # Changes and deletions on the machine come back, also from a task that may write
    # only one folder.
    sandbox.run_task(
        {"task": "rebuild"}, quarantine, egress=False, read_only=True, writable="rebuilt"
    )
    assert FakeSandbox.calls[-1]["writable"] == "rebuilt"
    assert (quarantine / "files" / "config.json").read_text() == '{"rebuilt": true}'
    assert not (quarantine / "files" / "model.safetensors").exists()

    # A file deleted here is deleted there.
    (quarantine / "files" / "tokenizer.json").unlink()
    out = sandbox.run_task({"task": "scan"}, quarantine, egress=False, read_only=True)
    assert "files/tokenizer.json" not in out.result["seen"]  # type: ignore[index]

    assert sandbox.close() is None
    assert renter.created == 1 and renter.destroyed == 1
    entry = json.loads((tmp_path / "runs" / "gpu_sessions.jsonl").read_text())
    assert entry["kind"] == "sandbox" and entry["provider"] == "digitalocean"
    assert entry["teardown_ok"] is True


def test_one_machine_per_command(tmp_path: Path) -> None:
    sandbox, _, renter = make(tmp_path)
    sandbox.describe()
    sandbox.run_program(["modelscan", "-p", "/quarantine"], tmp_path / "q")
    sandbox.run_task({"task": "selftest"}, tmp_path / "q", egress=False)
    assert renter.created == 1
    sandbox.close()
    sandbox.close()
    assert renter.destroyed == 1


def test_programs_run_on_the_machine(tmp_path: Path) -> None:
    sandbox, _, _ = make(tmp_path)
    out = sandbox.run_program(["modelscan", "-p", "/quarantine"], tmp_path / "q")
    assert out.exit_code == 0 and out.stdout == "modelscan -p /quarantine"
    sandbox.close()


def test_an_unpinned_image_creates_no_machine(tmp_path: Path) -> None:
    machine = FakeMachine(tmp_path / "vm")
    renter = Renter(machine)
    sandbox = RemoteSandbox(
        SandboxConfig(provider="digitalocean"),
        Secrets(),
        machines=lambda c, s: object(),  # type: ignore[arg-type,return-value]
        renter=renter,  # type: ignore[arg-type]
    )
    sandbox.image = "lazaret-worker:0.0.0"
    with pytest.raises(SandboxSetupError, match="pinned by digest"):
        sandbox.describe()
    assert renter.created == 0


def test_a_failed_setup_destroys_the_machine_and_is_not_retried(tmp_path: Path) -> None:
    sandbox, machine, renter = make(tmp_path)
    machine.fail_install = True
    with pytest.raises(SandboxSetupError, match="cannot install the agent"):
        sandbox.describe()
    assert renter.destroyed == 1
    with pytest.raises(SandboxSetupError, match="remote sandbox"):
        sandbox.run_task({"task": "selftest"}, tmp_path / "q", egress=False)
    assert renter.created == 1


def test_a_machine_that_cannot_be_created_is_a_setup_failure(tmp_path: Path) -> None:
    sandbox, machine, _ = make(tmp_path)
    sandbox._renter = Renter(machine, fail="cannot create the machine: quota")  # type: ignore[assignment]
    with pytest.raises(SandboxSetupError, match="quota"):
        sandbox.run_task({"task": "download"}, tmp_path / "q", egress=True)
    assert sandbox.close() is None


def test_a_teardown_failure_is_reported(tmp_path: Path) -> None:
    sandbox, _, renter = make(tmp_path)
    renter.destroy_fails = True
    sandbox.describe()
    warning = sandbox.close()
    assert warning is not None and "destroy it by hand" in warning
    entry = json.loads((tmp_path / "runs" / "gpu_sessions.jsonl").read_text())
    assert entry["teardown_ok"] is False


def test_the_machine_gets_no_secrets(tmp_path: Path) -> None:
    sandbox, machine, renter = make(tmp_path)
    sandbox.secrets = Secrets({"HF_TOKEN": "hf_secret", "DIGITALOCEAN_TOKEN": "dop_secret"})
    sandbox.run_task({"task": "download"}, tmp_path / "q", egress=True)
    sent = renter.script + "".join(machine.commands)
    for command in machine.commands:
        match = re.match(r"echo (\S+) \|", command)
        if match:
            sent += base64.b64decode(match.group(1)).decode()
    assert "hf_secret" not in sent and "dop_secret" not in sent
    sandbox.close()


def test_the_boot_script_sets_up_the_monitored_sandbox(tmp_path: Path) -> None:
    trace = (REPO / "src" / "lazaret_ml" / "data" / "gvisor-trace.json").read_text()
    script = boot_script(240, trace)
    assert "shutdown -h +240" in script
    assert f"pool/{RUNSC_RELEASE}/binary-amd64/runsc.deb" in script
    assert f'echo "{RUNSC_DEB_SHA256}  /tmp/runsc.deb" | sha256sum -c -' in script
    assert "apt-get install -y -q /tmp/runsc.deb" in script
    assert "gvisor.list" not in script  # never the moving apt channel
    assert "runsc install -download-sidecars=NEVER -- --directfs=false" in script
    assert (
        "runsc install -download-sidecars=NEVER --runtime=runsc-monitor -- --directfs=false "
        "--pod-init-config=" in script
    )
    assert script.index("sha256sum -c") < script.index("apt-get install -y -q /tmp/runsc.deb")
    assert json.loads(script.split("<<'LAZARET_EOF'\n")[1].split("\nLAZARET_EOF")[0]) == json.loads(
        trace
    )
    keys = Keys(tmp_path, tmp_path / "login", "ssh-ed25519 L", "PRIVATE", "ssh-ed25519 H")
    cloud = json.loads(user_data(keys, 240, script).split("\n", 1)[1])
    assert cloud["write_files"][0]["content"] == script


def test_the_packaged_trace_config_matches_the_script_copy() -> None:
    packaged = (REPO / "src" / "lazaret_ml" / "data" / "gvisor-trace.json").read_text()
    assert json.loads(packaged) == json.loads((REPO / "scripts" / "gvisor-trace.json").read_text())


def test_the_agent_copy_leaves_out_caches() -> None:
    names = [name for name, _ in package_files_to_copy(REPO / "src" / "lazaret_ml")]
    assert "lazaret_ml/sandbox/agent.py" in names
    assert not any("__pycache__" in name or name.endswith(".pyc") for name in names)


def test_remote_config_rules() -> None:
    with pytest.raises(ValidationError, match="security_group_id"):
        SandboxConfig(provider="aws")
    with pytest.raises(ValidationError, match="pinned by digest"):
        SandboxConfig(provider="digitalocean", image="lazaret-worker:1.0")
    assert SandboxConfig().provider == "local"


# -- what comes back from the machine ---------------------------------------------------


def tar_of(entries: list[tarfile.TarInfo], data: dict[str, bytes]) -> io.BytesIO:
    buffer = io.BytesIO()
    with tarfile.open(fileobj=buffer, mode="w") as archive:
        for info in entries:
            body = data.get(info.name)
            archive.addfile(info, io.BytesIO(body) if body is not None else None)
    buffer.seek(0)
    return buffer


def regular(name: str, body: bytes) -> tarfile.TarInfo:
    info = tarfile.TarInfo(name)
    info.size = len(body)
    return info


def expected(body: bytes) -> tuple[int, str]:
    import hashlib

    return (len(body), hashlib.sha256(body).hexdigest())


def test_extract_takes_only_what_was_asked_for(tmp_path: Path) -> None:
    body = b"tensor bytes"
    extract(
        tar_of([regular("files/a.bin", body)], {"files/a.bin": body}),
        {"files/a.bin": expected(body)},
        tmp_path,
    )
    assert (tmp_path / "files" / "a.bin").read_bytes() == body

    with pytest.raises(SandboxSetupError, match="unexpected entry"):
        extract(
            tar_of([regular("files/b.bin", body)], {"files/b.bin": body}),
            {"files/a.bin": expected(body)},
            tmp_path,
        )


def test_extract_refuses_links_and_escapes(tmp_path: Path) -> None:
    link = tarfile.TarInfo("files/a.bin")
    link.type = tarfile.SYMTYPE
    link.linkname = "/etc/passwd"
    with pytest.raises(SandboxSetupError, match="unexpected entry"):
        extract(tar_of([link], {}), {"files/a.bin": expected(b"x")}, tmp_path)
    with pytest.raises(SandboxSetupError, match="unsafe file name"):
        extract(
            tar_of([regular("../out.bin", b"x")], {"../out.bin": b"x"}),
            {"../out.bin": expected(b"x")},
            tmp_path,
        )
    assert not (tmp_path.parent / "out.bin").exists()


def test_extract_checks_every_hash(tmp_path: Path) -> None:
    with pytest.raises(SandboxSetupError, match="changed on the way back"):
        extract(
            tar_of([regular("a.bin", b"evil")], {"a.bin": b"evil"}),
            {"a.bin": expected(b"good")},
            tmp_path,
        )
    assert not (tmp_path / "a.bin").exists()
    with pytest.raises(SandboxSetupError, match="did not send"):
        extract(tar_of([], {}), {"a.bin": expected(b"good")}, tmp_path)


def test_extract_fails_when_the_copy_is_cut_off(tmp_path: Path) -> None:
    body = b"tensor bytes" * 4096
    whole = tar_of([regular("a.bin", body)], {"a.bin": body}).read()
    for cut in (100, 600, len(body) // 2):
        with pytest.raises(SandboxSetupError, match="cut off"):
            extract(io.BytesIO(whole[:cut]), {"a.bin": expected(body)}, tmp_path)
        assert list(tmp_path.iterdir()) == []


@pytest.mark.parametrize("name", ["", "/etc/x", "a/../b", "./a", "a//b", "a\\b", "a/"])
def test_unsafe_names_are_refused(name: str) -> None:
    with pytest.raises(SandboxSetupError):
        agent.safe_name(name)


def test_the_agent_answers_on_one_marked_line(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    request = {"op": "nonsense", "config": {}, "quarantine": str(tmp_path / "q")}
    monkeypatch.setattr("sys.stdin", io.StringIO(json.dumps(request)))
    assert agent.main() == 0
    line = capsys.readouterr().out.strip()
    assert line.startswith(agent.MARKER)
    assert "unknown request" in json.loads(line[len(agent.MARKER) :])["setup_error"]


def test_the_agent_listing_caches_hashes(tmp_path: Path) -> None:
    quarantine = tmp_path / "q"
    (quarantine / "files").mkdir(parents=True)
    (quarantine / "files" / "a.bin").write_bytes(b"abc")
    first = agent.listing(quarantine)
    assert first == {"files/a.bin": [3, expected(b"abc")[1]]}
    assert (
        json.loads((tmp_path / "q.hashes.json").read_text())["files/a.bin"][2]
        == first["files/a.bin"][1]
    )
    assert agent.listing(quarantine) == first


def test_the_cli_picks_the_remote_sandbox(tmp_path: Path) -> None:
    from lazaret_ml.config import Config, Settings
    from test_promote import config_for

    data = config_for(tmp_path, None).model_dump(mode="json")
    data["sandbox"] = {"provider": "digitalocean", "image": IMAGE}
    settings = Settings(Config.model_validate(data), Secrets(), tmp_path / "lazaret.yaml")
    # conftest swaps cli._sandbox for a fake; this is the real one, taken at import.
    sandbox = real_cli_sandbox(settings)
    assert isinstance(sandbox, RemoteSandbox)
    assert sandbox.log_path == tmp_path / "runs" / "gpu_sessions.jsonl"
