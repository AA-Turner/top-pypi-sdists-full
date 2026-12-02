"""A run that settled or is paused answers its producer 409 with a code, and the SDK stops.

A cancel settles a run while its producer's last batch is in flight, so the producer's
last heartbeat or record piece meets serve's 409 ``run_settled`` in the normal course
(docs/ingest-protocol.md, "A run that is no longer open answers 409"). The SDK stops
sending to the run, retries nothing and logs at INFO, never WARNING.
"""

from __future__ import annotations

import logging
import threading
from typing import Any

import httpx
import pytest

from cmpnd.configuration import Config
from cmpnd.exporter import BatchExporter, ExportItem
from cmpnd.optimizers.tracker import IterationData, OptimizationTracker
from cmpnd_ingest.record_stream import RecordStream
from cmpnd_ingest.run_closed import closed_run_status


def _settled(status: str = "cancelled", code: str = "run_settled") -> dict[str, str]:
    return {
        "error": "optimization run has settled",
        "code": code,
        "status": status,
        "optimization_id": "op_abcdefghijkl",
    }


def _response(status: int, body: Any) -> httpx.Response:
    return httpx.Response(status, json=body, request=httpx.Request("POST", "https://ingest.invalid/x"))


@pytest.mark.parametrize(
    ("status", "body", "want"),
    [
        (409, _settled(), "cancelled"),
        (409, _settled("paused", "run_paused"), "paused"),
        (409, {"error": "gap", "expected_sequence": 3}, None),
        (409, {"error": "x", "code": "not_hosted", "status": "running"}, None),
        (404, _settled(), None),
        (409, ["not", "an", "object"], None),
        (409, {"error": "x", "code": ["run_settled"], "status": "cancelled"}, None),
        (409, {"error": "x", "code": {"run_settled": 1}, "status": "cancelled"}, None),
        (409, {"error": "x", "code": "run_settled", "status": ["cancelled"]}, "run_settled"),
    ],
)
def test_closed_run_status_reads_only_a_closed_runs_409(status: int, body: Any, want: str | None) -> None:
    assert closed_run_status(_response(status, body)) == want


def _quiet(caplog: pytest.LogCaptureFixture) -> None:
    loud = [r for r in caplog.records if r.levelno >= logging.WARNING]
    assert loud == [], [r.getMessage() for r in loud]


def test_a_record_stream_stops_on_a_settled_run_without_retrying_or_warning(caplog: pytest.LogCaptureFixture) -> None:
    calls: list[int] = []

    def post(attempt: int, sequence: int, rows: list[dict[str, Any]]) -> int:
        calls.append(sequence)
        response = _response(409, _settled())
        raise httpx.HTTPStatusError("settled", request=response.request, response=response)

    with caplog.at_level(logging.DEBUG):
        stream = RecordStream(post, attempt=0, next_sequence=0)
        stream.append({"iteration_number": 1})
        stream.append({"iteration_number": 2})
        assert stream.flush(5) is False
        stream.close(timeout=5)

    assert calls == [0]
    assert stream.stopped is not None and "cancelled" in stream.stopped
    assert any(r.levelno == logging.INFO and "cancelled" in r.getMessage() for r in caplog.records)
    _quiet(caplog)


@pytest.mark.parametrize("code", [["run_settled"], {"run_settled": 1}])
def test_a_record_stream_answered_with_a_non_string_code_keeps_its_sender(code: Any) -> None:
    """An odd 409 body is no closed-run answer and never kills the sender.

    It is a refusal like any other 4xx: the row is dropped, and the sender goes on to
    send the next one.
    """
    sent: list[int] = []

    def post(attempt: int, sequence: int, rows: list[dict[str, Any]]) -> int:
        sent.append(sequence)
        if len(sent) == 1:
            response = _response(409, {"error": "x", "code": code, "status": "cancelled"})
            raise httpx.HTTPStatusError("odd", request=response.request, response=response)
        return sequence + len(rows)

    stream = RecordStream(post, attempt=0, next_sequence=0)
    stream.append({"iteration_number": 1})
    assert stream.flush(5) is True
    stream.append({"iteration_number": 2})
    assert stream.flush(5) is True
    assert stream.stopped is None and sent == [0, 0]
    stream.close(timeout=5)


def test_a_sender_whose_answer_raises_marks_the_stream_stopped(monkeypatch: pytest.MonkeyPatch) -> None:
    """Whatever applying an answer raises, the stream stops rather than leaving flush waiting."""

    def broken(self: RecordStream, *args: Any) -> None:
        raise RuntimeError("boom")

    monkeypatch.setattr(RecordStream, "_answer", broken)
    stream = RecordStream(lambda attempt, sequence, rows: sequence + len(rows), attempt=0, next_sequence=0)
    stream.append({"iteration_number": 1})
    assert stream.flush(5) is False
    assert stream.stopped is not None and "boom" in stream.stopped
    stream.close(timeout=5)


def test_a_record_streams_sequence_gap_still_resends_from_serves_count() -> None:
    """The gap's 409 carries no code, so the code branch leaves it alone."""
    answers: list[int | dict[str, Any]] = [{"error": "gap", "expected_sequence": 0}]
    sent: list[int] = []

    def post(attempt: int, sequence: int, rows: list[dict[str, Any]]) -> int:
        sent.append(sequence)
        if answers:
            response = _response(409, answers.pop())
            raise httpx.HTTPStatusError("gap", request=response.request, response=response)
        return sequence + len(rows)

    stream = RecordStream(post, attempt=0, next_sequence=0)
    stream.append({"iteration_number": 1})
    assert stream.flush(5) is True
    stream.close(timeout=5)
    assert sent == [0, 0]


class _SettledServe:
    """Answers every progress PATCH 409 run_settled, counting them."""

    def __init__(self) -> None:
        self.requests: list[httpx.Request] = []
        self._lock = threading.Lock()

    def handler(self, request: httpx.Request) -> httpx.Response:
        with self._lock:
            self.requests.append(request)
        return httpx.Response(409, json=_settled())


def test_progress_to_a_settled_run_stops_without_retrying_or_warning(caplog: pytest.LogCaptureFixture) -> None:
    serve = _SettledServe()
    exporter = BatchExporter(
        Config(api_key="test", endpoint="http://localhost:9999"), transport=httpx.MockTransport(serve.handler)
    )
    trk = OptimizationTracker(optimizer_type="GEPA", program_name="P")
    trk.follow(IterationData(iteration=0, eval_scores=[0.5], eval_mean_score=0.5))
    path = f"/api/v1/optimizations/{trk.optimization_run_id}/progress"

    with caplog.at_level(logging.DEBUG):
        exporter._flush_batch([ExportItem(item_type="optimization_progress", data=trk, timestamp=0.0)])
        exporter._flush_batch([ExportItem(item_type="optimization_progress", data=trk, timestamp=0.0)])

    assert [r.url.path for r in serve.requests] == [path], "a settled run's progress is sent once, then never"
    assert exporter._error_count == 0
    assert any(r.levelno == logging.INFO and "cancelled" in r.getMessage() for r in caplog.records)
    _quiet(caplog)


def test_progress_for_a_settled_run_never_reaches_the_queue() -> None:
    """After the 409, a new update is skipped before it takes queue space or bytes."""
    serve = _SettledServe()
    exporter = BatchExporter(
        Config(api_key="test", endpoint="http://localhost:9999"), transport=httpx.MockTransport(serve.handler)
    )
    trk = OptimizationTracker(optimizer_type="GEPA", program_name="P")
    trk.follow(IterationData(iteration=0, eval_scores=[0.5], eval_mean_score=0.5))
    exporter._flush_batch([ExportItem(item_type="optimization_progress", data=trk, timestamp=0.0)])

    exporter.export_optimization_progress(trk)

    assert exporter._detail_queue.qsize() == 0 and exporter._lifecycle_queue.qsize() == 0
    assert exporter._bytes.held == 0
    assert len(serve.requests) == 1


def test_a_forked_child_never_waits_on_the_closed_run_lock_its_parent_held() -> None:
    """A fork while another thread held the lock leaves it held in the child for good.

    The child rebuilds its own lock on its first use of the lane, before it closes the
    run, so its settle reaches serve while the parent's lock is still held.
    """
    import os

    run_id = "op_abcdefghijkl"
    parents = threading.Lock()
    settles: list[bool] = []  # whether the parent's lock was held as each settle arrived

    def handler(request: httpx.Request) -> httpx.Response:
        if request.method == "PUT" and request.url.path == f"/api/v1/optimizations/{run_id}":
            settles.append(parents.locked())
        return httpx.Response(200, json={"optimization_run_id": run_id})

    exporter = BatchExporter(
        Config(api_key="test", endpoint="http://localhost:9999"), transport=httpx.MockTransport(handler)
    )
    trk = OptimizationTracker(optimizer_type="GEPA", program_name="P")
    trk.optimization_run_id = run_id
    exporter._closed_runs_lock = parents
    parents.acquire()  # the parent's other thread, at the fork
    exporter._pid = os.getpid() - 1

    settling = threading.Thread(target=exporter.export_optimization_complete, args=(trk,), daemon=True)
    try:
        settling.start()
        settling.join(5.0)
        assert not settling.is_alive(), "the child waited on its parent's held closed-run lock"
        assert settles == [True], "the settle did not reach serve while the parent's lock was held"
        assert exporter._closed_runs_lock is not parents
        assert run_id in exporter._closed_runs
    finally:
        parents.release()
        exporter.shutdown(timeout=2.0)
