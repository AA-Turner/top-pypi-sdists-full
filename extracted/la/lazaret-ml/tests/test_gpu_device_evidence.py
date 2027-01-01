"""GPU device evidence is captured and checked outside the workload."""

import hashlib
import json
import re
from functools import partial
from pathlib import Path

import pytest

from lazaret_ml import run_log
from lazaret_ml.config import Secrets
from lazaret_ml.gpu import device_evidence
from lazaret_ml.gpu.machine import rented, run_session
from lazaret_ml.runs import Reason, Status
from lazaret_ml.sandbox.docker import Completed
from lazaret_ml.steps import gpu_test
from test_gpu_test import CGROUP, GPU_ID, FakeHost, FakeMachines, fake_keygen, gpu_config, ready_run


@pytest.mark.parametrize("case", ["clean", "changed", "blind", "unflushed"])
def test_device_evidence_survives_cleanup_and_blocks_missing_coverage(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, case: str
) -> None:
    class DeviceHost(FakeHost):
        suffix = ""
        snapshots = 0

        def run(self, command: str, timeout: float) -> Completed:
            original = super().run(command, timeout)
            if device_evidence.STATE_QUERY in command:
                self.snapshots += 1
                power = "250.0" if self.snapshots == 2 and case == "changed" else "300.0"
                return Completed(0, f"{GPU_ID}, {power}, Enabled, Disabled\n", "")
            if "bpftrace -e" in command:
                match = re.search(r"\|end-[0-9a-f]{32}", command)
                assert match and "security_file_ioctl" in command
                self.suffix = match[0]
            if "probe_pid=" in command:
                return Completed(int(case == "blind"), "", "")
            if "grep -Fxq " in command and case == "unflushed":
                return Completed(1, "", "")
            if f"^E {CGROUP} " in command:
                return Completed(
                    0,
                    "".join(f"{line}{self.suffix}\n" for line in self.watch_log().splitlines()),
                    "",
                )
            if f'grep -c "^I {CGROUP} ' in command:
                return Completed(0, "9000\n", "")  # the same request, many times over
            if f"^I {CGROUP} " in command:
                assert "| sort -u |" in command
                return Completed(0, f"I {CGROUP} 57 0 00001234{self.suffix}\n", "")
            return original

    host = DeviceHost()
    machines = FakeMachines()
    monkeypatch.setattr(gpu_test, "rented", partial(rented, run=fake_keygen, sleep=lambda _: None))
    monkeypatch.setattr(
        gpu_test,
        "run_session",
        lambda remote, files, job, session: run_session(host, files, job, session),
    )
    run = ready_run(tmp_path)
    with run_log.capture(tmp_path, 0, Secrets(), "test"):
        gpu_test.run_gpu_test(
            run,
            gpu_config(tmp_path, "digitalocean", capture_device_evidence=True),
            Secrets(),
            tmp_path / "quarantine",
            tmp_path / "runs",
            machines=lambda config, secrets: machines,
        )
    checks = {check.name: check for check in run.step("gpu-test").checks}
    folder = tmp_path / "runs" / run.run_id
    [saved] = folder.glob("gpu-device-*.json")
    raw = saved.read_bytes()
    assert saved.name == f"gpu-device-{hashlib.sha256(raw).hexdigest()}.json"
    assert saved.name in checks["gpu-state"].detail and saved.name in checks["nvml-ioctls"].detail
    assert machines.destroyed == ["42"]
    evidence = json.loads(raw)
    if case == "blind":
        assert not any("run -d " in command for command in host.commands)
        assert checks["nvml-ioctls"].reason is Reason.COVERAGE
    else:
        assert host.snapshots == 2
        removed = next(i for i, c in enumerate(host.commands) if "docker rm -f lazaret-gpu-" in c)
        assert device_evidence.STATE_QUERY in host.commands[-1]
        assert any(device_evidence.STATE_QUERY in c for c in host.commands[removed + 1 :])
        assert checks["gpu-state"].status is (Status.FAILED if case == "changed" else Status.PASSED)
        if case == "changed":
            assert checks["gpu-state"].reason is Reason.FINDING
        if case == "unflushed":
            assert checks["nvml-ioctls"].reason is Reason.COVERAGE
        else:
            assert evidence["ioctls"] == [{"pid": 57, "minor": 0, "request": "0x00001234"}]
            assert evidence["ioctl_calls"] == 9000
            assert "1 distinct NVIDIA device ioctl(s) captured from 9000 call(s)" in (
                checks["nvml-ioctls"].detail
            )
            log = (tmp_path / "run.log").read_text(encoding="utf-8")
            assert "DEBUG gpu exec:" in log and "DEBUG gpu ioctl: pid=57" in log
            assert host.suffix not in log


def test_device_capture_rejects_wrong_inventory_and_unframed_rows() -> None:
    with pytest.raises(ValueError, match="assigned GPU inventory"):
        device_evidence.snapshot(f"{GPU_ID}, 300, Enabled, Disabled", [])
    rows, error = device_evidence.ioctl_rows(f"I {CGROUP} 57 0 00001234", CGROUP, "|end-test")
    assert not rows and error == "invalid NVIDIA ioctl trace record"
