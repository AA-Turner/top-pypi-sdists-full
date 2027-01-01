"""Diagnostic safety and rotation independent of the CLI."""

import gzip
import time
from pathlib import Path

import pytest

from lazaret_ml import notes, run_log
from lazaret_ml.config import Secrets


def test_redaction_happens_before_disk_and_stderr(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    secret = "synthetic-cloud-value"
    with run_log.capture(tmp_path, 2, Secrets({"AWS_SECRET_ACCESS_KEY": secret}), "test"):
        run_log.emit(f"credential {secret}\nnew line", debug=True)
        run_log.emit("profile https://someone:synthetic-password@example.invalid/path")
        run_log.emit("-----BEGIN OPENSSH PRIVATE KEY-----\nsynthetic-pem-bytes")
    disk = (tmp_path / "run.log").read_text(encoding="utf-8")
    assert disk == capsys.readouterr().err
    assert "[redacted:aws_secret_access_key]" in disk
    assert "[redacted:url-credentials]" in disk and "[redacted:ssh-key]" in disk
    assert all(value not in disk for value in (secret, "synthetic-password", "synthetic-pem-bytes"))
    assert "new line" not in [line for line in disk.splitlines()]


def test_rotation_keeps_old_lines_and_appends_subsequent_commands(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(run_log, "MAX_LOG_BYTES", 220)
    with run_log.capture(tmp_path, 0, Secrets(), "first"):
        run_log.emit("original entry")
    with run_log.capture(tmp_path, 0, Secrets(), "second"):
        run_log.emit("subsequent entry")
    parts = sorted(tmp_path.glob("run.log.*.gz"))
    assert parts
    full = "".join(gzip.decompress(path.read_bytes()).decode() for path in parts)
    full += (tmp_path / "run.log").read_text(encoding="utf-8")
    assert full.index("original entry") < full.index("subsequent entry")


@pytest.mark.parametrize("verbose", [0, 1, 2])
def test_detail_batches_redact_and_bound_debug_output(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], verbose: int
) -> None:
    with run_log.capture(tmp_path, verbose, Secrets(), "test"):
        run_log.debug_events(
            "sample",
            [
                '{"aws_secret_access_key": "synthetic-unknown"}',
                "https://example.invalid/a?signature=synthetic-signed",
                "omitted content",
            ],
            limit=2,
        )
    log = (tmp_path / "run.log").read_text(encoding="utf-8")
    stderr = capsys.readouterr().err
    assert "additional events omitted after 2 records" in log
    assert "synthetic-unknown" not in log and "synthetic-signed" not in log
    assert "omitted content" not in log
    assert ("DEBUG sample:" in stderr) is (verbose == 2)


def test_a_running_step_says_what_it_is_doing(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(run_log, "NOTE_SECONDS", 0.01)
    heard: list[notes.Note] = []
    secret = "hf_" + "a" * 30
    with (
        run_log.capture(tmp_path, 0, Secrets(), "request"),
        notes.listening(heard.append),
        run_log.phase("scan"),
    ):
        notes.note(lambda: f"scanner 2 of 5 {secret}")
        for _ in range(500):
            text = (tmp_path / run_log.ACTIVITY_NAME).read_text(encoding="utf-8")
            if "scanner 2 of 5" in text:
                break
            time.sleep(0.01)
    assert "scanner 2 of 5" in text
    assert secret not in text
    assert len(heard) == 1  # the terminal still hears it


@pytest.mark.parametrize("terminal", [True, False])
def test_verbose_lines_replace_the_live_progress_line(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    terminal: bool,
) -> None:
    monkeypatch.setattr("sys.stderr.isatty", lambda: terminal)
    with run_log.capture(tmp_path, 1, Secrets(), "request"):
        run_log.emit("hello")
    assert capsys.readouterr().err.startswith("\r\x1b[K") is terminal
