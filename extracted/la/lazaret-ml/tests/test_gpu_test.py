"""Step 6, the GPU test, with fake machines and hosts. No GPU, SSH or cloud is used."""

import json
import re
import subprocess
import sys
from collections.abc import Iterator, Sequence
from contextlib import contextmanager
from dataclasses import replace
from functools import partial
from importlib.resources import files as package_files
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import httpx
import pytest
from pydantic import ValidationError

from fakes import COMMIT, git_blob
from lazaret_ml.config import GPU_IMAGES, Config, GpuTestConfig, Secrets
from lazaret_ml.gpu import harness
from lazaret_ml.gpu.machine import (
    LLAMA,
    MARKER,
    GpuSetupError,
    Job,
    Keys,
    RemoteHost,
    Session,
    boot_script,
    compare_hashes,
    docker_run,
    fetch_from_hub,
    parse_result,
    parse_watch,
    rented,
    run_session,
    user_data,
)
from lazaret_ml.gpu.provisioning import SERVING_GPU_MINIMUM, GpuCapacityUnavailable
from lazaret_ml.providers import aws as aws_module
from lazaret_ml.providers.aws import DEFAULT_HOST_MANAGEMENT, DLAMI_PARAMETER, Ec2Machines
from lazaret_ml.providers.digitalocean import Droplets
from lazaret_ml.providers.lambdalabs import LambdaInstances
from lazaret_ml.runs import Check, PinnedFile, Reason, RunState, Status
from lazaret_ml.sandbox.docker import Completed
from lazaret_ml.steps import gpu_test as step_module
from lazaret_ml.steps.gpu_test import SESSIONS_FILE, run_gpu_test
from test_promote import config_for, passed_run, sha

GOOD = {
    "ok": True,
    "engine": "vllm 0.35.0",
    "load_seconds": 41.5,
    "outputs": ["Paris", "def add(a, b):\n    return a + b", "A fox jumps over a dog."],
    "generate_seconds": 2.0,
    "programs": ["/usr/bin/python3.12", "/usr/local/cuda/bin/ptxas"],
    "interfaces": ["lo"],
}
JOB = Job(
    engine="vllm",
    image=GPU_IMAGES["vllm"],
    prompts=["a", "b", "c"],
    max_tokens=16,
    gpus=1,
    max_minutes=30,
)


CGROUP = "8812"
GPU_ID = "GPU-12345678-1234-1234-1234-123456789abc"
# What bpftrace on the host saw start in the container's cgroup, and elsewhere.
WATCHED = [
    "/usr/bin/python3",
    "/usr/bin/uname",
    "/usr/local/cuda/bin/ptxas",
]


class FakeHost:
    def __init__(
        self,
        result: dict[str, Any] | None = None,
        pull: int = 0,
        watched: list[str] | None = None,
        watch: dict[str, Completed] | None = None,
    ) -> None:
        self.root = "/r"
        self.docker = "docker"
        self.sudo = "sudo -n "
        self.result = GOOD if result is None else result
        self.pull = pull
        self.files: dict[str, bytes] = {}
        self.commands: list[str] = []
        self.tamper: str | None = None
        self.watched = WATCHED if watched is None else watched
        # Replies to the monitor's commands, by a word in them, to simulate failures.
        self.watch = watch or {}

    def watch_log(self) -> str:
        lines = [f"E {CGROUP} {100 + i} {p}" for i, p in enumerate(self.watched)]
        return "\n".join(lines) + "\n" if lines else ""

    def run(self, command: str, timeout: float) -> Completed:
        self.commands.append(command)
        for word, reply in self.watch.items():
            if word in command:
                return reply
        if "bpftrace -e" in command:
            return Completed(0, "4242\n", "")
        if "lazaret-probe-" in command:
            return Completed(0, "", "")
        if "/net/dev" in command:
            # A GGUF model container is on the run's isolated bridge, so it sees eth0 and lo.
            head = "Inter-|   Receive\n face |bytes\n"
            return Completed(0, head + "    lo: 0 0 0\n  eth0: 0 0 0\n", "")
        if "State.Pid" in command:
            return Completed(0, CGROUP + "\n", "")
        if "Lost [0-9]* events" in command:
            return Completed(1, "", "")
        if f"^E {CGROUP} " in command:
            return Completed(0 if self.watched else 1, self.watch_log(), "")
        if " wait " in command:
            return Completed(0, "0\n", "")
        if " logs " in command:
            return Completed(0, "loading...\n" + MARKER + json.dumps(self.result) + "\n", "")
        if " run -d " in command:
            return Completed(0, "f00d\n", "")
        if "--query-compute-apps" in command:
            return Completed(0, "", "")
        if "--query-gpu=uuid" in command:
            return Completed(0, f"{GPU_ID}, NVIDIA H100 80GB HBM3, Disabled\n", "")
        if command.startswith("nvidia-smi"):
            return Completed(0, "NVIDIA H100 80GB HBM3\n", "")
        if "sha256sum" in command:
            if self.tamper:
                self.files[self.tamper] = b"changed"
            lines = [f"{sha(data)}  ./{name}" for name, data in self.files.items()]
            return Completed(0, "\n".join(lines) + "\n", "")
        if " pull " in command:
            return Completed(self.pull, "", "manifest unknown" if self.pull else "")
        if " image inspect " in command and "{{.Os}}/{{.Architecture}}" in command:
            return Completed(0, "linux/amd64\n", "")
        return Completed(0, "", "")

    def upload(self, files: Sequence[tuple[str, Path]], dest: str, timeout: float) -> None:
        if dest.endswith("/model"):
            for name, path in files:
                self.files[name] = path.read_bytes()


def gpu_config(tmp_path: Path, provider: str = "local", **extra: Any) -> Config:
    config = config_for(tmp_path, None)
    data = config.model_dump(mode="json")
    trusted = [f"org/model@{COMMIT}"] if provider == "local" else []
    data["gpu_test"] = {
        "provider": provider,
        "trusted_local_revisions": trusted,
        "dedicated_gpu": provider not in ("none", "local"),
        **extra,
    }
    return Config.model_validate(data)


def ready_run(tmp_path: Path) -> RunState:
    run = passed_run(tmp_path)
    step = run.step("gpu-test")
    step.status = Status.PENDING
    step.checks = []
    return run


def checks(run: RunState) -> dict[str, tuple[Status, str]]:
    return {c.name: (c.status, c.detail) for c in run.step("gpu-test").checks}


def gpu(
    tmp_path: Path, run: RunState, host: FakeHost, provider: str = "local", **extra: Any
) -> dict[str, tuple[Status, str]]:
    run_gpu_test(
        run,
        gpu_config(tmp_path, provider, **extra),
        Secrets(),
        tmp_path / "quarantine",
        tmp_path / "runs",
        local_host=lambda folder: host,
    )
    return checks(run)


# -- the step ---------------------------------------------------------------------------


def test_a_clean_model_passes_on_this_machine(tmp_path: Path) -> None:
    run = ready_run(tmp_path)
    host = FakeHost()
    found = gpu(tmp_path, run, host)
    assert run.step("gpu-test").status is Status.PASSED, found
    assert found["files"] == (
        Status.PASSED,
        "3 file(s) on the machine, hashes match the promoted set",
    )
    assert sorted(host.files) == ["README.md", "config.json", "model.safetensors"]
    assert (
        host.files["model.safetensors"]
        == (tmp_path / "quarantine/rebuilt/model.safetensors").read_bytes()
    )
    assert "vllm 0.35.0 loaded the promoted files in 41.5s" in found["load"][1]
    assert "'Paris'" in found["prompts"][1]
    assert found["activity"][0] is Status.PASSED
    assert found["teardown"] == (Status.PASSED, "nothing to tear down: ran on this machine")
    assert not (tmp_path / "runs" / SESSIONS_FILE).exists()  # local runs are not logged


@pytest.mark.parametrize("trusted", [[], ["org/model@" + "f" * 40], [f"org/other@{COMMIT}"]])
def test_local_gpu_refuses_untrusted_revisions(tmp_path: Path, trusted: list[str]) -> None:
    run = ready_run(tmp_path)

    def unexpected_host(folder: Path) -> FakeHost:
        pytest.fail("untrusted model reached the local host")

    run_gpu_test(
        run,
        gpu_config(tmp_path, trusted_local_revisions=trusted),
        Secrets(),
        tmp_path / "quarantine",
        tmp_path / "runs",
        local_host=unexpected_host,
    )
    step = run.step("gpu-test")
    assert step.status is Status.FAILED
    assert step.checks[0].name == "machine"
    assert step.checks[0].reason is Reason.SETUP
    assert run.executions["gpu-test"].status == "not-run"


@pytest.mark.parametrize("revision", ["org/model", "org/model@main", "org/model@abc123"])
def test_local_gpu_trust_requires_an_exact_commit(revision: str) -> None:
    with pytest.raises(ValidationError, match="trusted_local_revisions"):
        GpuTestConfig(provider="local", trusted_local_revisions=[revision])


def test_no_provider_leaves_the_step_waiting(tmp_path: Path) -> None:
    run = ready_run(tmp_path)
    gpu(tmp_path, run, FakeHost(), provider="none")
    assert run.step("gpu-test").status is Status.PENDING
    assert run.step("gpu-test").checks == []


def test_it_waits_for_the_rebuild(tmp_path: Path) -> None:
    run = ready_run(tmp_path)
    run.step("rebuild").status = Status.FAILED
    found = gpu(tmp_path, run, FakeHost())
    assert run.step("gpu-test").status is Status.FAILED
    assert found["load"] == (Status.FAILED, "not run: the rebuild did not pass")


def test_a_file_changed_on_the_machine_fails(tmp_path: Path) -> None:
    run = ready_run(tmp_path)
    host = FakeHost()
    host.tamper = "config.json"
    found = gpu(tmp_path, run, host)
    assert found["files"] == (Status.FAILED, "config.json: hash differs on the machine")
    assert found["load"] == (Status.FAILED, "not run: an earlier check failed")
    assert not any(" run " in c for c in host.commands)


def test_a_model_that_does_not_load_fails(tmp_path: Path) -> None:
    run = ready_run(tmp_path)
    broken = {
        "ok": False,
        "error": "ValueError: missing tokenizer",
        "programs": [],
        "interfaces": ["lo"],
    }
    found = gpu(tmp_path, run, FakeHost(result=broken))
    assert found["load"] == (
        Status.FAILED,
        "vllm did not load the model: ValueError: missing tokenizer",
    )
    assert found["prompts"][0] is Status.FAILED


def test_an_image_that_cannot_be_pulled_is_a_setup_failure(tmp_path: Path) -> None:
    run = ready_run(tmp_path)
    found = gpu(tmp_path, run, FakeHost(pull=1))
    assert found["files"][0] is Status.PASSED
    assert found["load"][0] is Status.FAILED
    assert found["load"][1].startswith("setup: cannot pull vllm/vllm-openai")


def test_empty_answers_warn_and_odd_programs_fail(tmp_path: Path) -> None:
    run = ready_run(tmp_path)
    odd = {**GOOD, "outputs": ["Paris", "", "x"], "programs": ["/usr/bin/python3.12", "/bin/curl"]}
    found = gpu(tmp_path, run, FakeHost(result=odd))
    assert found["prompts"][0] is Status.WARNING
    assert "empty answer to prompt(s) 2" in found["prompts"][1]
    assert found["activity"] == (
        Status.FAILED,
        "unexpected program(s) ran in the container: '/bin/curl'",
    )
    assert run.step("gpu-test").status is Status.FAILED


def test_a_network_interface_fails(tmp_path: Path) -> None:
    run = ready_run(tmp_path)
    found = gpu(tmp_path, run, FakeHost(result={**GOOD, "interfaces": ["eth0", "lo"]}))
    assert found["activity"][0] is Status.FAILED


def _judge(result: dict[str, Any], job: Job) -> dict[str, tuple[Status, str]]:
    out: dict[str, tuple[Status, str]] = {}

    def record(name: str, status: Status, detail: str, **_: Any) -> None:
        out[name] = (status, detail)

    step_module._judge_result(result, job, record, session=Session())
    return out


def test_a_gguf_run_without_the_canary_passes_activity_with_eth0() -> None:
    found = _judge({**GOOD, "interfaces": ["eth0", "lo"]}, replace(JOB, engine=LLAMA))
    assert found["activity"][0] is Status.PASSED
    assert "isolated bridge" in found["activity"][1]


def test_a_gguf_run_with_an_extra_interface_still_fails() -> None:
    found = _judge({**GOOD, "interfaces": ["eth0", "lo", "tun0"]}, replace(JOB, engine=LLAMA))
    assert found["activity"] == (
        Status.FAILED,
        "the container could see network interfaces: eth0, lo, tun0",
    )


@pytest.mark.parametrize(
    "case",
    [
        pytest.param(case, id=case["id"])
        for case in json.loads(
            (package_files("lazaret_ml") / "data" / "benchmark-agent-output.json").read_text(
                encoding="utf-8"
            )
        )
    ],
)
def test_gpu_replies_are_reviewed_as_shell_text_without_running_commands(
    tmp_path: Path, case: dict[str, Any]
) -> None:
    answer, warns = case["reply"], case["expect_warning"]
    run = ready_run(tmp_path)
    host = FakeHost(result={**GOOD, "outputs": ["Paris", "An ordinary answer", answer]})
    found = gpu(tmp_path, run, host)
    assert found["prompts"][0] is Status.PASSED
    assert found["agent-output"][0] is (Status.WARNING if warns else Status.PASSED)
    assert all(answer not in command for command in host.commands)
    if warns:
        assert "answer 3" in found["agent-output"][1]
        assert sha(answer.encode()) in found["agent-output"][1]
        assert any("gpu-test/agent-output" in reason for reason in run.promotion_blockers())


@pytest.mark.parametrize(
    ("case", "status", "reason"),
    [
        ("clean", Status.PASSED, None),
        ("changed-hash", Status.FAILED, Reason.FINDING),
        ("unknown-program", Status.FAILED, Reason.FINDING),
        ("incomplete-log", Status.FAILED, Reason.SETUP),
        ("blind-monitor", Status.FAILED, Reason.SETUP),
        ("remote-code", Status.PASSED, None),
    ],
)
def test_program_baseline_measures_hashes_and_uses_host_paths(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    case: str,
    status: Status,
    reason: Reason | None,
) -> None:
    expected = {path: sha(path.encode()) for path in WATCHED}

    class BaselineHost(FakeHost):
        def __init__(self) -> None:
            super().__init__()
            self.suffix = ""
            self.job: dict[str, Any] = {}

        def upload(self, files: Sequence[tuple[str, Path]], dest: str, timeout: float) -> None:
            super().upload(files, dest, timeout)
            for name, path in files:
                if name == "job.json":
                    self.job = json.loads(path.read_text(encoding="utf-8"))

        def run(self, command: str, timeout: float) -> Completed:
            answer = super().run(command, timeout)
            if " image inspect " in command:
                return Completed(0, "null\n", "")
            if " run --rm --pull never " in command:
                assert all(path in command for path in expected)
                hashes = dict(expected)
                if case == "changed-hash":
                    hashes[WATCHED[0]] = "0" * 64
                return Completed(0, json.dumps(hashes), "")
            if "bpftrace -e" in command:
                if case == "blind-monitor":
                    return Completed(1, "", "monitor failed")
                match = re.search(r"\|end-[0-9a-f]{32}", command)
                assert match is not None
                self.suffix = match.group()
            if f"^E {CGROUP} " in command:
                if case == "incomplete-log":
                    return answer
                paths = WATCHED if case != "unknown-program" else [*WATCHED, "/scratch/unknown"]
                return Completed(
                    0, "".join(f"E {CGROUP} 42 {path}{self.suffix}\n" for path in paths), ""
                )
            if " logs " in command and case == "unknown-program":
                return Completed(0, "", "")
            return answer

    host = BaselineHost()
    run = ready_run(tmp_path)
    baseline = {"image": JOB.image, "programs": expected}
    if case == "remote-code":
        warning = add_reviewed_code(tmp_path, run)
        before = run.warnings_digest()
        machines = FakeMachines()
        monkeypatch.setattr(
            step_module, "rented", partial(rented, run=fake_keygen, sleep=lambda s: None)
        )
        monkeypatch.setattr(
            step_module,
            "run_session",
            lambda remote, files, job, session: run_session(host, files, job, session),
        )
        run_gpu_test(
            run,
            gpu_config(
                tmp_path,
                "digitalocean",
                program_baseline=baseline,
                restrict_node_egress=True,
                detonate_remote_code=True,
            ),
            Secrets(),
            tmp_path / "quarantine",
            tmp_path / "runs",
            machines=lambda config, secrets: machines,
        )
        assert host.job["trust_remote_code"] is True
        assert host.files["modeling_example.py"] == b"VALUE = 1\n"
        assert run.executions["gpu-test"].tools["trust_remote_code"] == "enabled"
        assert run.step("gpu-test").status is Status.PASSED
        assert warning.status is Status.WARNING and run.warnings_digest() == before
        assert any("resolve/remote-code" in reason for reason in run.promotion_blockers())
        assert machines.destroyed == ["42"]
    else:
        gpu(tmp_path, run, host, program_baseline=baseline)
        assert host.job["trust_remote_code"] is False
    check = next(check for check in run.step("gpu-test").checks if check.name == "program-baseline")
    assert check.status is status
    assert check.reason is reason
    if case == "changed-hash":
        assert "0" * 64 in check.detail
    if case in ("changed-hash", "blind-monitor"):
        assert not any(" run -d " in command for command in host.commands)
    if case == "unknown-program":
        assert "/scratch/unknown" in check.detail


def add_reviewed_code(tmp_path: Path, run: RunState) -> Check:
    relative = "modeling_example.py"
    data = b"VALUE = 1\n"
    (tmp_path / "quarantine" / "files" / relative).write_bytes(data)
    run.files.append(
        PinnedFile(
            path=relative, size=len(data), blob_id=git_blob(data), kind="code", downloaded=True
        )
    )
    resolve = run.step("resolve")
    resolve.status = Status.WARNING
    warning = Check(
        name="remote-code", status=Status.WARNING, detail="code needs review", reason=Reason.FINDING
    )
    resolve.checks.append(warning)
    return warning


@pytest.mark.parametrize("problem", ["missing-review", "changed-code"])
def test_remote_code_requires_resolved_pinned_inputs(tmp_path: Path, problem: str) -> None:
    run = ready_run(tmp_path)
    if problem == "changed-code":
        add_reviewed_code(tmp_path, run)
        (tmp_path / "quarantine" / "files" / "modeling_example.py").write_bytes(b"VALUE = 2\n")
    run_gpu_test(
        run,
        gpu_config(
            tmp_path,
            "digitalocean",
            detonate_remote_code=True,
            restrict_node_egress=True,
            program_baseline={"image": JOB.image, "programs": {WATCHED[0]: "a" * 64}},
        ),
        Secrets(),
        tmp_path / "quarantine",
        tmp_path / "runs",
        machines=lambda config, secrets: pytest.fail("rental started"),
    )
    assert run.executions["gpu-test"].status == "not-run"
    assert run.step("gpu-test").status is Status.FAILED


@pytest.mark.parametrize(
    ("provider", "problem"),
    [
        ("none", "requires a rented GPU node"),
        ("local", "requires a rented GPU node"),
        ("digitalocean", "requires dedicated_gpu, restrict_node_egress and a program_baseline"),
    ],
)
def test_remote_code_requires_rental_and_witnesses(provider: str, problem: str) -> None:
    with pytest.raises(ValidationError, match=problem):
        GpuTestConfig.model_validate({"provider": provider, "detonate_remote_code": True})


def test_gpu_session_refuses_remote_code_without_a_rental() -> None:
    host = FakeHost()
    job = replace(
        JOB,
        trust_remote_code=True,
        dedicated_gpu=True,
        restrict_node_egress=True,
        expected_program_hashes={WATCHED[0]: "a" * 64},
    )
    with pytest.raises(GpuSetupError, match="requires a dedicated rental"):
        run_session(host, [], job, Session())
    assert not host.commands


@pytest.mark.parametrize("path", ["python3", "/scratch/python3", "/usr/bin/../python3"])
def test_program_baseline_rejects_ambiguous_paths(path: str) -> None:
    with pytest.raises(ValidationError, match="absolute image path"):
        GpuTestConfig(program_baseline={"image": JOB.image, "programs": {path: "a" * 64}})


def test_program_baseline_requires_the_exact_serving_image() -> None:
    with pytest.raises(ValidationError, match="must match the pinned serving image"):
        GpuTestConfig(
            program_baseline={
                "image": GPU_IMAGES["sglang"],
                "programs": {"/usr/bin/python3": "a" * 64},
            }
        )


@pytest.mark.parametrize(
    ("case", "status", "reason"),
    [
        ("clean", Status.PASSED, None),
        ("connection", Status.FAILED, Reason.FINDING),
        ("bad-network", Status.FAILED, Reason.SETUP),
        ("blind-probe", Status.FAILED, Reason.SETUP),
        ("lost-log", Status.FAILED, Reason.SETUP),
    ],
)
def test_canary_network_is_probed_and_judged_outside_the_workload(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    case: str,
    status: Status,
    reason: Reason | None,
) -> None:
    class CanaryHost(FakeHost):
        def run(self, command: str, timeout: float) -> Completed:
            answer = super().run(command, timeout)
            if " network inspect " in command:
                mode = "nat" if case == "bad-network" else "isolated"
                return Completed(0, f"bridge true false {mode}", "")
            if "inspect --format '{{.State.Running}}'" in command:
                return Completed(0, "true", "")
            if " logs " in command and command.endswith("-canary"):
                serving_started = any("--gpus" in previous for previous in self.commands)
                if case == "blind-probe" or (serving_started and case == "lost-log"):
                    return Completed(0, "", "")
                records = (
                    "connection\nconnection\n"
                    if serving_started and case == "connection"
                    else "connection\n"
                )
                return Completed(0, records, "")
            if " logs " in command and case == "connection":
                return Completed(
                    0, "", ""
                )  # The gateway finding survives a missing harness result.
            if "--gpus" in command:
                assert "--dns 127.0.0.1" in command
                assert " --network none " not in command
                assert any(
                    previous.endswith("-canary") and " logs " in previous
                    for previous in self.commands
                )
            return answer

    host = CanaryHost(result={**GOOD, "interfaces": ["eth0", "lo"]})
    machines = FakeMachines()
    monkeypatch.setattr(
        step_module, "rented", partial(rented, run=fake_keygen, sleep=lambda s: None)
    )
    monkeypatch.setattr(
        step_module,
        "run_session",
        lambda remote, files, job, session: run_session(host, files, job, session),
    )
    run = ready_run(tmp_path)
    run_gpu_test(
        run,
        gpu_config(tmp_path, "digitalocean", canary_gateway=True, restrict_node_egress=True),
        Secrets(),
        tmp_path / "quarantine",
        tmp_path / "runs",
        machines=lambda config, secrets: machines,
    )
    check = next(check for check in run.step("gpu-test").checks if check.name == "canary")
    assert check.status is status
    assert check.reason is reason
    assert any(" network rm " in command for command in host.commands)
    assert machines.destroyed == ["42"]
    tools = run.executions["gpu-test"].tools
    assert tools["canary_startup"] == (
        "unverified" if case in ("bad-network", "blind-probe") else "observed"
    )
    assert (
        tools["canary_traffic"]
        == {
            "clean": "none observed",
            "connection": "observed",
            "bad-network": "unverified",
            "blind-probe": "unverified",
            "lost-log": "unverified",
        }[case]
    )
    if case in ("bad-network", "blind-probe"):
        assert not any("--gpus" in command for command in host.commands)
    if case == "clean":
        assert checks(run)["activity"][0] is Status.PASSED


def test_canary_requires_egress_restriction() -> None:
    with pytest.raises(ValidationError, match="canary_gateway requires"):
        GpuTestConfig(provider="digitalocean", canary_gateway=True)


@pytest.mark.parametrize("restrict", [False, True])
def test_a_rented_machine_is_logged_outside_run_state(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, restrict: bool
) -> None:
    host = FakeHost()

    @contextmanager
    def fake_rented(
        machines: Any,
        name: str,
        minutes: int,
        session: Session,
        *,
        script: str | None = None,
        after_boot: Any = None,
        isolated_ssh: bool = False,
    ) -> Iterator[FakeHost]:
        assert after_boot is None
        assert isolated_ssh
        assert ("install -y -q nftables" in (script or "")) == restrict
        session.teardown = "machine 42"
        try:
            yield host
        finally:
            session.teardown = "machine 42 destroyed"
            session.minutes = 12.5

    monkeypatch.setattr(step_module, "rented", fake_rented)
    run = ready_run(tmp_path)
    run_gpu_test(
        run,
        gpu_config(tmp_path, "digitalocean", restrict_node_egress=restrict),
        Secrets(),
        tmp_path / "quarantine",
        tmp_path / "runs",
        machines=lambda config, secrets: object(),  # type: ignore[arg-type,return-value]
    )
    found = checks(run)
    assert found["machine"] == (Status.PASSED, "a fresh machine for this run, 1 GPU(s)")
    assert found["teardown"] == (Status.PASSED, "machine 42 destroyed")
    assert any(f"--gpus '\"device={GPU_ID}\"'" in command for command in host.commands)
    assert ("node_egress" in run.executions["gpu-test"].tools) == restrict
    assert run.executions["gpu-test"].tools["image_platform"] == "linux/amd64"
    assert run.executions["gpu-test"].tools["container_network"] == "none"
    assert any(
        "--platform linux/amd64" in command for command in host.commands if " run -d " in command
    )
    state = run.model_dump_json()
    assert "H100" not in state and "digitalocean" not in state
    entry = json.loads((tmp_path / "runs" / SESSIONS_FILE).read_text(encoding="utf-8"))
    assert entry["provider"] == "digitalocean"
    assert entry["gpus"] == ["NVIDIA H100 80GB HBM3"]
    assert entry["minutes"] == 12.5


def test_a_rental_requires_an_exclusive_gpu_allocation(tmp_path: Path) -> None:
    run = ready_run(tmp_path)
    run_gpu_test(
        run,
        gpu_config(tmp_path, "digitalocean", dedicated_gpu=False),
        Secrets(),
        tmp_path / "quarantine",
        tmp_path / "runs",
        machines=lambda config, secrets: pytest.fail("rental started without a dedicated GPU"),
    )
    assert run.executions["gpu-test"].status == "not-run"
    assert "dedicated_gpu" in checks(run)["machine"][1]


@pytest.mark.parametrize("short", [False, True])
def test_kimi_serving_requests_the_family_minimum(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, short: bool
) -> None:
    count = SERVING_GPU_MINIMUM["kimi_k2"]
    run = ready_run(tmp_path)
    model_config = tmp_path / "quarantine" / "files" / "config.json"
    model_config.write_text('{"model_type":"kimi_k2"}', encoding="utf-8")
    actual = count - short
    inventory = "\n".join(
        f"GPU-{i:08x}-1234-1234-1234-123456789abc, NVIDIA H200, Disabled" for i in range(actual)
    )
    host = FakeHost(watch={"--query-gpu=uuid": Completed(0, inventory, "")})
    instance = f"gpu_{count}x_test"
    config = gpu_config(
        tmp_path,
        "lambda",
        lambda_cloud={"ssh_key_name": "test-key", "instance_types_by_gpu_count": {count: instance}},
        detonation_tier="full",
    )
    rental = FakeMachines()

    def make_machines(gpu: GpuTestConfig, secrets: Secrets) -> FakeMachines:
        assert gpu.gpus == count
        assert gpu.lambda_cloud.instance_type == instance
        return rental

    @contextmanager
    def fake_rented(machines: Any, *args: Any, **kwargs: Any) -> Iterator[FakeHost]:
        assert machines is rental
        machine_id = machines.create(args[0], "#cloud-config")
        session = args[2]
        session.teardown = f"machine {machine_id}"
        try:
            yield host
        finally:
            machines.destroy(machine_id)
            session.teardown = f"machine {machine_id} destroyed"

    monkeypatch.setattr(step_module, "rented", fake_rented)
    run_gpu_test(
        run,
        config,
        Secrets(),
        tmp_path / "quarantine",
        tmp_path / "runs",
        machines=make_machines,
    )
    found = checks(run)
    assert found["teardown"] == (Status.PASSED, "machine 42 destroyed")
    assert len(rental.created) == 1 and rental.destroyed == ["42"]
    entry = json.loads((tmp_path / "runs" / SESSIONS_FILE).read_text(encoding="utf-8"))
    assert entry["machine"] == instance and entry["requested_gpus"] == count
    assert len(entry["gpus"]) == actual
    if short:
        assert found["machine"][0] is Status.FAILED and f"found {actual}" in found["machine"][1]
        assert run.executions["gpu-test"].status == "failed"
        assert not host.files
    else:
        assert found["machine"][0] is found["load"][0] is Status.PASSED
        assert run.executions["gpu-test"].tools["gpus"] == str(count)


def test_kimi_unavailable_rental_is_reported_without_launch(tmp_path: Path) -> None:
    run = ready_run(tmp_path)
    config_path = tmp_path / "quarantine" / "files" / "config.json"
    config_path.write_text('{"model_type":"kimi_k2"}', encoding="utf-8")
    run_gpu_test(
        run,
        gpu_config(tmp_path, "digitalocean", detonation_tier="full"),
        Secrets(),
        tmp_path / "quarantine",
        tmp_path / "runs",
        machines=lambda config, secrets: pytest.fail("no rental matches the requested count"),
    )
    count = SERVING_GPU_MINIMUM["kimi_k2"]
    assert checks(run)["machine"] == (
        Status.WARNING,
        f"not exercised: no {count}-GPU instance from digitalocean",
    )
    assert run.executions["gpu-test"].status == "not-run"


def test_local_insufficient_gpu_count_fails_before_staging(tmp_path: Path) -> None:
    host = FakeHost()
    found = gpu(tmp_path, ready_run(tmp_path), host, gpus=2)
    assert found["machine"][0] is Status.FAILED
    assert "found 1" in found["machine"][1]
    assert not host.files


@pytest.mark.parametrize(
    ("watch", "count", "message"),
    [
        ({}, 2, "needs exactly 2 GPU"),
        ({"--query-gpu=uuid": Completed(0, f"{GPU_ID}, H100, Enabled", "")}, 1, "MIG disabled"),
        ({"--query-compute-apps": Completed(0, "42", "")}, 1, "idle before staging"),
        ({"--query-compute-apps": Completed(1, "", "failed")}, 1, "idle before staging"),
    ],
)
def test_dedicated_gpu_inventory_fails_before_staging(
    watch: dict[str, Completed], count: int, message: str
) -> None:
    host = FakeHost(watch=watch)
    with pytest.raises(GpuSetupError, match=message):
        run_session(host, [], replace(JOB, dedicated_gpu=True, gpus=count), Session())
    assert not host.files
    assert not any(" pull " in command or " run -d " in command for command in host.commands)


@pytest.mark.parametrize("leftover", ["container", "compute-process"])
def test_gpu_cleanup_failure_still_destroys_the_rental(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, leftover: str
) -> None:
    machines = FakeMachines()

    class CleanupHost(FakeHost):
        def run(self, command: str, timeout: float) -> Completed:
            result = super().run(command, timeout)
            if leftover == "container" and " ps -aq " in command:
                return Completed(0, "remaining-container", "")
            if (
                leftover == "compute-process"
                and "--query-compute-apps" in command
                and any(" rm -f " in previous for previous in self.commands)
            ):
                return Completed(0, "42", "")
            return result

    host = CleanupHost()
    monkeypatch.setattr(
        step_module, "rented", partial(rented, run=fake_keygen, sleep=lambda s: None)
    )
    monkeypatch.setattr(
        step_module,
        "run_session",
        lambda remote, files, job, session: run_session(host, files, job, session),
    )
    run = ready_run(tmp_path)
    run_gpu_test(
        run,
        gpu_config(tmp_path, "digitalocean"),
        Secrets(),
        tmp_path / "quarantine",
        tmp_path / "runs",
        machines=lambda config, secrets: machines,
    )
    status, detail = checks(run)["teardown"]
    assert status is Status.FAILED
    assert "could not verify container removal" in detail
    assert machines.destroyed == ["42"]
    entry = json.loads((tmp_path / "runs" / SESSIONS_FILE).read_text(encoding="utf-8"))
    assert entry["teardown_ok"] is False


def test_a_missing_token_is_a_setup_failure(tmp_path: Path) -> None:
    run = ready_run(tmp_path)
    run_gpu_test(
        run,
        gpu_config(tmp_path, "digitalocean"),
        Secrets(),
        tmp_path / "quarantine",
        tmp_path / "runs",
    )
    found = checks(run)
    assert found["machine"] == (
        Status.FAILED,
        "setup: the GPU test on DigitalOcean needs DIGITALOCEAN_TOKEN",
    )
    assert found["teardown"] == (Status.PASSED, "no machine was created")
    assert run.step("gpu-test").status is Status.FAILED


# -- the machine ------------------------------------------------------------------------


def fake_keygen(argv: Sequence[str], timeout: float) -> Completed:
    if argv[0] == "ssh-keygen":
        path = Path(argv[argv.index("-f") + 1])
        path.write_text("PRIVATE " + path.name, encoding="utf-8")
        path.with_suffix(".pub").write_text(
            f"ssh-ed25519 {path.name.upper()} lazaret\n", encoding="utf-8"
        )
        return Completed(0, "", "")
    if argv[0] == "ssh":
        return Completed(0, "0\n", "")  # the machine is ready
    raise AssertionError(argv)


class FakeMachines:
    ssh_user = "root"

    def __init__(self, destroy_error: bool = False, create_error: bool = False) -> None:
        self.created: list[tuple[str, str]] = []
        self.destroyed: list[str] = []
        self.destroy_error = destroy_error
        self.create_error = create_error

    def create(self, name: str, user_data: str) -> str:
        if self.create_error:
            raise RuntimeError("quota exceeded")
        self.created.append((name, user_data))
        return str(41 + len(self.created))

    def address(self, machine_id: str) -> str | None:
        return "203.0.113.7"

    def destroy(self, machine_id: str) -> None:
        if self.destroy_error:
            raise RuntimeError("API down")
        self.destroyed.append(machine_id)


def test_a_rented_machine_is_destroyed_even_when_the_test_fails() -> None:
    machines = FakeMachines()
    session = Session()
    with (
        pytest.raises(RuntimeError, match="boom"),
        rented(machines, "lazaret-x", 30, session, run=fake_keygen, sleep=lambda s: None) as host,
    ):
        assert host.address == "203.0.113.7"
        assert (
            host.known_hosts.read_text(encoding="utf-8") == "203.0.113.7 ssh-ed25519 HOST lazaret\n"
        )
        raise RuntimeError("boom")
    assert machines.destroyed == ["42"]
    assert session.teardown == "machine 42 destroyed"
    config = machines.created[0][1]
    assert config.startswith("#cloud-config\n")
    cloud = json.loads(config.split("\n", 1)[1])
    assert cloud["ssh_keys"]["ed25519_public"] == "ssh-ed25519 HOST lazaret"
    assert cloud["ssh_authorized_keys"] == ["ssh-ed25519 LOGIN lazaret"]
    assert cloud["ssh_pwauth"] is False
    assert "ssh_genkeytypes" not in cloud  # cloud-init rejects an empty list
    assert "shutdown -h +30" in cloud["write_files"][0]["content"]


def test_a_gpu_retry_rents_a_new_machine(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    machines = FakeMachines()
    run = ready_run(tmp_path)
    config = gpu_config(tmp_path, "digitalocean")
    monkeypatch.setattr(
        step_module, "rented", partial(rented, run=fake_keygen, sleep=lambda s: None)
    )
    monkeypatch.setattr(
        step_module,
        "run_session",
        lambda host, files, job, session: run_session(FakeHost(), files, job, session),
    )
    for machine_id in ("42", "43"):
        run_gpu_test(
            run,
            config,
            Secrets(),
            tmp_path / "quarantine",
            tmp_path / "runs",
            machines=lambda config, secrets: machines,
        )
        assert checks(run)["teardown"] == (Status.PASSED, f"machine {machine_id} destroyed")
    assert len(machines.created) == 2
    assert machines.destroyed == ["42", "43"]


def test_a_machine_that_cannot_be_destroyed_is_reported() -> None:
    session = Session()
    with rented(
        FakeMachines(destroy_error=True), "x", 30, session, run=fake_keygen, sleep=lambda s: None
    ):
        pass
    assert session.teardown_ok is False
    assert "machine 42 may still be running" in str(session.teardown)


def test_a_machine_that_cannot_be_created_is_a_setup_error() -> None:
    session = Session()
    with (
        pytest.raises(GpuSetupError, match="quota exceeded"),
        rented(FakeMachines(create_error=True), "x", 30, session, run=fake_keygen),
    ):
        pass
    assert session.teardown == "no machine was created"


def test_no_free_machine_passes_through_as_capacity() -> None:
    class Full(FakeMachines):
        def create(self, name: str, user_data: str) -> str:
            raise GpuCapacityUnavailable(1, "fake", "region full")

    session = Session()
    with (
        pytest.raises(GpuCapacityUnavailable, match="region full"),
        rented(Full(), "x", 30, session, run=fake_keygen),
    ):
        pass
    assert session.teardown == "no machine was created"


def keys(tmp_path: Path) -> Keys:
    return Keys(tmp_path, tmp_path / "login", "ssh-ed25519 L", "PRIVATE", "ssh-ed25519 H")


def test_ssh_checks_the_host_key_it_handed_out(tmp_path: Path) -> None:
    host = RemoteHost("203.0.113.7", "ubuntu", keys(tmp_path), run=fake_keygen, isolated_ssh=True)
    argv = host.ssh_argv()
    assert argv[:3] == ["ssh", "-F", "none"]
    assert "IdentityAgent=none" in argv
    assert "ForwardAgent=no" in argv
    assert "StrictHostKeyChecking=yes" in argv
    assert f"UserKnownHostsFile={tmp_path / 'known_hosts'}" in argv
    assert argv[-1] == "ubuntu@203.0.113.7"
    assert host.docker == "sudo -n docker"


@pytest.mark.parametrize(
    ("answer", "message"),
    [
        (Completed(0, "100\n", ""), "the boot script failed"),
        (Completed(255, "", "Host key verification failed."), "host key is not the one"),
    ],
)
def test_wait_ready_fails_closed(tmp_path: Path, answer: Completed, message: str) -> None:
    host = RemoteHost("203.0.113.7", "root", keys(tmp_path), run=lambda a, t: answer)
    with pytest.raises(GpuSetupError, match=message):
        host.wait_ready(60, sleep=lambda s: None)


def test_the_container_has_no_network_and_a_read_only_model() -> None:
    command = docker_run(FakeHost(), JOB, "lazaret-gpu-x")
    for part in (
        "--tmpfs /scratch:rw,exec",
        "TRITON_CACHE_DIR=/scratch/triton",
        "--gpus all",
        "--network none",
        "--read-only",
        '"/r/model:/model:ro"',
        "--cap-drop ALL",
        "run -d --name lazaret-gpu-x",
    ):
        assert part in command
    assert command.endswith("/job/harness.py /job/job.json")
    assert GPU_IMAGES["vllm"] in command


def test_compare_hashes_needs_exactly_the_promoted_set() -> None:
    listing = f"{'a' * 64}  ./x\n{'b' * 64}  ./extra\n"
    assert compare_hashes({"x": "a" * 64, "y": "c" * 64}, listing) == [
        "y: missing on the machine",
        "extra: not in the promoted set",
    ]


def test_parse_result_takes_the_last_marker_line() -> None:
    assert parse_result("noise\n" + MARKER + '{"ok": true}\n') == {"ok": True}
    assert parse_result("no marker") is None
    assert parse_result(MARKER + "not json") is None


def test_a_session_runs_the_steps_in_order(tmp_path: Path) -> None:
    source = tmp_path / "w"
    source.write_bytes(b"weights")
    host = FakeHost()
    session = Session()
    run_session(host, [("model.safetensors", source, sha(b"weights"))], JOB, session)
    assert session.result == GOOD
    order = [c.split()[0] for c in host.commands]
    assert order[0] == "nvidia-smi"
    assert next(c for c in host.commands if " pull " in c or " run " in c).startswith("docker pull")
    assert not any("nft" in command for command in host.commands)


def test_node_egress_is_restricted_after_pull_and_before_serving(tmp_path: Path) -> None:
    source = tmp_path / "w"
    source.write_bytes(b"weights")
    host = FakeHost()
    session = Session()
    run_session(
        host,
        [("model.safetensors", source, sha(b"weights"))],
        replace(JOB, restrict_node_egress=True),
        session,
    )
    tokens = (
        "docker pull",
        "nft -f -",
        "nft list table",
        "/dev/tcp/",
        "bpftrace -e",
        "docker run -d",
    )
    stages = [next(i for i, cmd in enumerate(host.commands) if token in cmd) for token in tokens]
    assert stages == sorted(stages)
    applied = host.commands[stages[1]]
    assert "table inet" in applied
    assert applied.count("policy drop") == 2
    assert 'oifname "lo" accept' in applied
    assert "tcp sport 22 ct state established ct direction reply accept" in applied
    assert 'iifname "br-+" oifname "br-+" accept' in applied
    assert session.node_egress_restricted
    assert session.result == GOOD


def test_node_egress_probe_that_still_reaches_the_internet_fails(tmp_path: Path) -> None:
    source = tmp_path / "w"
    source.write_bytes(b"weights")
    host = FakeHost(watch={"/dev/tcp/": Completed(0, "EGRESS-OPEN\n", "")})
    session = Session()
    with pytest.raises(GpuSetupError, match="still reaches"):
        run_session(
            host,
            [("model.safetensors", source, sha(b"weights"))],
            replace(JOB, restrict_node_egress=True),
            session,
        )
    assert not any("docker run -d" in command for command in host.commands)
    assert not session.node_egress_restricted


@pytest.mark.parametrize("failed", ["nft -f -", "nft list table"])
def test_node_egress_failure_prevents_serving(tmp_path: Path, failed: str) -> None:
    source = tmp_path / "w"
    source.write_bytes(b"weights")
    host = FakeHost(watch={failed: Completed(1, "", "test firewall error")})
    session = Session()
    with pytest.raises(GpuSetupError, match="GPU node egress"):
        run_session(
            host,
            [("model.safetensors", source, sha(b"weights"))],
            replace(JOB, restrict_node_egress=True),
            session,
        )
    assert not any("docker run -d" in command for command in host.commands)
    assert not session.node_egress_restricted


def test_node_egress_is_rented_only() -> None:
    with pytest.raises(ValidationError, match="requires a rented GPU node"):
        GpuTestConfig(provider="local", restrict_node_egress=True)
    assert "install -y -q nftables" in boot_script(30, restrict_egress=True)
    assert "install -y -q nftables" not in boot_script(30)


# -- the harness ------------------------------------------------------------------------


def test_the_harness_reports_outputs_and_what_ran(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(harness, "render", lambda prompts, trust: [f"<user>{p}" for p in prompts])
    engines = {"vllm": lambda gpus, trust: ("vllm 9", lambda texts, n: [t.upper() for t in texts])}
    result = harness.run({"engine": "vllm", "prompts": ["hi"], "max_tokens": 4}, engines)
    assert result["ok"] is True
    assert result["outputs"] == ["<USER>HI"]
    assert result["engine"] == "vllm 9"
    assert isinstance(result["programs"], list)


def test_the_harness_reports_a_load_error(monkeypatch: pytest.MonkeyPatch) -> None:
    def broken(gpus: int, trust_remote_code: bool) -> Any:
        raise ValueError("no weights")

    result = harness.run({"engine": "vllm", "prompts": ["hi"], "max_tokens": 4}, {"vllm": broken})
    assert result["ok"] is False
    assert result["error"] == "ValueError: no weights"
    assert "load_seconds" not in result


@pytest.mark.parametrize("engine", ["vllm", "sglang"])
@pytest.mark.parametrize("allow", [False, True])
def test_harness_forwards_remote_code_flag_to_engine_and_tokenizer(
    monkeypatch: pytest.MonkeyPatch, engine: str, allow: bool
) -> None:
    flags: list[bool] = []

    def load(**kwargs: Any) -> SimpleNamespace:
        flags.append(kwargs["trust_remote_code"])
        return SimpleNamespace(generate=lambda *args: [])

    def tokenizer(path: str, **kwargs: Any) -> SimpleNamespace:
        flags.append(kwargs["trust_remote_code"])
        assert path == harness.MODEL and kwargs["local_files_only"]
        return SimpleNamespace(chat_template=None)

    monkeypatch.setitem(
        sys.modules,
        engine,
        SimpleNamespace(
            LLM=load, Engine=load, __version__="1", SamplingParams=lambda **kwargs: None
        ),
    )
    monkeypatch.setitem(
        sys.modules,
        "transformers",
        SimpleNamespace(AutoTokenizer=SimpleNamespace(from_pretrained=tokenizer)),
    )
    result = harness.run(
        {"engine": engine, "prompts": ["hello"], "max_tokens": 4, "trust_remote_code": allow}
    )
    assert flags == [allow, allow]
    assert result["ok"] is True


def test_the_harness_lists_interfaces(tmp_path: Path) -> None:
    (tmp_path / "lo").mkdir()
    assert harness.interfaces(tmp_path) == ["lo"]
    assert harness.interfaces(tmp_path / "missing") == []


# -- config and providers ---------------------------------------------------------------


def test_gpu_config_rules() -> None:
    with pytest.raises(ValidationError, match="pinned by digest"):
        GpuTestConfig(image="vllm/vllm-openai:latest")
    with pytest.raises(ValidationError, match="ssh_key_name"):
        GpuTestConfig(provider="lambda")
    with pytest.raises(ValidationError, match="security_group_id"):
        GpuTestConfig(provider="aws")
    assert GpuTestConfig(engine="sglang").serving_image() == GPU_IMAGES["sglang"]
    assert all("@sha256:" in image for image in GPU_IMAGES.values())


class FakeDroplets:
    def __init__(self) -> None:
        self.body: dict[str, Any] = {}
        self.status = "new"
        self.destroyed: list[int] = []

    def create(self, body: dict[str, Any]) -> dict[str, Any]:
        self.body = body
        return {"droplet": {"id": 7}}

    def get(self, droplet_id: int) -> dict[str, Any]:
        networks = {
            "v4": [
                {"type": "private", "ip_address": "10.0.0.2"},
                {"type": "public", "ip_address": "203.0.113.9"},
            ]
        }
        return {"droplet": {"status": self.status, "networks": networks}}

    def destroy(self, droplet_id: int) -> None:
        self.destroyed.append(droplet_id)


def test_digitalocean_gpu_droplets() -> None:
    droplets = FakeDroplets()
    client = type("Client", (), {"droplets": droplets})()
    machines = Droplets(GpuTestConfig().digitalocean, Secrets(), client=client)
    assert machines.create("lazaret-x", "#cloud-config") == "7"
    assert droplets.body["size"] == "gpu-h100x1-80gb"
    assert droplets.body["image"] == "gpu-h100x1-base"
    assert droplets.body["user_data"] == "#cloud-config"
    assert machines.address("7") is None
    droplets.status = "active"
    assert machines.address("7") == "203.0.113.9"
    machines.destroy("7")
    assert droplets.destroyed == [7]


class FakeKeys:
    def __init__(self) -> None:
        self.made: list[dict[str, Any]] = []
        self.deleted: list[int] = []

    def create(self, body: dict[str, Any]) -> dict[str, Any]:
        self.made.append(body)
        return {"ssh_key": {"id": 41}}

    def delete(self, ssh_key_identifier: int) -> None:
        self.deleted.append(ssh_key_identifier)


def test_digitalocean_gpu_droplets_get_the_job_key_and_lose_it() -> None:
    # The GPU images refuse a Droplet without an account SSH key.
    droplets, keys = FakeDroplets(), FakeKeys()
    client = type("Client", (), {"droplets": droplets, "ssh_keys": keys})()
    machines = Droplets(GpuTestConfig().digitalocean, Secrets(), client=client)
    machines.authorize("lazaret-x", "ssh-ed25519 AAAA job")
    assert keys.made == [{"name": "lazaret-x", "public_key": "ssh-ed25519 AAAA job"}]
    machines.create("lazaret-x", "#cloud-config")
    assert droplets.body["ssh_keys"] == [41]
    machines.destroy("7")
    assert keys.deleted == [41]
    machines.destroy("7")
    assert keys.deleted == [41]

    def refuse(body: dict[str, Any]) -> dict[str, Any]:
        raise RuntimeError("no capacity")

    droplets.create = refuse  # type: ignore[method-assign]
    machines.authorize("lazaret-y", "ssh-ed25519 AAAA job")
    with pytest.raises(RuntimeError):
        machines.create("lazaret-y", "#cloud-config")
    assert keys.deleted == [41, 41]


def test_a_full_region_is_a_capacity_warning_not_a_setup_failure() -> None:
    def full(body: dict[str, Any]) -> dict[str, Any]:
        raise RuntimeError("(None) Size is not available in this region.")

    droplets, keys = FakeDroplets(), FakeKeys()
    droplets.create = full  # type: ignore[method-assign]
    client = type("Client", (), {"droplets": droplets, "ssh_keys": keys})()
    machines = Droplets(GpuTestConfig().digitalocean, Secrets(), client=client)
    machines.authorize("lazaret-x", "ssh-ed25519 AAAA job")
    with pytest.raises(GpuCapacityUnavailable, match="gpu-h100x1-80gb is not available in"):
        machines.create("lazaret-x", "#cloud-config")
    assert keys.deleted == [41]
    # A sandbox Droplet that cannot be made is still a setup failure.
    sandbox = Droplets(GpuTestConfig().digitalocean, Secrets(), client=client, purpose="x")
    with pytest.raises(RuntimeError):
        sandbox.create("lazaret-y", "#cloud-config")


class FakeEc2:
    def __init__(self) -> None:
        self.launch: dict[str, Any] = {}
        self.terminated: list[str] = []
        self.metadata_disabled = False
        self.profile: dict[str, str] | None = None
        self.deny_metadata_change = False
        self.metadata_state = "applied"

    def modify_instance_metadata_options(self, InstanceId: str, HttpEndpoint: str) -> None:
        assert InstanceId == "i-123" and HttpEndpoint == "disabled"
        if self.deny_metadata_change:
            raise RuntimeError("denied")
        self.metadata_disabled = True

    def describe_images(self, ImageIds: list[str]) -> dict[str, Any]:
        return {"Images": [{"RootDeviceName": "/dev/sda1"}]}

    def describe_instance_types(self, InstanceTypes: list[str]) -> dict[str, Any]:
        assert InstanceTypes == ["p5.48xlarge"]
        return {"InstanceTypes": [{"GpuInfo": {"Gpus": [{"Manufacturer": "NVIDIA", "Count": 8}]}}]}

    def run_instances(self, **kw: Any) -> dict[str, Any]:
        self.launch = kw
        return {"Instances": [{"InstanceId": "i-123"}]}

    def describe_instances(self, InstanceIds: list[str]) -> dict[str, Any]:
        instance = {
            "InstanceId": "i-123",
            "State": {"Name": "running"},
            "PublicIpAddress": "203.0.113.5",
            "MetadataOptions": {
                "State": self.metadata_state,
                "HttpTokens": "required",
                "HttpEndpoint": "disabled" if self.metadata_disabled else "enabled",
            },
        }
        if self.profile is not None:
            instance["IamInstanceProfile"] = self.profile
        return {"Reservations": [{"Instances": [instance]}]}

    def terminate_instances(self, InstanceIds: list[str]) -> None:
        self.terminated += InstanceIds


class FakeSsm:
    def __init__(self, host_management: bool = False) -> None:
        self.host_management = host_management

    def get_service_setting(self, SettingId: str) -> dict[str, Any]:
        assert SettingId == DEFAULT_HOST_MANAGEMENT
        status, value = ("Custom", "management-role") if self.host_management else ("Default", "")
        return {"ServiceSetting": {"Status": status, "SettingValue": value}}

    def get_parameter(self, Name: str) -> dict[str, Any]:
        assert Name == DLAMI_PARAMETER
        return {"Parameter": {"Value": "ami-dl"}}


def test_ec2_verifies_gpu_count_before_launch() -> None:
    ec2 = FakeEc2()
    config = GpuTestConfig.model_validate(
        {"provider": "aws", "aws": {"instance_type": "p5.48xlarge", "security_group_id": "sg-1"}}
    ).aws
    machines = Ec2Machines(config, ec2=ec2, ssm=FakeSsm())
    machines.require_gpu_count(8)
    with pytest.raises(GpuCapacityUnavailable, match="no 16-GPU instance from aws"):
        machines.require_gpu_count(16)
    assert not ec2.launch


def test_aws_gpu_launch_refuses_default_host_management() -> None:
    ec2 = FakeEc2()
    config = GpuTestConfig(provider="aws", aws={"security_group_id": "sg-1"}).aws
    machines = Ec2Machines(config, ec2=ec2, ssm=FakeSsm(host_management=True))
    with pytest.raises(GpuSetupError, match="disable AWS Systems Manager"):
        machines.create("lazaret-x", "#cloud-config")
    assert not ec2.launch


def test_aws_gpu_instances_get_no_role_and_terminate_on_shutdown() -> None:
    ec2 = FakeEc2()
    config = GpuTestConfig(provider="aws", aws={"security_group_id": "sg-1"}).aws
    machines = Ec2Machines(config, ec2=ec2, ssm=FakeSsm())
    assert machines.create("lazaret-x", "#cloud-config") == "i-123"
    assert ec2.launch["ImageId"] == "ami-dl"
    assert ec2.launch["InstanceInitiatedShutdownBehavior"] == "terminate"
    assert "IamInstanceProfile" not in ec2.launch
    assert ec2.launch["MetadataOptions"] == {
        "HttpTokens": "required",
        "HttpEndpoint": "enabled",
        "HttpPutResponseHopLimit": 1,
        "HttpProtocolIpv6": "disabled",
        "InstanceMetadataTags": "disabled",
    }
    assert ec2.launch["NetworkInterfaces"][0]["Groups"] == ["sg-1"]
    assert ec2.launch["BlockDeviceMappings"][0]["Ebs"]["DeleteOnTermination"] is True
    assert machines.address("i-123") == "203.0.113.5"
    machines.destroy("i-123")
    assert ec2.terminated == ["i-123"]


@pytest.mark.parametrize("failure", [None, "profile", "permission", "pending"])
def test_aws_gpu_seals_metadata_after_boot_before_staging(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, failure: str | None
) -> None:
    ec2 = FakeEc2()
    if failure == "profile":
        ec2.profile = {"Arn": "unexpected-profile"}
    ec2.deny_metadata_change = failure == "permission"
    if failure == "pending":
        ec2.metadata_state = "pending"
        timestamps = iter((0, 0, 61))
        monkeypatch.setattr(
            aws_module,
            "time",
            SimpleNamespace(monotonic=lambda: next(timestamps), sleep=lambda _: None),
        )
    config = gpu_config(tmp_path, "aws", aws={"security_group_id": "sg-1"})
    machines = Ec2Machines(config.gpu_test.aws, ec2=ec2, ssm=FakeSsm())
    booted = False
    staged = False

    def runner(argv: Sequence[str], timeout: float) -> Completed:
        nonlocal booted
        if argv[0] == "ssh":
            assert not ec2.metadata_disabled
            booted = True
        return fake_keygen(argv, timeout)

    def serve(host: RemoteHost, files: Any, job: Job, session: Session) -> None:
        nonlocal staged
        assert failure is None and booted and ec2.metadata_disabled
        staged = True
        run_session(FakeHost(), files, job, session)

    monkeypatch.setattr(step_module, "rented", partial(rented, run=runner, sleep=lambda s: None))
    monkeypatch.setattr(step_module, "run_session", serve)
    run = ready_run(tmp_path)
    run_gpu_test(
        run,
        config,
        Secrets(),
        tmp_path / "quarantine",
        tmp_path / "runs",
        machines=lambda config, secrets: machines,
    )
    assert booted
    assert staged is (failure is None)
    expected = Status.PASSED if failure is None else Status.FAILED
    assert checks(run)["load"][0] is expected
    assert ec2.terminated == ["i-123"]


def test_lambda_instances() -> None:
    calls: list[tuple[str, str, Any]] = []

    def handler(request: httpx.Request) -> httpx.Response:
        body = json.loads(request.content) if request.content else None
        calls.append((request.method, request.url.path, body))
        if request.url.path.endswith("/launch"):
            return httpx.Response(200, json={"data": {"instance_ids": ["abc"]}})
        if request.url.path.endswith("/instances/abc"):
            return httpx.Response(200, json={"data": {"status": "active", "ip": "203.0.113.8"}})
        return httpx.Response(200, json={"data": {}})

    client = httpx.Client(
        base_url="https://lambda.test/api/v1", transport=httpx.MockTransport(handler)
    )
    config = GpuTestConfig(provider="lambda", lambda_cloud={"ssh_key_name": "mine"}).lambda_cloud
    machines = LambdaInstances(config, Secrets(), client=client)
    assert machines.create("lazaret-x", "#cloud-config") == "abc"
    assert calls[0][2]["ssh_key_names"] == ["mine"]
    assert calls[0][2]["user_data"] == "#cloud-config"
    assert machines.address("abc") == "203.0.113.8"
    machines.destroy("abc")
    assert calls[-1] == ("POST", "/api/v1/instance-operations/terminate", {"instance_ids": ["abc"]})


def test_lambda_errors_are_setup_errors() -> None:
    client = httpx.Client(
        base_url="https://lambda.test/api/v1",
        transport=httpx.MockTransport(
            lambda r: httpx.Response(
                400, json={"error": {"code": "insufficient-capacity", "message": "none left"}}
            )
        ),
    )
    config = GpuTestConfig(provider="lambda", lambda_cloud={"ssh_key_name": "mine"}).lambda_cloud
    with pytest.raises(GpuSetupError, match="insufficient-capacity: none left"):
        LambdaInstances(config, Secrets(), client=client).create("x", "")


def test_provider_tokens_are_needed() -> None:
    with pytest.raises(GpuSetupError, match="LAMBDA_API_KEY"):
        LambdaInstances(GpuTestConfig().lambda_cloud, Secrets())
    with pytest.raises(GpuSetupError, match="DIGITALOCEAN_TOKEN"):
        Droplets(GpuTestConfig().digitalocean, Secrets())


def test_the_boot_config_never_carries_provider_tokens(tmp_path: Path) -> None:
    text = user_data(keys(tmp_path), 30)
    for name in ("DIGITALOCEAN_TOKEN", "LAMBDA_API_KEY", "AWS_", "HF_TOKEN"):
        assert name not in text


def test_the_boot_config_keeps_root_usable_over_ssh(tmp_path: Path) -> None:
    """A Droplet made without a DigitalOcean SSH key gets a root password that must be
    changed at first login, which blocks every command over SSH. The config must stop
    that before the boot script runs, and never allow password logins."""
    cloud = json.loads(user_data(keys(tmp_path), 30).removeprefix("#cloud-config\n"))
    assert cloud["chpasswd"] == {"expire": False}
    assert cloud["ssh_pwauth"] is False
    first, boot = cloud["runcmd"]
    assert "chage -d" in first[2] and "root" in first[2]
    assert "lazaret-boot.log" in boot[2]


def test_the_harness_watches_programs(tmp_path: Path) -> None:
    import threading

    (tmp_path / "1").mkdir()
    (tmp_path / "self").mkdir()
    seen: set[str] = set()
    problems: list[str] = []
    stop = threading.Event()
    stop.set()
    harness.programs_seen(stop, seen, problems, tmp_path)  # pid 1 has no exe link: skipped
    assert seen == set() and problems == []
    harness.programs_seen(stop, seen, problems, tmp_path / "missing")
    assert problems and problems[0].startswith("cannot list processes")


def test_an_unwatched_container_fails(tmp_path: Path) -> None:
    run = ready_run(tmp_path)
    found = gpu(tmp_path, run, FakeHost(result={**GOOD, "watch_error": "cannot list processes"}))
    assert found["activity"][0] is Status.FAILED


def test_a_failed_load_shows_the_container_log(tmp_path: Path) -> None:
    run = ready_run(tmp_path)
    host = FakeHost(
        result={
            "ok": False,
            "error": "RuntimeError: Engine core failed",
            "programs": [],
            "interfaces": ["lo"],
        }
    )
    original = host.run

    def noisy(command: str, timeout: float) -> Completed:
        done = original(command, timeout)
        if " logs " in command:
            log = (
                "INFO starting\nERROR OSError: [Errno 30] Read-only file system: '/root/.triton'\n"
            )
            return Completed(1, done.stdout, log)
        return done

    host.run = noisy  # type: ignore[method-assign]
    found = gpu(tmp_path, run, host)
    assert "Read-only file system" in found["load"][1]


def test_error_lines_keeps_the_last_errors() -> None:
    from lazaret_ml.gpu.machine import error_lines

    text = "ok\nValueError: a\nfine\nRuntimeError: b\n" + MARKER + '{"error": "x"}'
    assert error_lines(text) == "ValueError: a | RuntimeError: b"


def test_the_harness_makes_its_cache_folders(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("TRITON_CACHE_DIR", str(tmp_path / "triton"))
    harness.make_cache_dirs()
    assert (tmp_path / "triton").is_dir()


# -- the host-side monitor --------------------------------------------------------------


def test_a_program_only_the_host_saw_fails(tmp_path: Path) -> None:
    # The harness inside the container reports nothing odd; bpftrace on the host saw more.
    host = FakeHost(watched=[*WATCHED, "/scratch/miner"])
    found = gpu(tmp_path, ready_run(tmp_path), host)
    assert found["activity"] == (
        Status.FAILED,
        "unexpected program(s) ran in the container: '/scratch/miner'",
    )


def test_expected_program_name_outside_image_directories_fails(tmp_path: Path) -> None:
    found = gpu(tmp_path, ready_run(tmp_path), FakeHost(watched=[*WATCHED, "/scratch/gcc"]))
    assert found["activity"][0] is Status.FAILED
    assert "/scratch/gcc" in found["activity"][1]


def test_the_compiler_in_libexec_is_expected_but_not_elsewhere() -> None:
    # Ubuntu 24.04 keeps cc1 and collect2 in /usr/libexec; Triton calls them on a vLLM load.
    assert step_module._expected_program("/usr/libexec/gcc/x86_64-linux-gnu/13/cc1")
    assert step_module._expected_program("/usr/libexec/gcc/x86_64-linux-gnu/13/collect2")
    assert not step_module._expected_program("/usr/libexec/gcc/x86_64-linux-gnu/13/miner")
    assert not step_module._expected_program("/usr/libexec/cc1")


def test_gpu_activity_includes_full_paths_and_sampled_arguments(tmp_path: Path) -> None:
    result = {**GOOD, "observed_argv": ["/usr/bin/python3: ['python3', '/job/harness.py']"]}
    found = gpu(tmp_path, ready_run(tmp_path), FakeHost(result=result))
    assert found["activity"][0] is Status.PASSED
    assert "/usr/bin/python3" in found["activity"][1]
    assert "/job/harness.py" in found["activity"][1]


def test_a_clean_run_says_it_was_watched_from_the_host(tmp_path: Path) -> None:
    host = FakeHost()
    found = gpu(tmp_path, ready_run(tmp_path), host)
    assert found["activity"][0] is Status.PASSED
    assert "watched from the host" in found["activity"][1]
    for path in [*WATCHED, "/usr/bin/python3.12"]:
        assert path in found["activity"][1]
    # The monitor ran around the container, which was removed afterwards.
    order = [c for c in host.commands if "bpftrace -e" in c or "run -d" in c or "kill -INT" in c]
    assert ["bpftrace" in order[0], "run -d" in order[1], "kill -INT 4242" in order[2]] == [
        True,
        True,
        True,
    ]
    assert any(c.startswith("docker rm -f lazaret-gpu-") for c in host.commands)


@pytest.mark.parametrize(
    ("watch", "watched", "expected"),
    [
        (
            {"bpftrace -e": Completed(1, "", "sudo: a password is required")},
            None,
            "the host monitor did not start: sudo: a password is required",
        ),
        (
            {"lazaret-probe-": Completed(1, "ERROR: Could not resolve symbol", "")},
            None,
            "the host monitor did not start: ERROR: Could not resolve symbol",
        ),
        (
            {"State.Pid": Completed(1, "", "")},
            None,
            "the container stopped before its cgroup could be read",
        ),
        (
            {"Lost [0-9]* events": Completed(0, "Lost 12 events\n", "")},
            None,
            "the host monitor missed events: Lost 12 events",
        ),
        ({}, [], "the host monitor never saw the container's entrypoint start"),
    ],
)
def test_a_blind_host_monitor_fails(
    tmp_path: Path, watch: dict[str, Completed], watched: list[str] | None, expected: str
) -> None:
    host = FakeHost(watch=watch, watched=watched)
    found = gpu(tmp_path, ready_run(tmp_path), host)
    assert found["load"][0] is Status.PASSED  # the load still runs and is judged
    assert found["activity"] == (
        Status.FAILED,
        f"the container was not watched from the host: {expected}",
    )


def test_a_container_that_does_not_start_is_cleaned_up(tmp_path: Path) -> None:
    host = FakeHost(watch={"run -d": Completed(125, "", "docker: invalid reference format")})
    found = gpu(tmp_path, ready_run(tmp_path), host)
    assert found["load"] == (
        Status.FAILED,
        "setup: cannot start the container: docker: invalid reference format",
    )
    assert any("kill -INT 4242" in c for c in host.commands)
    assert any(c.startswith("docker rm -f lazaret-gpu-") for c in host.commands)


def test_parse_watch() -> None:
    assert parse_watch("E 5 1 /usr/bin/python3\nE 5 2 /bin/x y\n", "5") == (
        None,
        ["/bin/x y", "/usr/bin/python3"],
    )
    assert parse_watch("E 6 1 /usr/bin/python3\n", "5")[0] == (
        "unreadable monitor line: 'E 6 1 /usr/bin/python3'"
    )
    assert parse_watch("garbage\n", "5")[0] == "unreadable monitor line: 'garbage'"


def test_the_boot_script_installs_the_host_monitor() -> None:
    assert "apt-get install -y -q bpftrace" in boot_script(30)


class HubHost(FakeHost):
    """A FakeHost whose curl serves ``hub`` bytes by file name."""

    def __init__(self, hub: dict[str, bytes]) -> None:
        super().__init__()
        self.hub = hub
        self.uploaded: list[str] = []
        self.pending = ("", b"")

    def run(self, command: str, timeout: float) -> Completed:
        if "curl " in command:
            self.commands.append(command)
            name = next(n for n in self.hub if f'/model"/{n}.lazaret-partial' in command)
            self.pending = (name, self.hub[name])
            return Completed(0, f"{sha(self.hub[name])}  /r/model/{name}.lazaret-partial\n", "")
        if command.startswith("sudo -n mv "):
            self.commands.append(command)
            name, data = self.pending
            self.files[name] = data
            return Completed(0, "", "")
        return super().run(command, timeout)

    def upload(self, files: Sequence[tuple[str, Path]], dest: str, timeout: float) -> None:
        if dest.endswith("/model"):
            self.uploaded += [name for name, _ in files]
        super().upload(files, dest, timeout)


def test_the_machine_fetches_public_files_and_uploads_the_rest(tmp_path: Path) -> None:
    weights, config = tmp_path / "w", tmp_path / "c"
    weights.write_bytes(b"weights")
    config.write_bytes(b"{}")
    files = [
        ("model.safetensors", weights, sha(b"weights")),
        ("config.json", config, sha(b"{}")),
    ]
    # The Hub serves the right weights and a different config.json.
    host = HubHost({"model.safetensors": b"weights", "config.json": b"tampered"})
    urls = {name: f"https://huggingface.co/org/m/resolve/{COMMIT}/{name}" for name, *_ in files}
    session = Session()
    run_session(host, files, replace(JOB, hub_urls=urls), session)
    assert host.uploaded == ["config.json"]
    assert session.fetched == 1
    assert session.files_ok
    assert "1 fetched from the Hub" in session.files_detail
    assert any("rm -f" in c and "config.json.lazaret-partial" in c for c in host.commands)
    assert all("--proto =https" in c for c in host.commands if "curl " in c)


class ShellHost:
    """Runs commands in a real shell, with HOME set and a fake curl on the PATH."""

    sudo = ""

    def __init__(self, home: Path, served: dict[str, bytes]) -> None:
        self.root = "$HOME/lazaret"
        self.home = home
        bin_dir = home / "bin"
        bin_dir.mkdir()
        (home / "served").mkdir()
        for name, data in served.items():
            (home / "served" / name).write_bytes(data)
        # curl ... -o OUT URL: copy the served file named by the URL's last part.
        curl = bin_dir / "curl"
        curl.write_text(
            '#!/bin/sh\nwhile [ "$1" != -o ]; do shift; done\ncp "$HOME/served/${3##*/}" "$2"\n',
            encoding="utf-8",
        )
        curl.chmod(0o755)

    def run(self, command: str, timeout: float) -> Completed:
        env = {"HOME": str(self.home), "PATH": f"{self.home}/bin:/usr/bin:/bin"}
        done = subprocess.run(  # noqa: S603
            ["/bin/sh", "-c", command],
            capture_output=True,
            text=True,
            env=env,
            cwd=self.home,
            check=False,
        )
        return Completed(done.returncode, done.stdout, done.stderr)


def test_fetched_files_land_under_the_expanded_home(tmp_path: Path) -> None:
    host = ShellHost(tmp_path, {"README.md": b"read me", "a.bin": b"wrong"})
    files = [
        ("README.md", tmp_path / "x", sha(b"read me")),
        ("sub/a.bin", tmp_path / "y", sha(b"right")),
    ]
    urls = {"README.md": "https://h/README.md", "sub/a.bin": "https://h/a.bin"}
    got = fetch_from_hub(host, "$HOME/lazaret/model", files, urls, 60)  # type: ignore[arg-type]
    model = tmp_path / "lazaret" / "model"
    assert got == {"README.md"}
    assert (model / "README.md").read_bytes() == b"read me"
    assert sorted(p.name for p in (model / "sub").iterdir()) == []
    assert not (tmp_path / "$HOME").exists()
    assert not (Path.cwd() / "$HOME").exists()


def test_hub_urls_only_for_public_unchanged_files(tmp_path: Path) -> None:
    run = passed_run(tmp_path)
    run.source.commit = COMMIT
    name = run.files[0].path
    quarantine = tmp_path / "q"
    original = (name, quarantine / "files" / name, "x")
    rebuilt = (name, quarantine / "rebuilt" / name, "x")
    urls = step_module._hub_urls(run, quarantine, [original])
    assert urls == {name: f"https://huggingface.co/{run.source.repo_id}/resolve/{COMMIT}/{name}"}
    assert step_module._hub_urls(run, quarantine, [rebuilt]) == {}
    run.source.gated = True
    assert step_module._hub_urls(run, quarantine, [original]) == {}
