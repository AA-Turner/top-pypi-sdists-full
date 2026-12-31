"""A run's own evidence, updates of its open record, and what it says about its traces."""

import threading

import dspy
import httpx
import pytest

from cmpnd import configuration, context, exporter_http
from cmpnd.optimizers import tracker
from tests import _exporter_helpers

RUN_ID = "op_UPDATED0001"
EVIDENCE = {"kind": "made_up", "count": 1}


class Serve:
    """Answers the optimization routes and keeps each record written to the run."""

    def __init__(self) -> None:
        self.records: list[dict] = []
        self.status = 200
        self.before_answer = lambda: None

    def handle(self, request: httpx.Request) -> httpx.Response:
        if request.url.path.endswith("/reserve"):
            return httpx.Response(201, json={"optimization_run_id": RUN_ID})
        if request.method != "PUT":
            return httpx.Response(404, json={"error": "not found"})
        self.before_answer()
        if self.status == 200:
            self.records.append(_exporter_helpers.decode_body(request))
        return httpx.Response(self.status, json={"optimization_run_id": RUN_ID})


@pytest.fixture
def serve(monkeypatch):
    fake = Serve()
    exporter = exporter_http.BatchExporter(
        configuration.Config(api_key="test", endpoint="http://localhost:9999"),
        transport=httpx.MockTransport(fake.handle),
    )
    monkeypatch.setattr("cmpnd.exporter.get_exporter", lambda: exporter)
    monkeypatch.setattr("cmpnd.dataset_sync.check_dataset_exists", lambda _hash: False)
    yield fake
    context.clear_context()


def started_run() -> tracker.OptimizationTracker:
    trk = tracker.OptimizationTracker(optimizer_type="made_up", program_name="P")
    trainset = [dspy.Example(question="a", answer="b").with_inputs("question")]
    tracker.enrich_from_program(trk, student=dspy.Predict("question -> answer"), trainset=trainset, valset=None)
    trk.start()
    return trk


def test_an_update_carries_the_evidence_and_no_datasets(serve):
    trk = started_run()
    trk.decision_evidence = EVIDENCE
    assert trk.send_record_update() is True

    first, update = serve.records
    assert "decision_evidence" not in first and "datasets" in first
    assert update["decision_evidence"] == EVIDENCE and update["status"] == "running"
    assert update["train_example_hashes"] == first["train_example_hashes"]
    assert not {"datasets", "record_rows", "record_attempt", "iterations"} & set(update)


def test_the_closing_record_carries_the_evidence(serve):
    trk = started_run()
    trk.decision_evidence = EVIDENCE
    trk.finalize()
    assert serve.records[-1]["decision_evidence"] == EVIDENCE
    assert serve.records[-1]["status"] == "completed"


@pytest.mark.parametrize("close", [lambda t: t.finalize(), lambda t: t.finalize_error(ValueError("stopped"))])
def test_a_closed_run_sends_no_update(serve, close):
    trk = started_run()
    close(trk)
    sent = len(serve.records)
    assert trk.send_record_update() is False
    assert len(serve.records) == sent


def test_a_run_without_an_id_sends_no_update(serve):
    assert tracker.OptimizationTracker(optimizer_type="made_up", program_name="P").send_record_update() is False
    assert serve.records == []


def test_a_run_with_iteration_rows_sends_no_update(serve):
    trk = started_run()
    trk.iterations.append(tracker.IterationData(iteration=1, candidate_idx=0))
    assert trk.send_record_update() is False
    assert len(serve.records) == 1


def test_a_refused_update_does_not_raise(serve):
    trk = started_run()
    serve.status = 400
    assert trk.send_record_update() is False


@pytest.mark.parametrize("status", ["completed", "interrupted"])
def test_the_last_report_waits_for_an_update_being_sent(serve, monkeypatch, status):
    trk = started_run()
    monkeypatch.setattr(trk, "_failure_is_reversible", lambda: True)
    report = trk.finalize if status == "completed" else lambda: trk.finalize_error(ValueError("stopped"))
    sending, answer = threading.Event(), threading.Event()

    def hold() -> None:
        sending.set()
        assert answer.wait(10)

    serve.before_answer = hold
    update = threading.Thread(target=trk.send_record_update)
    update.start()
    assert sending.wait(10)
    serve.before_answer = lambda: None
    close = threading.Thread(target=report)
    close.start()
    close.join(0.2)
    assert close.is_alive()
    answer.set()
    update.join(10)
    close.join(10)
    assert [record["status"] for record in serve.records] == ["running", "running", status]


def test_a_describer_answers_for_its_own_run_only():
    said = context.TraceDescription(phase="metric", labels={"role": "reader"})
    context.set_trace_describer(RUN_ID, lambda trace_id: said)
    try:
        assert context.describe_trace(RUN_ID, "t") == said
        assert context.describe_trace("op_OTHER000001", "t") == context.TraceDescription()
        assert context.describe_trace(None, "t") == context.TraceDescription()
    finally:
        context.set_trace_describer(RUN_ID, None)
    assert context.describe_trace(RUN_ID, "t") == context.TraceDescription()


def test_a_failing_describer_says_nothing(caplog):
    def fail(trace_id):
        raise ValueError("broken")

    for describer in (fail, lambda trace_id: context.TraceDescription(phase="unknown")):
        context.set_trace_describer(RUN_ID, describer)
        assert context.describe_trace(RUN_ID, "t") == context.TraceDescription()
    context.set_trace_describer(RUN_ID, None)
    assert "description failed" in caplog.text
