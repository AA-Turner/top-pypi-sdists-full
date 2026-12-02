"""CMP-443: GEPA checkpoint-resume merges into one continuous run.

A resumed GEPA job (same ``log_dir``) must update a single optimization run
row rather than minting a fresh ``run_id`` per ``compile()``. The SDK persists
the server-assigned id as a ``cmpnd_run.json`` sidecar in the ``log_dir`` and
re-adopts it on resume — detected by the presence of GEPA's ``gepa_state.bin``
checkpoint. Jobs without a ``log_dir`` stay per-run.

See ``cmpnd/optimizers/resume.py`` (sidecar read/write) and
``OptimizationTracker.start`` (the re-adoption branch).
"""

from __future__ import annotations

import json
import pathlib
from datetime import datetime, timezone

import pytest

pytest.importorskip("dspy")

from cmpnd.optimizers import resume  # noqa: E402
from cmpnd.optimizers.tracker import OptimizationTracker  # noqa: E402


class _FakeExporter:
    """Records export_optimization_start calls and hands back a minted id."""

    def __init__(self, assigned_id: str = "op_MINTED000001"):
        self.assigned_id = assigned_id
        self.start_calls = 0

    def export_optimization_start(self, tracker: OptimizationTracker) -> str:
        self.start_calls += 1
        return self.assigned_id


PROGRAM_ID = "p_0123456789Ab"


def _tracker(log_dir: pathlib.Path | None, program_id: str | None = PROGRAM_ID) -> OptimizationTracker:
    trk = OptimizationTracker(optimizer_type="GEPA", program_name="P")
    trk.program_id = program_id
    trk.config = {"log_dir": str(log_dir)} if log_dir is not None else {}
    return trk


def _touch_checkpoint(log_dir: pathlib.Path) -> None:
    log_dir.mkdir(parents=True, exist_ok=True)
    (log_dir / "gepa_state.bin").write_bytes(b"\x00")


# --- resume.py sidecar helpers -------------------------------------------------


def test_write_run_id_creates_sidecar_before_log_dir_exists(tmp_path):
    # start() runs before GEPA creates its run_dir, so the writer must makedirs.
    log_dir = tmp_path / "run"
    ts = datetime(2026, 7, 13, 12, 0, 0, tzinfo=timezone.utc)
    resume.write_run_id(str(log_dir), "op_ABC", PROGRAM_ID, ts)

    data = json.loads((log_dir / "cmpnd_run.json").read_text())
    assert data["run_id"] == "op_ABC"
    assert data["program_id"] == PROGRAM_ID
    assert data["start_time"] == ts.isoformat()


def test_read_resumable_requires_a_checkpoint(tmp_path):
    log_dir = tmp_path / "run"
    resume.write_run_id(str(log_dir), "op_ABC", PROGRAM_ID, datetime.now(timezone.utc))
    # No gepa_state.bin yet (first run in progress) → not resumable.
    assert resume.read_resumable(str(log_dir), PROGRAM_ID) is None

    _touch_checkpoint(log_dir)
    got = resume.read_resumable(str(log_dir), PROGRAM_ID)
    assert got is not None
    assert got[0] == "op_ABC"


def test_read_resumable_skips_on_program_id_mismatch(tmp_path):
    log_dir = tmp_path / "run"
    resume.write_run_id(str(log_dir), "op_ABC", PROGRAM_ID, datetime.now(timezone.utc))
    _touch_checkpoint(log_dir)
    # A different program reusing the same log_dir must not hijack the id.
    assert resume.read_resumable(str(log_dir), "p_ZZZZZZZZZZZZ") is None


# --- tracker.start() re-adoption ----------------------------------------------


def test_first_run_mints_and_writes_sidecar(tmp_path, monkeypatch):
    exp = _FakeExporter("op_FIRST0000001")
    monkeypatch.setattr("cmpnd.exporter.get_exporter", lambda: exp)
    log_dir = tmp_path / "run"

    trk = _tracker(log_dir)
    trk.start()

    assert exp.start_calls == 1  # created the run server-side
    assert trk.optimization_run_id == "op_FIRST0000001"
    data = json.loads((log_dir / "cmpnd_run.json").read_text())
    assert data["run_id"] == "op_FIRST0000001"


def test_resume_readopts_id_and_skips_create(tmp_path, monkeypatch):
    exp = _FakeExporter("op_SHOULD_NOT_BE_USED")
    monkeypatch.setattr("cmpnd.exporter.get_exporter", lambda: exp)
    log_dir = tmp_path / "run"
    original_start = datetime(2026, 7, 13, 10, 0, 0, tzinfo=timezone.utc)
    resume.write_run_id(str(log_dir), "op_ORIGINAL0001", PROGRAM_ID, original_start)
    _touch_checkpoint(log_dir)  # prior run left a checkpoint

    trk = _tracker(log_dir)  # fresh tracker, new start_time == now
    trk.start()

    assert exp.start_calls == 0  # no second create POST
    assert trk.optimization_run_id == "op_ORIGINAL0001"
    # start_time re-adopted from the sidecar so duration stays cumulative.
    assert trk.start_time == original_start


def test_no_log_dir_stays_per_run(tmp_path, monkeypatch):
    exp = _FakeExporter("op_NOLOGDIR00001")
    monkeypatch.setattr("cmpnd.exporter.get_exporter", lambda: exp)

    trk = _tracker(None)
    trk.start()

    assert exp.start_calls == 1
    assert trk.optimization_run_id == "op_NOLOGDIR00001"


def test_sidecar_without_checkpoint_mints_new(tmp_path, monkeypatch):
    # A stale sidecar but no checkpoint (first run died before iterating) → GEPA
    # itself starts fresh, so the SDK mints a new run rather than re-adopting.
    exp = _FakeExporter("op_FRESH0000001")
    monkeypatch.setattr("cmpnd.exporter.get_exporter", lambda: exp)
    log_dir = tmp_path / "run"
    resume.write_run_id(str(log_dir), "op_STALE0000001", PROGRAM_ID, datetime.now(timezone.utc))

    trk = _tracker(log_dir)
    trk.start()

    assert exp.start_calls == 1
    assert trk.optimization_run_id == "op_FRESH0000001"
    # Sidecar now points at the fresh run.
    assert json.loads((log_dir / "cmpnd_run.json").read_text())["run_id"] == "op_FRESH0000001"
