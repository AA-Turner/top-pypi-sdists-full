"""A failure a re-run would continue is reported `interrupted`, not `failed`.

`interrupted` is non-terminal on the ingest protocol: the row stays writable, keeps
its run credential, and any delivered progress patch revives it to `running`. So a
producer that stopped but left a resumable checkpoint behind must report that state
rather than settling the run — settling it is what made every later progress patch
from a still-working optimizer answer 404.

**Every assertion here is on what the exporter was handed** — the status and reason
that went out on the wire. None of them read a private tracker flag: a guard can be
deleted while the flags it sets stay exactly as they were, so a test that reads
`_finalized` passes on a producer that reports nothing at all.
"""

from __future__ import annotations

import json
import os
from typing import Any
from unittest import mock

from cmpnd.optimizers import resume, tracker

RUN_ID = "op_recorded"


class _RecordingExporter:
    """Captures what a producer actually said about a run.

    `records` holds one `(status, error_message)` pair per **full-record** write —
    the creating write, the interrupted write and the terminal write are the same
    verb on this contract, and the status is what distinguishes them. `progress`
    holds the narrow heartbeat payloads, which carry no status and therefore cannot
    stand in for any of the above.
    """

    def __init__(self) -> None:
        self.records: list[tuple[str, str | None]] = []
        self.progress: list[dict[str, Any]] = []

    def _record(self, trk: Any) -> None:
        self.records.append((trk.status, trk.error_message))

    # Reserve-then-PUT: the real contract returns a server-assigned id or raises.
    def export_optimization_start(self, trk: Any) -> str:
        self._record(trk)
        return RUN_ID

    # The blocking full-record write to an id the producer already holds.
    def export_optimization_run(self, trk: Any, run_id: str | None = None) -> None:
        self._record(trk)

    # The full-record write that closes a run.
    def export_optimization_complete(self, trk: Any) -> None:
        self._record(trk)

    def export_optimization_progress(self, trk: Any) -> None:
        self.progress.append(trk.to_progress_dict())

    # --- what the assertions ask -------------------------------------------------

    @property
    def statuses(self) -> list[str]:
        return [status for status, _ in self.records]

    @property
    def terminal(self) -> list[tuple[str, str | None]]:
        """The writes that settle a run. `interrupted` is deliberately absent."""
        return [r for r in self.records if r[0] in ("completed", "failed", "cancelled")]

    @property
    def interrupted(self) -> list[tuple[str, str | None]]:
        return [r for r in self.records if r[0] == "interrupted"]


def _checkpoint(log_dir: str) -> None:
    """Create gepa's own checkpoint, the way a run that got past iteration 1 does."""
    os.makedirs(log_dir, exist_ok=True)
    with open(os.path.join(log_dir, "gepa_state.bin"), "wb") as f:
        f.write(b"gepa state")


def _drop_checkpoint(log_dir: str) -> None:
    os.remove(os.path.join(log_dir, "gepa_state.bin"))


def _started_run(exp: _RecordingExporter, log_dir: str | None) -> tracker.OptimizationTracker:
    """A tracker that has start()ed, so it holds a server-assigned id (and, with a
    `log_dir`, has written the sidecar that names this run)."""
    trk = tracker.OptimizationTracker(
        optimizer_type="gepa",
        program_name="p",
        config={"log_dir": log_dir} if log_dir else {},
    )
    with mock.patch("cmpnd.exporter.get_exporter", return_value=exp):
        trk.start()
    assert trk.optimization_run_id == RUN_ID
    return trk


def test_a_checkpoint_and_a_sidecar_naming_this_run_report_interrupted(tmp_path):
    log_dir = str(tmp_path / "gepa")
    exp = _RecordingExporter()
    trk = _started_run(exp, log_dir)
    _checkpoint(log_dir)

    with mock.patch("cmpnd.exporter.get_exporter", return_value=exp):
        trk.finalize_error(RuntimeError("power cut"))

    assert exp.interrupted == [("interrupted", "power cut")], exp.records
    assert exp.terminal == [], exp.records


def test_no_checkpoint_settles_the_run_terminally(tmp_path):
    """A `log_dir` alone promises nothing: gepa with no `gepa_state.bin` starts over,
    under a run id this row will never see."""
    log_dir = str(tmp_path / "gepa")
    exp = _RecordingExporter()
    trk = _started_run(exp, log_dir)  # writes the sidecar, but no checkpoint exists

    with mock.patch("cmpnd.exporter.get_exporter", return_value=exp):
        trk.finalize_error(RuntimeError("died before the first checkpoint"))

    assert exp.interrupted == [], exp.records
    assert exp.terminal == [("failed", "died before the first checkpoint")], exp.records


def test_a_checkpoint_without_a_sidecar_settles_the_run_terminally(tmp_path):
    """gepa would continue its state; the SDK would mint a *fresh* id for it. This row
    is not the one that gets continued, so its failure is final."""
    log_dir = str(tmp_path / "gepa")
    exp = _RecordingExporter()
    trk = _started_run(exp, log_dir)
    _checkpoint(log_dir)
    os.remove(resume.sidecar_path(log_dir))

    with mock.patch("cmpnd.exporter.get_exporter", return_value=exp):
        trk.finalize_error(RuntimeError("boom"))

    assert exp.interrupted == [], exp.records
    assert exp.terminal == [("failed", "boom")], exp.records


def test_a_checkpoint_with_an_unreadable_sidecar_settles_the_run_terminally(tmp_path):
    log_dir = str(tmp_path / "gepa")
    exp = _RecordingExporter()
    trk = _started_run(exp, log_dir)
    _checkpoint(log_dir)
    with open(resume.sidecar_path(log_dir), "w", encoding="utf-8") as f:
        f.write("{not json at all")

    with mock.patch("cmpnd.exporter.get_exporter", return_value=exp):
        trk.finalize_error(RuntimeError("boom"))

    assert exp.interrupted == [], exp.records
    assert exp.terminal == [("failed", "boom")], exp.records


def test_a_sidecar_naming_a_different_run_settles_the_run_terminally(tmp_path):
    """The resume would re-adopt someone else's id, so leaving THIS row open would
    hang it on a promise nothing can keep."""
    log_dir = str(tmp_path / "gepa")
    exp = _RecordingExporter()
    trk = _started_run(exp, log_dir)
    _checkpoint(log_dir)
    with open(resume.sidecar_path(log_dir), "w", encoding="utf-8") as f:
        json.dump({"run_id": "op_somebodyelse", "program_id": None, "start_time": None}, f)

    with mock.patch("cmpnd.exporter.get_exporter", return_value=exp):
        trk.finalize_error(RuntimeError("boom"))

    assert exp.interrupted == [], exp.records
    assert exp.terminal == [("failed", "boom")], exp.records


def test_a_run_that_survives_its_interruption_and_completes_posts_completed_with_no_error(tmp_path):
    """The completing write carries `status` and `error_message` together, so a run
    that outlived a reported interruption must not land as `completed` still wearing
    the exception — which renders as a red error panel on a successful run."""
    log_dir = str(tmp_path / "gepa")
    exp = _RecordingExporter()
    trk = _started_run(exp, log_dir)
    _checkpoint(log_dir)

    with mock.patch("cmpnd.exporter.get_exporter", return_value=exp):
        trk.finalize_error(RuntimeError("transient provider outage"))
        trk.finalize()

    assert exp.interrupted == [("interrupted", "transient provider outage")], exp.records
    assert exp.terminal == [("completed", None)], exp.records


def test_a_second_reversible_failure_reports_again(tmp_path):
    """There is no "already reported" short circuit: the classification is a property
    of the disk at the moment of asking, and a second interruption is news."""
    log_dir = str(tmp_path / "gepa")
    exp = _RecordingExporter()
    trk = _started_run(exp, log_dir)
    _checkpoint(log_dir)

    with mock.patch("cmpnd.exporter.get_exporter", return_value=exp):
        trk.finalize_error(RuntimeError("first"))
        trk.finalize_error(RuntimeError("second"))

    assert exp.interrupted == [("interrupted", "first"), ("interrupted", "second")], exp.records
    assert exp.terminal == [], exp.records


def test_a_second_failure_whose_checkpoint_vanished_settles_terminally(tmp_path):
    """Re-classification cuts both ways: reporting `interrupted` once must not commit
    the producer to leaving the row open forever."""
    log_dir = str(tmp_path / "gepa")
    exp = _RecordingExporter()
    trk = _started_run(exp, log_dir)
    _checkpoint(log_dir)

    with mock.patch("cmpnd.exporter.get_exporter", return_value=exp):
        trk.finalize_error(RuntimeError("first"))
        _drop_checkpoint(log_dir)
        trk.finalize_error(RuntimeError("second"))

    assert exp.interrupted == [("interrupted", "first")], exp.records
    assert exp.terminal == [("failed", "second")], exp.records


def test_nothing_lands_after_a_terminal_flush(tmp_path):
    """A terminal verdict is an answer, and an answer is never overwritten — not by a
    later `finalize()`, and not by a checkpoint appearing after the fact."""
    log_dir = str(tmp_path / "gepa")
    exp = _RecordingExporter()
    trk = _started_run(exp, log_dir)

    with mock.patch("cmpnd.exporter.get_exporter", return_value=exp):
        trk.finalize_error(RuntimeError("final"))
        _checkpoint(log_dir)
        trk.finalize_error(RuntimeError("later"))
        trk.finalize()

    assert exp.terminal == [("failed", "final")], exp.records
    assert exp.interrupted == [], exp.records


def test_on_error_with_will_continue_false_posts_no_terminal_record():
    """`will_continue=False` is gepa's statement about its own control flow past this
    error, not a statement that the run is over. The engine's sole emitter of the event
    is immediately followed by `raise e`, so the compile wrapper sees the same failure
    and is the one place that knows whether `compile()` returned or raised."""
    from cmpnd.optimizers.gepa_callback import CmpndGEPACallback

    exp = _RecordingExporter()
    trk = _started_run(exp, None)
    cb = CmpndGEPACallback(trk)

    with mock.patch("cmpnd.exporter.get_exporter", return_value=exp):
        cb.on_error({"iteration": 3, "exception": ValueError("something broke"), "will_continue": False})

    assert exp.terminal == [], exp.records
    assert exp.interrupted == [], exp.records
    assert exp.statuses == ["running"], exp.records


def test_a_bare_keyboard_interrupt_reports_its_type_name(tmp_path):
    """`str(KeyboardInterrupt())` is `""`. An interrupted row whose reason is empty
    reads as a stopped run nobody can explain, so fall back to the type name."""
    log_dir = str(tmp_path / "gepa")
    exp = _RecordingExporter()
    trk = _started_run(exp, log_dir)
    _checkpoint(log_dir)

    with mock.patch("cmpnd.exporter.get_exporter", return_value=exp):
        trk.finalize_error(KeyboardInterrupt())

    assert exp.interrupted == [("interrupted", "KeyboardInterrupt")], exp.records


def test_an_export_failure_on_the_interrupted_path_never_masks_the_run_error(tmp_path):
    """The interrupted write is the last thing the process says before the optimizer
    exception re-raises. A telemetry outage must not become the exception the user sees."""
    log_dir = str(tmp_path / "gepa")
    exp = _RecordingExporter()
    trk = _started_run(exp, log_dir)
    _checkpoint(log_dir)
    exp.export_optimization_run = mock.Mock(side_effect=RuntimeError("network down"))  # pyright: ignore[reportAttributeAccessIssue]

    with mock.patch("cmpnd.exporter.get_exporter", return_value=exp):
        trk.finalize_error(RuntimeError("power cut"))  # must not raise

    assert exp.terminal == [], exp.records
