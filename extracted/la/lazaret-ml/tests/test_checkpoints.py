"""Persistent public download ranges across independent runs."""

import hashlib
from pathlib import Path
from typing import Any

import httpx
import pytest

from fakes import CONFIG, FakeHub, FakeSandbox
from lazaret_ml.checkpoints import Checkpoints
from lazaret_ml.config import Secrets
from lazaret_ml.hub.source import parse_model_ref
from lazaret_ml.runs import Mode, PinnedFile, RunState, Status, new_run
from lazaret_ml.sandbox.docker import SandboxSetupError, TaskOutput
from lazaret_ml.sandbox.monitor import MonitorReport
from lazaret_ml.steps.download import run_download
from lazaret_ml.worker import main as worker

BODY = b"0123456789"


class Ranges(FakeSandbox):
    stop_at: int | None = None
    wrong: bool = False

    def run_task(
        self,
        job: dict[str, Any],
        quarantine: Path,
        egress: bool,
        read_only: bool = False,
        writable: str | None = None,
    ) -> TaskOutput:
        if job["task"] == "download":
            spec = job["files"][0]
            start = spec.get("offset", 0)
            if start == self.stop_at:
                raise SandboxSetupError("sandbox terminated")
            self.contents[spec["path"]] = (
                b"x" * spec["size"] if self.wrong else BODY[start : start + spec["size"]]
            )
        return super().run_task(job, quarantine, egress, read_only, writable)

    def offsets(self) -> list[int]:
        return [j["files"][0]["offset"] for j in self.jobs if j["task"] == "download"]


def attempt(
    root: Path,
    name: str,
    sandbox: Ranges,
    commit: str = "a" * 40,
    *,
    private: bool = False,
    gated: bool = False,
) -> RunState:
    run = new_run(parse_model_ref("org/model"), Mode.NORMAL)
    run.source.commit = commit
    run.source.gated = gated
    run.source.private = private
    run.files = [
        PinnedFile(
            path="sub/model.safetensors",
            size=len(BODY),
            kind="safetensors",
            blob_id="c" * 40,
            sha256=hashlib.sha256(BODY).hexdigest(),
        )
    ]
    folder = root / name
    folder.mkdir()
    run_download(
        run,
        CONFIG,
        Secrets({"HF_TOKEN": "test"}) if private or gated else Secrets(),
        FakeHub(),
        sandbox,
        folder / "quarantine",
        checkpoints=Checkpoints(root / ".checkpoints", 4),
    )
    return run


@pytest.mark.parametrize("private", [True, False])
def test_restricted_files_never_use_cache(tmp_path: Path, private: bool) -> None:
    box = Ranges()
    run = attempt(tmp_path, "first", box, private=private, gated=not private)
    assert run.step("download").status is Status.PASSED
    assert not (tmp_path / ".checkpoints").exists()
    assert "offset" not in box.jobs[-1]["files"][0]


@pytest.mark.parametrize("problem", ["blind", "egress", "extra"])
def test_failed_range_checks_cannot_seed_cache(tmp_path: Path, problem: str) -> None:
    box = Ranges()
    if problem == "blind":
        box.download_report = MonitorReport(dropped=1)
    elif problem == "egress":
        box.proxy_log = [
            {"host": "other.example", "port": 443, "allowed": False, "reason": "host not allowed"}
        ]
    else:
        box.extra_files = {"files/extra": b"unexpected"}
    run = attempt(tmp_path, "first", box)
    assert run.step("download").status is Status.FAILED
    assert not list((tmp_path / ".checkpoints").glob("*/*"))


def test_cache_link_is_never_followed(tmp_path: Path) -> None:
    outside = tmp_path / "outside"
    outside.mkdir()
    try:
        (tmp_path / ".checkpoints").symlink_to(outside, target_is_directory=True)
    except OSError:
        pytest.skip("directory links unavailable")
    assert attempt(tmp_path, "first", Ranges()).step("download").status is Status.FAILED
    assert not list(outside.iterdir())


def test_new_worker_resumes_committed_ranges(tmp_path: Path) -> None:
    first = Ranges()
    first.stop_at = 8
    stopped = attempt(tmp_path, "first", first)
    assert stopped.step("download").status is Status.FAILED
    assert not stopped.files[0].downloaded
    next_worker = Ranges()
    recovered = attempt(tmp_path, "next", next_worker)
    assert recovered.step("download").status is Status.PASSED
    assert recovered.files[0].downloaded and next_worker.offsets() == [8]
    assert (tmp_path / "next/quarantine/files/sub/model.safetensors").read_bytes() == BODY
    assert not list((tmp_path / ".checkpoints").glob("*/*"))


def test_corrupt_range_is_downloaded_again(tmp_path: Path) -> None:
    first = Ranges()
    first.stop_at = 8
    attempt(tmp_path, "first", first)
    next((tmp_path / ".checkpoints").glob("*/0.*")).write_bytes(b"oops")
    fresh = Ranges()
    assert attempt(tmp_path, "next", fresh).files[0].downloaded
    assert fresh.offsets() == [0, 8]


def test_other_revision_cannot_reuse_ranges(tmp_path: Path) -> None:
    first = Ranges()
    first.stop_at = 8
    attempt(tmp_path, "first", first)
    fresh = Ranges()
    assert attempt(tmp_path, "next", fresh, "b" * 40).files[0].downloaded
    assert fresh.offsets() == [0, 4, 8]


def test_complete_digest_is_required(tmp_path: Path) -> None:
    bad = Ranges()
    bad.wrong = True
    run = attempt(tmp_path, "first", bad)
    assert run.step("download").status is Status.FAILED
    assert not run.files[0].downloaded
    assert not list((tmp_path / ".checkpoints").glob("*/*"))


@pytest.mark.parametrize("status", [200, 206])
def test_worker_requests_bounded_slice(tmp_path: Path, status: int) -> None:
    def send(request: httpx.Request) -> httpx.Response:
        assert request.headers["range"] == "bytes=4-7"
        return httpx.Response(status, headers={"Content-Range": "bytes 4-7/10"}, content=BODY[4:8])

    spec = dict(url="https://huggingface.co/file", path="part", size=4, offset=4, file_size=10)
    [result] = worker.download([spec], None, tmp_path, httpx.MockTransport(send))
    assert result.ok == (status == 206)
