"""The SDK records a GEPA run the way the hosted optimizer does.

The fold reads each fact from the GEPA event that states it (`IterationFold`), the
live view follows the open row, and the rows stream to serve's record route by
sequence and attempt before the settle states how many streamed.
"""

from __future__ import annotations

import gzip
import json
import threading
import uuid
from datetime import datetime, timezone
from typing import Any

import httpx
import pytest

from cmpnd.optimizers import gepa_callback, resume, tracker
from cmpnd_ingest.exporter_http import BatchExporter
from cmpnd_ingest.record_stream import RecordStream
from tests import gepa_record_fixture as fixture

RUN_ID = "op_localrunrecord"


def _fold() -> tuple[gepa_callback.IterationFold, list[tracker.IterationData]]:
    left: list[tracker.IterationData] = []
    return gepa_callback.IterationFold(left=left.append, now=fixture.Clock()), left


def _ids(n: int, seed: str) -> list[uuid.UUID]:
    return [uuid.uuid5(uuid.NAMESPACE_URL, f"{seed}{i}") for i in range(n)]


# ---------------------------------------------------------------------------
# The recorded run
# ---------------------------------------------------------------------------


def test_the_recorded_run_folds_into_the_fixture_record() -> None:
    """Every row, candidate and settle scalar of a real GEPA run, byte for byte.

    The events are what GEPA sent (`scripts/record_gepa_events.py`); the record is what
    the fold must make of them. A change to either fails here.
    """
    events = json.loads(fixture.EVENTS.read_text())["events"]
    trk, _ = fixture.replay(events)
    assert fixture.record_of(trk) == json.loads(fixture.RECORD.read_text())


def test_a_rows_score_is_its_parents_and_the_proposals_minibatch_only_adds_traces() -> None:
    """GEPA evaluates the proposed child with ``candidate_idx=None``. That is the
    proposal's minibatch: it never replaces the parent's scores, and its traces are the
    iteration's and the proposal's own."""
    events = json.loads(fixture.EVENTS.read_text())["events"]
    trk, _ = fixture.replay(events)
    accepted = next(r for r in trk.iterations if r.iteration == 4)
    assert accepted.candidate_idx == 0
    assert accepted.eval_scores == [0.0, 0.0, 0.0]  # the seed's minibatch
    assert accepted.eval_mean_score == 0.0
    assert accepted.subsample_score_after == 1.5  # the child's minibatch sum, from the verdict
    assert accepted.result_candidate_idx == 1
    assert len(accepted.eval_trace_ids) == 6
    assert accepted.proposal_eval_trace_ids == accepted.eval_trace_ids[3:]
    assert accepted.budget_remaining == 30


def test_a_skipped_iteration_says_why_in_the_hosted_words() -> None:
    events = json.loads(fixture.EVENTS.read_text())["events"]
    trk, _ = fixture.replay(events)
    skipped = next(r for r in trk.iterations if r.iteration == 6)
    assert skipped.rejection_reason == "All subsample scores perfect for parent 2. Skipping."
    assert skipped.accepted is False
    assert skipped.proposed_instructions == {}


def test_candidates_carry_displacement_and_their_accepted_subsample_sum() -> None:
    events = json.loads(fixture.EVENTS.read_text())["events"]
    trk, _ = fixture.replay(events)
    by_idx = {c.candidate_idx: c for c in trk.candidates}
    assert by_idx[0].displaced_from_pareto_at == 4
    assert by_idx[1].displaced_from_pareto_at == 5
    assert by_idx[2].displaced_from_pareto_at is None
    assert by_idx[1].subsample_score_after == 1.5
    assert trk.best_score == 1.0


# ---------------------------------------------------------------------------
# Merges and rejections, in the order GEPA 0.1.4 sends them
# ---------------------------------------------------------------------------


def test_a_merge_row_is_the_merges_and_names_both_parents() -> None:
    """GEPA scores a merge's valset subsample (``candidate_idx=None``, no parent
    selected) before ``on_merge_attempted`` names it, then accepts it."""
    fold, left = _fold()
    traces = _ids(2, "merge")
    fold.observe("on_iteration_start", {"iteration": 7})
    fold.observe(
        "on_evaluation_end",
        {"iteration": 7, "candidate_idx": None, "parent_ids": [3, 5], "scores": [1.0, 0.5], "trace_ids": traces},
    )
    fold.observe("on_merge_attempted", {"iteration": 7, "parent_ids": [3, 5], "merged_candidate": {"a": "x", "b": "y"}})
    fold.observe("on_merge_accepted", {"iteration": 7, "new_candidate_idx": 6, "parent_ids": [3, 5]})
    accepted = {"iteration": 7, "new_candidate_idx": 6, "new_score": 1.5, "parent_ids": [3, 5]}
    fold.observe("on_candidate_accepted", accepted)
    fold.observe("on_iteration_end", {"iteration": 7, "proposal_accepted": True})

    (row,) = left
    assert row.candidate_idx == 3
    assert row.parent_indices == [3, 5]
    assert row.eval_scores == [1.0, 0.5] and row.eval_mean_score == 0.75
    assert row.eval_trace_ids == traces and row.proposal_eval_trace_ids == []
    assert row.proposed_instructions == {"a": "x", "b": "y"}
    assert (row.accepted, row.result_candidate_idx, row.subsample_score_after) == (True, 6, 1.5)


def test_a_rejected_merge_states_the_merges_sum_and_gepas_reason() -> None:
    fold, left = _fold()
    fold.observe(
        "on_evaluation_end", {"iteration": 3, "candidate_idx": None, "parent_ids": [1, 2], "scores": [0.0, 0.5]}
    )
    fold.observe("on_merge_attempted", {"iteration": 3, "parent_ids": [1, 2], "merged_candidate": {"a": "m"}})
    fold.observe("on_merge_rejected", {"iteration": 3, "parent_ids": [1, 2], "reason": "Merged score 0.5 worse"})
    fold.observe("on_iteration_end", {"iteration": 3, "proposal_accepted": False})

    (row,) = left
    assert (row.accepted, row.rejection_reason, row.subsample_score_after) == (False, "Merged score 0.5 worse", 0.5)
    assert row.subsample_score_before is None  # GEPA states the parents' sums only in the reason
    assert row.result_candidate_idx is None


def test_a_rejected_proposal_keeps_gepas_sums_and_reason() -> None:
    fold, left = _fold()
    fold.observe("on_candidate_selected", {"iteration": 2, "candidate_idx": 1, "candidate": {"a": "p"}})
    fold.observe("on_evaluation_end", {"iteration": 2, "candidate_idx": 1, "scores": [0.5, 1.0]})
    fold.observe("on_proposal_end", {"iteration": 2, "new_instructions": {"a": "q"}})
    fold.observe("on_evaluation_end", {"iteration": 2, "candidate_idx": None, "parent_ids": [1], "scores": [0.0, 0.0]})
    fold.observe("on_candidate_rejected", {"iteration": 2, "old_score": 1.5, "new_score": 0.0, "reason": "not better"})
    fold.observe("on_iteration_end", {"iteration": 2, "proposal_accepted": False})

    (row,) = left
    assert (row.candidate_idx, row.eval_mean_score) == (1, 0.75)
    assert (row.subsample_score_before, row.subsample_score_after) == (1.5, 0.0)
    assert row.rejection_reason == "not better"


def test_an_iteration_that_never_scored_writes_no_row() -> None:
    trk = tracker.OptimizationTracker(optimizer_type="gepa", program_name="P")
    fold = gepa_callback.IterationFold(left=trk.write_row, now=fixture.Clock())
    fold.observe("on_iteration_start", {"iteration": 1})
    fold.observe("on_iteration_end", {"iteration": 1, "proposal_accepted": False})
    assert trk.iterations == []


def test_the_wire_row_uses_null_for_what_nobody_measured() -> None:
    row = tracker.IterationData(iteration=1, start_time=fixture.EPOCH).to_api_dict()
    assert row["eval_mean_score"] is None
    assert row["subsample_score_before"] is None and row["result_candidate_idx"] is None
    assert row["start_time"] == "2026-01-02T03:04:05Z"
    assert row["rejection_reason"] == ""


# ---------------------------------------------------------------------------
# The live view
# ---------------------------------------------------------------------------


def test_a_point_is_the_row_so_far_and_its_texts_ride_it_once() -> None:
    trk = tracker.OptimizationTracker(optimizer_type="gepa", program_name="P")
    fold = gepa_callback.IterationFold(left=trk.write_row, now=fixture.Clock())

    def observe(method: str, event: dict[str, Any]) -> None:
        row = fold.observe(method, event)
        if row is not None:
            trk.follow(row)

    observe("on_candidate_selected", {"iteration": 1, "candidate_idx": 0, "candidate": {"a": "p"}})
    observe("on_evaluation_end", {"iteration": 1, "candidate_idx": 0, "scores": [0.5, 0.5]})
    first = trk.to_progress_dict()
    assert first["iteration_points"] == [
        {
            "iteration_number": 1,
            "eval_mean_score": 0.5,
            "best_so_far": 0.5,
            "candidate_idx": 0,
            "eval_batch_size": 2,
            "parent_indices": [0],
        }
    ]
    trk.mark_progress_delivered(first)

    observe("on_reflective_dataset_built", {"iteration": 1, "candidate_idx": 0, "components": ["a"], "dataset": {}})
    observe("on_proposal_end", {"iteration": 1, "new_instructions": {"a": "q"}})
    with_texts = trk.to_progress_dict()["iteration_points"][0]
    assert with_texts["proposed_instructions"] == {"a": "q"}
    assert with_texts["parent_instructions"] == {"a": "p"}
    trk.mark_progress_delivered(trk.to_progress_dict())

    observe("on_candidate_accepted", {"iteration": 1, "new_candidate_idx": 1, "new_score": 2.0})
    verdict = trk.to_progress_dict()["iteration_points"][0]
    assert verdict["accepted"] is True and verdict["result_candidate_idx"] == 1
    assert "proposed_instructions" not in verdict


def test_a_failed_patch_leaves_everything_pending() -> None:
    trk = tracker.OptimizationTracker(optimizer_type="gepa", program_name="P")
    trk.note_validated(0, [], {"a": "p"}, 0.25, True)
    assert trk.to_progress_dict()["candidates"] == [
        {"candidate_idx": 0, "parent_indices": [], "instructions": {"a": "p"}, "val_aggregate_score": 0.25}
    ]
    assert trk.to_progress_dict()["best_score"] == 0.25
    trk.mark_progress_delivered(trk.to_progress_dict())
    assert "candidates" not in trk.to_progress_dict()


def test_the_heartbeat_names_no_best_score_before_a_validation_does() -> None:
    trk = tracker.OptimizationTracker(optimizer_type="gepa", program_name="P")
    assert "best_score" not in trk.to_progress_dict()


# ---------------------------------------------------------------------------
# Delivery: the record route, by sequence and attempt
# ---------------------------------------------------------------------------


class RecordServe(httpx.BaseTransport):
    """Answers the record routes as serve does, holding rows by sequence."""

    def __init__(self, *, attempt: int = 0, held: int = 0, lose_first_piece: bool = False) -> None:
        self.attempt = attempt
        self.held = held
        self.lose_first_piece = lose_first_piece
        self.requests: list[tuple[str, str, Any]] = []
        self.rows: dict[int, dict[str, Any]] = {}
        self.lock = threading.Lock()

    def handle_request(self, request: httpx.Request) -> httpx.Response:
        raw = request.read()
        if request.headers.get("content-encoding") == "gzip":
            raw = gzip.decompress(raw)
        body = json.loads(raw) if raw else None
        path = request.url.path
        with self.lock:
            self.requests.append((request.method, path, body))
            if path.endswith("/record-attempts"):
                self.attempt += 1
                self.held = min(self.held, body["record_rows"])
                return httpx.Response(200, json={"attempt": self.attempt, "next_sequence": self.held})
            if path.endswith("/iterations"):
                if body["attempt"] != self.attempt:
                    return httpx.Response(410, json={"error": "superseded", "current_attempt": self.attempt})
                if body["sequence"] > self.held:
                    return httpx.Response(409, json={"error": "gap", "expected_sequence": self.held})
                if self.lose_first_piece:
                    # serve took the piece but lost the rows, as a rewind by another
                    # writer would; it now holds fewer than the producer sent.
                    self.lose_first_piece = False
                    return httpx.Response(200, json={"next_sequence": body["sequence"] + len(body["iterations"])})
                for i, row in enumerate(body["iterations"]):
                    self.rows[body["sequence"] + i] = row
                self.held = max(self.held, body["sequence"] + len(body["iterations"]))
                return httpx.Response(200, json={"next_sequence": self.held})
            if request.method == "PUT" and body and "record_rows" in body and body["record_rows"] > self.held:
                return httpx.Response(409, json={"error": "gap", "expected_sequence": self.held})
            if path.endswith("/reserve"):
                return httpx.Response(200, json={"optimization_run_id": RUN_ID})
            return httpx.Response(200, json={})


class _Config:
    api_key = "test-key"
    endpoint = "https://ingest.invalid"
    batch_size = 100
    flush_interval_seconds = 0.05
    max_queue_size = 1000
    max_export_workers = 1


def _tracked(serve: RecordServe, **config: Any) -> tuple[tracker.OptimizationTracker, BatchExporter]:
    exporter = BatchExporter(_Config(), transport=serve)  # pyright: ignore[reportArgumentType]
    trk = tracker.OptimizationTracker(optimizer_type="gepa", program_name="P", config=config)
    trk._exporter_override = exporter
    return trk, exporter


def _row(n: int) -> tracker.IterationData:
    return tracker.IterationData(
        iteration=n, eval_scores=[0.5], eval_mean_score=0.5, start_time=datetime(2026, 1, 1, tzinfo=timezone.utc)
    )


def test_rows_stream_by_sequence_and_the_settle_states_how_many() -> None:
    serve = RecordServe()
    trk, exporter = _tracked(serve)
    trk.start()
    trk.write_row(_row(1))
    trk.write_row(_row(2))
    trk.finalize()
    exporter.shutdown(timeout=5)

    pieces = [body for method, path, body in serve.requests if path.endswith("/iterations")]
    assert pieces and all(p["attempt"] == 0 for p in pieces)
    assert [r["iteration_number"] for r in serve.rows.values()] == [1, 2]
    settle = [body for method, path, body in serve.requests if method == "PUT"][-1]
    assert settle["status"] == "completed"
    assert (settle["record_rows"], settle["record_attempt"]) == (2, 0)
    assert "iterations" not in settle


def test_rows_serve_lost_are_sent_again_from_the_sequence_it_names() -> None:
    serve = RecordServe(lose_first_piece=True)
    trk, exporter = _tracked(serve)
    trk.start()
    trk.write_row(_row(1))
    assert trk.rows_covered(timeout=5) == 1  # serve said it holds one row, but kept none
    trk.write_row(_row(2))
    trk.finalize()
    exporter.shutdown(timeout=5)

    assert sorted(serve.rows) == [0, 1]
    assert serve.rows[0]["iteration_number"] == 1
    settle = [body for method, path, body in serve.requests if method == "PUT"][-1]
    assert settle["record_rows"] == 2


def test_a_resumed_run_begins_an_attempt_rewound_to_the_rows_its_checkpoint_covers(tmp_path: Any) -> None:
    log_dir = str(tmp_path)
    (tmp_path / "gepa_state.bin").write_bytes(b"state")
    resume.write_run_id(log_dir, RUN_ID, None, None, record_rows=3)
    serve = RecordServe(held=5)
    trk, exporter = _tracked(serve, log_dir=log_dir)
    trk.start()
    assert trk.optimization_run_id == RUN_ID
    trk.write_row(_row(4))
    trk.finalize()
    exporter.shutdown(timeout=5)

    begin = [body for _, path, body in serve.requests if path.endswith("/record-attempts")]
    assert begin == [{"record_rows": 3}]
    piece = next(body for _, path, body in serve.requests if path.endswith("/iterations"))
    assert (piece["attempt"], piece["sequence"]) == (1, 3)
    settle = [body for method, _, body in serve.requests if method == "PUT"][-1]
    assert (settle["record_rows"], settle["record_attempt"]) == (4, 1)


def test_a_checkpoint_states_the_rows_serve_holds(tmp_path: Any) -> None:
    serve = RecordServe()
    trk, exporter = _tracked(serve, log_dir=str(tmp_path))
    trk.start()
    trk.write_row(_row(1))
    trk.note_checkpoint()
    exporter.shutdown(timeout=5)
    assert resume.read_record_rows(str(tmp_path)) == 1


def test_a_checkpoint_an_older_sdk_wrote_keeps_the_run_on_whole_records(tmp_path: Any) -> None:
    (tmp_path / "gepa_state.bin").write_bytes(b"state")
    resume.write_run_id(str(tmp_path), RUN_ID, None, None)
    serve = RecordServe()
    trk, exporter = _tracked(serve, log_dir=str(tmp_path))
    trk.start()
    trk.write_row(_row(1))
    trk.finalize()
    exporter.shutdown(timeout=5)

    assert not any(path.endswith(("/iterations", "/record-attempts")) for _, path, _ in serve.requests)
    settle = [body for method, _, body in serve.requests if method == "PUT"][-1]
    assert [r["iteration_number"] for r in settle["iterations"]] == [1]


def test_a_serve_without_the_record_route_takes_the_rows_in_the_settle() -> None:
    class OldServe(RecordServe):
        def handle_request(self, request: httpx.Request) -> httpx.Response:
            if request.method == "POST" and request.url.path.endswith("/iterations"):
                return httpx.Response(405)
            return super().handle_request(request)

    serve = OldServe()
    trk, exporter = _tracked(serve)
    trk.start()
    trk.write_row(_row(1))
    trk.finalize()
    exporter.shutdown(timeout=5)
    settle = [body for method, _, body in serve.requests if method == "PUT"][-1]
    assert "record_rows" not in settle
    assert [r["iteration_number"] for r in settle["iterations"]] == [1]


@pytest.mark.parametrize("status", [404, 410])
def test_a_stream_serve_stops_drops_nothing_it_holds(status: int) -> None:
    def post(attempt: int, sequence: int, rows: list[dict[str, Any]]) -> int:
        request = httpx.Request("POST", "https://ingest.invalid/x")
        raise httpx.HTTPStatusError("stop", request=request, response=httpx.Response(status, request=request))

    stream = RecordStream(post, attempt=0, next_sequence=2)
    stream.append({"iteration_number": 1})
    assert stream.flush(5) is False
    assert stream.stopped is not None and stream.next_sequence() == 2


def test_closing_a_stream_stops_its_sender() -> None:
    stream = RecordStream(lambda attempt, sequence, rows: sequence + len(rows), attempt=0, next_sequence=0)
    stream.append({"iteration_number": 1})
    assert stream.flush(5) is True
    sender = stream._thread
    assert sender is not None and sender.is_alive()

    stream.close(timeout=5)

    assert not sender.is_alive()
    assert stream.next_sequence() == 1
    stream.append({"iteration_number": 2})  # a closed stream takes no more rows
    assert stream.written() == 1


def test_the_run_end_stops_its_record_streams_sender() -> None:
    serve = RecordServe()
    trk, exporter = _tracked(serve)
    trk.start()
    trk.write_row(_row(1))
    stream = trk._record
    assert stream is not None

    trk.finalize()
    exporter.shutdown(timeout=5)

    assert stream._thread is not None and not stream._thread.is_alive()
    settle = [body for method, _, body in serve.requests if method == "PUT"][-1]
    assert settle["record_rows"] == 1


class SlowServe(RecordServe):
    """Holds each record piece until the test lets it through."""

    def __init__(self, **kwargs: Any) -> None:
        super().__init__(**kwargs)
        self.let_through = threading.Event()

    def handle_request(self, request: httpx.Request) -> httpx.Response:
        if request.url.path.endswith("/iterations"):
            self.let_through.wait(10)
        return super().handle_request(request)


def test_a_checkpoint_keeps_the_rows_it_covers_that_serve_had_not_acknowledged(
    tmp_path: Any, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The checkpoint states the rows GEPA's state covers. When serve acknowledges one
    only after the checkpoint's wait ran out, the resumed run keeps it, since GEPA will
    not run that iteration again."""
    monkeypatch.setattr(tracker, "_CHECKPOINT_ACK_SECONDS", 0.05)
    log_dir = str(tmp_path)
    serve = SlowServe()
    first, first_exporter = _tracked(serve, log_dir=log_dir)
    first.start()
    first.write_row(_row(1))
    first.note_checkpoint()
    assert resume.read_record_rows(log_dir) == 1
    assert serve.held == 0  # the wait ran out before serve acknowledged the row
    serve.let_through.set()
    assert first._record is not None and first._record.flush(5)
    first_exporter.shutdown(timeout=5)  # the process dies before it settles

    (tmp_path / "gepa_state.bin").write_bytes(b"state")
    second, second_exporter = _tracked(serve, log_dir=log_dir)
    second.start()
    second.write_row(_row(2))
    second.finalize()
    second_exporter.shutdown(timeout=5)

    begin = [body for _, path, body in serve.requests if path.endswith("/record-attempts")]
    assert begin == [{"record_rows": 1}]
    assert [serve.rows[i]["iteration_number"] for i in sorted(serve.rows)] == [1, 2]
    settle = [body for method, _, body in serve.requests if method == "PUT"][-1]
    assert (settle["record_rows"], settle["record_attempt"]) == (2, 1)


def test_a_failed_compile_writes_the_scored_iteration_it_cut_short() -> None:
    """The failure ends the optimization inside an iteration that scored. Its row
    leaves the fold at the failure, with no verdict, and the closing record holds it."""
    serve = RecordServe()
    trk, exporter = _tracked(serve)
    callback = gepa_callback.CmpndGEPACallback(trk, now=fixture.Clock())
    trk.start()
    callback.on_candidate_selected({"iteration": 1, "candidate_idx": 0, "candidate": {"a": "p"}})
    callback.on_evaluation_end({"iteration": 1, "candidate_idx": 0, "scores": [0.5, 1.0]})

    trk.finalize_error(RuntimeError("the reflection LM refused"))
    exporter.shutdown(timeout=5)

    assert [r["iteration_number"] for r in serve.rows.values()] == [1]
    (row,) = serve.rows.values()
    assert row["eval_mean_score"] == 0.75 and row["accepted"] is None and row["end_time"]
    settle = [body for method, _, body in serve.requests if method == "PUT"][-1]
    assert settle["status"] == "failed" and settle["record_rows"] == 1
