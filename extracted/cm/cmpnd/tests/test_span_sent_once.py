"""Every span the SDK produces reaches the server exactly once.

A span has two routes to the server: ``POST /api/v1/traces/{id}/spans``, and its
trace's own body on ``POST /api/v1/traces``. Both write the same trace's rows, so
a span taking both at once is two concurrent writers over one trace, and it is
double upload for whoever is paying for the bandwidth. The exporter's flush is
the one place that picks a route, so these tests drive the real callback into a
real ``BatchExporter`` over a mock transport and count what the wire carries.
"""

from __future__ import annotations

from typing import Any
from unittest import mock

import dspy
import httpx
import pytest

import cmpnd
from cmpnd.configuration import Config
from cmpnd.exporter import BatchExporter
from tests._exporter_helpers import WHOLE_TRACE_PATHS, decode_body, decode_records
from tests.e2e import fake_lm
from tests.test_eval_trace_grouping import (  # noqa: F401  (autouse fixtures)
    CapitalQA,
    RecordingExporter,
    _fake_provider,
    _sdk_configured,
)

pytest.importorskip("dspy")


class _Wire:
    """Captures what the exporter puts on the wire."""

    def __init__(self) -> None:
        self.requests: list[httpx.Request] = []

    def handler(self, request: httpx.Request) -> httpx.Response:
        self.requests.append(request)
        return httpx.Response(200, json={"status": "ok"})

    def span_ids_by_route(self) -> dict[str, list[str]]:
        """span_id -> the request paths that carried it, one entry per carry."""
        seen: dict[str, list[str]] = {}
        for request in self.requests:
            path = request.url.path
            payload = decode_body(request)
            spans: list[dict[str, Any]] = []
            if path.endswith("/spans"):
                spans = payload.get("spans", [])
            elif path == "/api/v1/traces":
                spans = payload.get("spans", [])
            elif path == "/api/v1/traces/batch":
                for trace in payload:
                    spans.extend(trace.get("spans", []))
            for span in spans:
                seen.setdefault(str(span["span_id"]), []).append(path)
        return seen


def _exporter(wire: _Wire) -> BatchExporter:
    config = Config(api_key="test", endpoint="http://localhost:9999")
    exporter = BatchExporter(config, transport=httpx.MockTransport(wire.handler))
    return exporter


class ManualStepProgram(dspy.Module):
    """A program that opens a span of its own — the shape that puts a ``span``
    item and its trace's ``trace`` item in the same flush."""

    def __init__(self) -> None:
        super().__init__()
        self.predict = dspy.Predict(CapitalQA)

    def forward(self, question: str) -> Any:
        with cmpnd.start_span("manual_step") as span:
            span.set_attribute("step", "lookup")
        return self.predict(question=question)


def _run_under_exporter(program: dspy.Module) -> _Wire:
    """Run ``program`` with the callback exporting into a real BatchExporter,
    then flush that exporter's whole queue in one batch."""
    from cmpnd.callback import CmpndCallback

    wire = _Wire()
    exporter = _exporter(wire)

    with mock.patch("cmpnd.exporter.ensure_exporter_started"):
        callback = CmpndCallback()

    saved = list(dspy.settings.callbacks or [])
    try:
        dspy.settings.configure(callbacks=[callback])
        with (
            mock.patch("cmpnd.exporter.get_exporter", return_value=exporter),
            dspy.context(lm=dspy.LM(fake_lm.FAKE_MODEL, cache=False)),
        ):
            program(question="What is the capital of France?")
    finally:
        dspy.settings.configure(callbacks=saved)

    batch = []
    for q in (exporter._lifecycle_queue, exporter._detail_queue):
        while not q.empty():
            batch.append(q.get_nowait())
    exporter._flush_batch(batch)
    return wire


def test_a_program_opened_span_is_not_sent_on_both_routes():
    wire = _run_under_exporter(ManualStepProgram())
    carried = wire.span_ids_by_route()

    manual = [routes for routes in carried.values() if len(routes) > 1]
    assert manual == [], f"span sent more than once: {manual}"
    assert carried, "the run produced no spans at all"


def test_every_span_of_a_batched_trace_rides_its_body():
    """A non-streaming trace and its spans in one flush means one POST carries
    all of it, and the per-trace spans route is never called."""
    wire = _run_under_exporter(ManualStepProgram())

    spans_routes = [r for r in wire.requests if r.url.path.endswith("/spans")]
    assert spans_routes == [], f"spans route called for a batched trace: {[r.url.path for r in spans_routes]}"

    names = {
        span["name"]
        for request in wire.requests
        if request.url.path in WHOLE_TRACE_PATHS
        for trace in decode_records(request)
        for span in trace.get("spans", [])
    }
    assert "manual_step" in names
    assert "Predict.forward" in names


def test_callback_does_not_stream_spans_of_a_non_streaming_trace():
    """The classification half of the rule: a span the callback tracked for a
    batched trace is never handed to ``export_span``, whichever thread it ends on."""
    from cmpnd.callback import CmpndCallback

    with mock.patch("cmpnd.exporter.ensure_exporter_started"):
        callback = CmpndCallback()
    recorder = RecordingExporter()

    saved = list(dspy.settings.callbacks or [])
    try:
        dspy.settings.configure(callbacks=[callback])
        with (
            mock.patch("cmpnd.exporter.get_exporter", return_value=recorder),
            dspy.context(lm=dspy.LM(fake_lm.FAKE_MODEL, cache=False)),
        ):
            evaluate = dspy.Evaluate(
                devset=[
                    dspy.Example(question="What is the capital of France?", answer="Paris").with_inputs("question")
                ],
                metric=lambda example, prediction, trace=None: 1.0,
                num_threads=4,
                display_progress=False,
                display_table=False,
            )
            evaluate(dspy.Predict(CapitalQA))
    finally:
        dspy.settings.configure(callbacks=saved)

    streamed = {str(span.span_id) for span in recorder.spans}
    batched = {str(span.span_id) for trace in recorder.traces for span in (trace.spans or [])}
    assert streamed & batched == set()
