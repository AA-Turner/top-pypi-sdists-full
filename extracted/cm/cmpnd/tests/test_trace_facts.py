"""A trace's facts are fixed by its stage, and keep their identities through delivery."""

from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone
from unittest import mock
from uuid import UUID

import httpx
import pytest

from cmpnd.configuration import Config
from cmpnd.exporter import BatchExporter
from cmpnd.trace_lifecycle import StartedTrace, TraceDraft
from cmpnd_ingest.bodies import SealedBody, completed_trace_body, trace_finalize_body, trace_start_body
from cmpnd_ingest.exporter_http import ExportItem
from tests._exporter_helpers import decode_body, decode_records
from tests.ingest_conformance import CapturingTransport, IngestSpec

START = datetime(2020, 1, 2, tzinfo=timezone.utc)
END = START + timedelta(seconds=7)


def _draft() -> TraceDraft:
    return TraceDraft(
        module_class="Answer",
        signature_input_fields=["question"],
        signature_output_fields=["answer"],
        tags={"environment": "test"},
        metadata={"keep": "first"},
        project_tags=["reports"],
        labels={"remove": "old"},
    )


def _trace() -> StartedTrace:
    return _draft().start(at=START)


def _exporter(requests: list[httpx.Request]) -> BatchExporter:
    def capture(request: httpx.Request) -> httpx.Response:
        requests.append(request)
        return httpx.Response(200, json={"status": "ok"})

    config = Config(api_key="test", endpoint="http://trace.test")
    return BatchExporter(config, transport=httpx.MockTransport(capture))


def test_a_draft_changed_after_it_started_cannot_reach_the_trace():
    requests: list[httpx.Request] = []
    exporter = _exporter(requests)
    draft = _draft()
    trace = draft.start(at=START)
    exporter.export_trace_start(trace.start_record())
    draft.module_class = "Changed"
    draft.signature_input_fields.append("late")
    assert draft.project_tags is not None
    draft.project_tags.append("late")
    exporter._flush_batch(exporter._drain_pending())

    (body,) = [decode_body(request) for request in requests]
    labels = body["metadata_facts"][0]["labels"]["set"]
    assert labels["dspy.module_class"] == "Answer"
    assert body["started_fact"]["signature_input_fields"] == ["question"]
    assert labels["project"] == ["reports"]


@pytest.mark.parametrize("split_flush", [False, True])
def test_split_and_coalesced_exports_keep_one_started_fact(split_flush):
    requests: list[httpx.Request] = []
    exporter = _exporter(requests)
    trace = _trace()
    original = trace_start_body(trace.start_record())["started_fact"]
    exporter.export_trace_start(trace.start_record())
    if split_flush:
        exporter._flush_batch(exporter._drain_pending())

    trace.change_labels(set={"keep": "last"})
    trace.change_labels(set={"added": "new"}, remove=["remove"])
    completed = trace.end(at=END)
    exporter.export_trace(completed)
    exporter._flush_batch(exporter._drain_pending())

    bodies = [record for request in requests for record in decode_records(request)]
    full = bodies[-1]
    assert full["started_fact"] == original
    assert full["started_fact"]["start_time"] == START.isoformat()
    assert full["metadata_facts"][0]["labels"]["set"]["dspy.module_class"] == "Answer"
    assert full["completion_fact"]["duration_ns"] == 7_000_000_000
    # Each label change after the start is a fact of its own.
    assert [fact["labels"] for fact in full["metadata_facts"][1:]] == [
        {"set": {"keep": "last"}},
        {"set": {"added": "new"}, "remove": ["remove"]},
    ]
    assert len(requests) == (2 if split_flush else 1)
    if split_flush:
        assert bodies[0]["started_fact"] == original


def test_fact_kinds_have_independent_identities_and_every_body_shares_them():
    trace = _trace()
    start = trace_start_body(trace.start_record())
    completed = trace.end(at=END)
    whole = completed_trace_body(completed)
    completion = whole["completion_fact"]
    assert completion["producer_sequence"] == 1
    assert completion["duration_ns"] == 7_000_000_000
    ids = [whole["started_fact"]["fact_id"], completion["fact_id"], whole["metadata_facts"][0]["fact_id"]]
    assert len(set(ids)) == 3
    assert all(UUID(value).version == 4 for value in ids)
    assert start["started_fact"] == whole["started_fact"]
    assert trace_finalize_body(completed)["completion_fact"] == completion
    assert completed_trace_body(completed) == whole


def test_label_changes_distinguish_assignments_removals_and_no_change():
    trace = TraceDraft(labels={"keep": "first", "remove": "old"}, project_tags=[]).start(at=START)
    (original,) = trace.metadata_facts
    trace.change_labels(set={"keep": "last", "added": "new"}, remove=["remove"])
    trace.change_labels(remove=["added"])
    trace.change_labels(set={"keep": "last"})  # no change, so no fact
    facts = completed_trace_body(trace.end(at=END))["metadata_facts"]
    assert len(facts) == 3
    assert facts[0]["fact_id"] == str(original.fact_id)
    assert facts[1]["labels"] == {"set": {"added": "new", "keep": "last"}, "remove": ["remove"]}
    assert facts[2]["labels"] == {"remove": ["added"]}
    assert all(fact.keys() == {"fact_id", "labels"} for fact in facts)


def test_user_code_cannot_set_or_remove_a_reserved_label():
    trace = _trace()
    with pytest.raises(ValueError, match="reserved"):
        trace.change_labels(set={"cmpnd.sdk.version": "9"})
    with pytest.raises(ValueError, match="reserved"):
        trace.change_labels(remove=["dspy.module_class"])
    with pytest.raises(ValueError, match="string or a list of strings"):
        trace.change_labels(set={"count": 3})  # type: ignore[dict-item]


def test_a_sealed_body_shares_no_state_with_its_source_or_its_reader():
    completed = _trace().end(at=END)
    saved = completed_trace_body(completed)
    body = SealedBody(saved)
    expected = json.loads(json.dumps(body.payload))
    saved["started_fact"]["signature_name"] = "outside mutation"  # type: ignore[index]
    body.payload["metadata_facts"][0]["labels"]["set"]["keep"] = "reader mutation"  # type: ignore[index]
    body.wire_dict()["started_fact"]["program_id"] = "p_stamped"  # type: ignore[index]
    assert body.payload == expected
    assert body.trace_id == expected["trace_id"]


def test_a_trace_with_no_label_change_reports_its_start_labels_once():
    trace = TraceDraft(project_tags=[], labels={}).start(at=START)
    start = trace_start_body(trace.start_record())
    completed = trace.end(at=END)
    for body in (start, completed_trace_body(completed), trace_finalize_body(completed)):
        # The start's labels are the one fact, and no later change follows.
        assert len(body["metadata_facts"]) == 1
        assert body["metadata_facts"][0].keys() == {"fact_id", "labels"}


@pytest.mark.parametrize("omit_fact", ["started_fact", "metadata_facts"])
def test_coalescing_keeps_a_start_whose_facts_the_whole_body_lacks(omit_fact):
    """The flush folds a start into its trace's whole body only when the body carries
    every fact of the start."""
    requests: list[httpx.Request] = []
    exporter = _exporter(requests)
    trace = _trace()
    exporter.export_trace_start(trace.start_record())
    finished = completed_trace_body(trace.end(at=END))
    finished.pop(omit_fact)
    exporter._enqueue(ExportItem("trace", SealedBody(finished), 0.0, trace.export_context))
    exporter._flush_batch(exporter._drain_pending())
    assert len(requests) == 2
    start = next(decode_body(request) for request in requests if request.url.path.endswith("/start"))
    assert start[omit_fact] == trace_start_body(trace.start_record())[omit_fact]


def test_labels_are_scrubbed_before_they_are_reported():
    trace = TraceDraft(
        tags={"tag\ud800": "value\x00"},
        metadata={"user\ud800": "first", "user": "last\x00"},
        project_tags=[],
        labels={},
    ).start(at=START)
    initial = trace_start_body(trace.start_record())["metadata_facts"][0]["labels"]["set"]
    assert initial["tag"] == "value"
    assert initial["user"] == "last"


@pytest.mark.parametrize("streaming,send_start", [(False, True), (False, False), (True, True)])
def test_the_callback_reports_creation_at_start_and_completion_at_end(streaming, send_start):
    import dspy

    from cmpnd import configuration, context
    from cmpnd.callback import CmpndCallback
    from cmpnd.models import SpanType

    requests: list[httpx.Request] = []
    exporter = _exporter(requests)
    predictor = dspy.Predict("question -> answer")
    context.clear_context()
    with (
        mock.patch.object(configuration, "_config", exporter._config),
        mock.patch("cmpnd.exporter.ensure_exporter_started", autospec=True),
        mock.patch("cmpnd.exporter.get_exporter", autospec=True, return_value=exporter),
    ):
        callback = CmpndCallback(stream_trace_starts=send_start)
        kind = SpanType.RLM if streaming else SpanType.PREDICT
        with mock.patch.object(callback, "_get_span_type_for_module", autospec=True, return_value=kind):
            callback.on_module_start("root", predictor, {"question": "original"})
        trace = context.get_current_trace()
        assert trace is not None
        started = trace_start_body(trace.start_record())["started_fact"]
        assert started["root_span_type"] == kind.value
        trace.change_labels(set={"correlation": "known later"})
        callback.on_module_end("root", dspy.Prediction(answer="done"), None)
        exporter._flush_batch(exporter._drain_pending())
    context.clear_context()
    bodies = [record for request in requests if "/spans" not in request.url.path for record in decode_records(request)]
    finished = next(body for body in bodies if "completion_fact" in body)
    assert finished["completion_fact"]["producer_sequence"] == 1
    assert finished["completion_fact"]["status"] == "ok"
    assert finished["metadata_facts"][-1]["labels"]["set"] == {"correlation": "known later"}
    if streaming:
        assert "started_fact" not in finished
        assert next(body["started_fact"] for body in bodies if "started_fact" in body) == started
    else:
        assert finished["started_fact"] == started


def test_standalone_optimizer_lm_report_carries_each_fact_kind():
    import dspy

    from cmpnd import configuration, context
    from cmpnd.callback import CmpndCallback

    requests: list[httpx.Request] = []
    exporter = _exporter(requests)
    lm = dspy.LM("openai/test", cache=False)
    lm.history = []
    context.clear_context()
    with (
        mock.patch.object(configuration, "_config", exporter._config),
        mock.patch("cmpnd.exporter.ensure_exporter_started", autospec=True),
        mock.patch("cmpnd.exporter.get_exporter", autospec=True, return_value=exporter),
    ):
        callback = CmpndCallback()
        callback._active_optimization_run_id = "op_test"
        callback.on_lm_start("reflection", lm, {})
        callback.on_lm_end("reflection", None, None)
        exporter._flush_batch(exporter._drain_pending())
    context.clear_context()
    (body,) = [record for request in requests for record in decode_records(request)]
    assert body["started_fact"]["optimization_run_id"] == "op_test"
    assert body["completion_fact"]["producer_sequence"] == 1
    assert body["metadata_facts"][0]["labels"]["set"]["cmpnd.optimization.phase"] == "reflection"
    assert "tags" not in body


def test_cli_label_patch_sends_an_independent_fact_over_real_client():
    from argparse import Namespace

    from cmpnd.cli.api_client import ApiClient
    from cmpnd.cli.commands.traces import handle_update

    requests: list[httpx.Request] = []

    def capture(request: httpx.Request) -> httpx.Response:
        requests.append(request)
        return httpx.Response(200, json={"trace_id": "trace", "dropped_labels": []})

    wire = httpx.Client(transport=httpx.MockTransport(capture))
    with mock.patch("httpx.Client", autospec=True, return_value=wire):
        result = handle_update(
            ApiClient("key", "http://trace.test"), Namespace(id="trace", labels=[("external_id", "order-9")])
        )
    assert result == {"trace_id": "trace", "dropped_labels": []}
    (request,) = requests
    assert request.method == "PATCH"
    assert request.url.path == "/api/v1/traces/trace/labels"
    body = json.loads(request.content)
    assert UUID(body["fact_id"]).version == 4
    assert body == {"fact_id": body["fact_id"], "labels": {"set": {"external_id": "order-9"}}}
    assert "started_fact" not in body and "completion_fact" not in body


def test_http_retry_and_a_resend_preserve_every_fact_identity():
    requests: list[httpx.Request] = []

    def capture(request: httpx.Request) -> httpx.Response:
        requests.append(request)
        return httpx.Response(503 if len(requests) == 1 else 200, json={"retryable": True})

    config = Config(api_key="test", endpoint="http://trace.test")
    exporter = BatchExporter(config, transport=httpx.MockTransport(capture))
    completed = _trace().end(at=END)
    exporter.export_trace(completed)
    with mock.patch.object(exporter, "_wait_before_retry_async", autospec=True, return_value=True):
        exporter._flush_batch(exporter._drain_pending())
    exporter.export_trace(completed)
    exporter._flush_batch(exporter._drain_pending())
    assert len(requests) == 3
    saved = json.loads(json.dumps(completed_trace_body(completed)))
    assert [decode_body(request) for request in requests] == [saved, saved, saved]


def test_a_resent_finalize_carries_one_completion():
    """A completed trace holds one completion fact, so a resent finalize is a replay."""
    transport = CapturingTransport()
    exporter = BatchExporter(Config(api_key="test", endpoint="http://trace.test"), transport=transport)
    trace = TraceDraft(streaming=True, labels={}).start(at=START)
    exporter.export_trace_start(trace.start_record())
    exporter._flush_batch(exporter._drain_pending())
    completed = trace.end(at=END)
    exporter.export_trace_finalize(completed)
    exporter._flush_batch(exporter._drain_pending())
    exporter.export_trace_finalize(completed)
    exporter._flush_batch(exporter._drain_pending())

    spec = IngestSpec.load()
    for request in transport.requests:
        spec.validate(request)
    finalizes = [request.body for request in transport.requests if request.path.endswith("/finalize")]
    assert len(finalizes) == 2
    first, resent = (body["completion_fact"] for body in finalizes)
    assert first["producer_sequence"] == 1
    assert first["duration_ns"] == 7_000_000_000
    assert first["end_time"] == END.isoformat()
    assert resent == first
