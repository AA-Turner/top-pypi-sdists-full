"""Interrupt checkpoint assembly without filling a real disk."""

import errno
import hashlib
import os
import shutil
import subprocess
import sys
from pathlib import Path
from typing import BinaryIO
from unittest.mock import patch

import pytest

from lazaret_ml.checkpoints import Checkpoints
from lazaret_ml.runs import PinnedFile, Status, _FileLock
from test_checkpoints import BODY, Ranges, attempt

TARGET = Path("quarantine/files/sub/model.safetensors")


@pytest.mark.parametrize("fault", ["disk full", "short write"])
def test_failed_write_does_not_publish_partial_output(tmp_path: Path, fault: str) -> None:
    original = Path.open

    def interrupt(path: Path, mode: str = "r", *args: object, **kwargs: object) -> BinaryIO:
        stream = original(path, mode, *args, **kwargs)  # type: ignore[call-overload]
        if mode == "xb" and path.name in {TARGET.name, ".assembling"}:
            write = stream.write

            def partial(data: bytes) -> int:
                written = write(data[:2])
                if fault == "short write":
                    return int(written)
                raise OSError(errno.ENOSPC, "simulated disk full")

            stream.write = partial
        return stream  # type: ignore[no-any-return]

    with patch.object(Path, "open", interrupt):
        failed = attempt(tmp_path, "failed", Ranges())
    assert failed.step("download").status is Status.FAILED
    assert not failed.files[0].downloaded
    message = "simulated disk full" if fault == "disk full" else "short checkpoint assembly write"
    assert any(message in c.detail for c in failed.step("download").checks)
    assert not (tmp_path / "failed" / TARGET).exists()
    assert not list((tmp_path / ".checkpoints").glob("*/.assembling"))
    fresh = Ranges()
    assert attempt(tmp_path, "retry", fresh).step("download").status is Status.PASSED
    assert fresh.offsets() == []
    assert (tmp_path / "retry" / TARGET).read_bytes() == BODY


def test_hard_exit_recovers_before_preflight(tmp_path: Path) -> None:
    # Bypass Python cleanup after the first range reaches the assembly file.
    child = """
import os,sys
from pathlib import Path
from test_checkpoints import Ranges,attempt
original=Path.open
def crash(path,mode="r",*args,**kwargs):
    out=original(path,mode,*args,**kwargs)
    if path.name==".assembling" and mode=="xb":
        write=out.write
        def partial(data):
            write(data)
            out.flush()
            os._exit(29)
        out.write=partial
    return out
Path.open=crash
attempt(Path(sys.argv[1]),"crashed",Ranges())
"""
    repo = Path(__file__).resolve().parents[1]
    completed = subprocess.run(  # noqa: S603 - fixed interpreter and fixture
        [sys.executable, "-c", child, str(tmp_path)],
        env={**os.environ, "PYTHONPATH": os.pathsep.join([str(repo / "src"), str(repo / "tests")])},
        timeout=60,
    )
    assert completed.returncode == 29
    assert not (tmp_path / "crashed" / TARGET).exists()
    (partial,) = (tmp_path / ".checkpoints").glob("*/.assembling")
    assert partial.read_bytes() == BODY[:4]
    disk_usage = shutil.disk_usage

    def check_space(path: Path) -> object:
        assert not partial.exists()
        return disk_usage(path)

    worker = Ranges()
    with patch("lazaret_ml.steps.download.shutil.disk_usage", check_space):
        result = attempt(tmp_path, "resumed", worker)
    assert result.step("download").status is Status.PASSED
    assert worker.offsets() == []
    assert attempt(tmp_path, "baseline", Ranges()).step("download").status is Status.PASSED
    assert (
        hashlib.sha256((tmp_path / "resumed" / TARGET).read_bytes()).digest()
        == hashlib.sha256((tmp_path / "baseline" / TARGET).read_bytes()).digest()
    )


def test_busy_cache_is_untouched(tmp_path: Path) -> None:
    first = Ranges()
    first.stop_at = 8
    attempt(tmp_path, "first", first)
    root = tmp_path / ".checkpoints"
    directory = next(root.glob("*/0.*")).parent
    partial = directory / ".assembling"
    partial.write_bytes(b"active")
    retry = Ranges()
    with _FileLock(directory.with_suffix(".lock"), timeout=0):
        blocked = attempt(tmp_path, "busy", retry)
        assert blocked.step("download").status is Status.FAILED
        assert any("another download" in c.detail for c in blocked.step("download").checks)
        assert partial.read_bytes() == b"active"
        assert not retry.jobs
    assert attempt(tmp_path, "resumed", retry).files[0].downloaded
    assert retry.offsets() == [8]


def test_changed_tail_cannot_publish_mixed_contents(tmp_path: Path) -> None:
    initial = Ranges()
    initial.stop_at = 8
    attempt(tmp_path, "first", initial)
    stale = Ranges()
    stale.wrong = True
    failed = attempt(tmp_path, "mixed", stale)
    assert stale.offsets() == [8]
    assert failed.step("download").status is Status.FAILED
    assert not failed.files[0].downloaded
    assert not (tmp_path / "mixed" / TARGET).exists()
    assert not list((tmp_path / ".checkpoints").glob("*/*"))
    clean = Ranges()
    assert attempt(tmp_path, "clean", clean).files[0].downloaded
    assert clean.offsets() == [0, 4, 8]
    assert (tmp_path / "clean" / TARGET).read_bytes() == BODY


def test_publish_never_overwrites_an_existing_target(tmp_path: Path) -> None:
    original = Checkpoints._publish
    target = tmp_path / "competing" / TARGET

    def compete(staging: Path, parts: list[Path], file: PinnedFile, quarantine: Path) -> None:
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(b"other writer")
        original(staging, parts, file, quarantine)

    with patch.object(Checkpoints, "_publish", staticmethod(compete)):
        failed = attempt(tmp_path, "competing", Ranges())
    assert failed.step("download").status is Status.FAILED
    assert target.read_bytes() == b"other writer"
    assert not list((tmp_path / ".checkpoints").glob("*/.assembling"))
    retry = Ranges()
    assert attempt(tmp_path, "resumed", retry).files[0].downloaded
    assert retry.offsets() == []


def test_failed_sync_never_exposes_target(tmp_path: Path) -> None:
    original = os.fsync
    target = tmp_path / "sync" / TARGET

    def interrupt(fd: int) -> None:
        if os.fstat(fd).st_size == len(BODY) and list(
            (tmp_path / ".checkpoints").glob("*/.assembling")
        ):
            assert not target.exists()
            raise OSError(errno.EIO, "simulated sync failure")
        original(fd)

    with patch("lazaret_ml.checkpoints.os.fsync", interrupt):
        failed = attempt(tmp_path, "sync", Ranges())
    assert any("simulated sync failure" in c.detail for c in failed.step("download").checks)
    assert not target.exists()
    assert not list((tmp_path / ".checkpoints").glob("*/.assembling"))
    retry = Ranges()
    assert attempt(tmp_path, "retry", retry).files[0].downloaded
    assert retry.offsets() == []
