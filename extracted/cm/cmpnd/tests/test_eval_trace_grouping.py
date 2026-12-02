"""Trace grouping under ``dspy.Evaluate``, on every ``num_threads`` setting.

``num_threads`` decides which thread a program run executes on, and so whether
the ``Evaluate`` span the SDK pushes is on that thread's span stack when the run
begins. Both paths have to produce the same traces, so every case here is
parameterized over the two of them and neither is free to drift.

They drive a real ``dspy.Evaluate`` over a real ``dspy.Predict`` against the fake
LM: the grouping turns on how DSPy's own executor runs the examples, which a
mocked ``Evaluate`` would model away.
"""

from __future__ import annotations

from typing import Any
from unittest import mock

import dspy
import litellm
import pytest

from cmpnd.configuration import configure
from cmpnd.context import clear_context
from tests import _traced_run
from tests._lifecycle import module_class
from tests.e2e import fake_lm

pytest.importorskip("dspy")

#: Every example the devset asks about, so the fake LM answers deterministically.
_CAPITALS = {
    "What is the capital of France?": "Paris",
    "What is the capital of Italy?": "Rome",
}

#: One rollout of ``dspy.Predict`` under ``ChatAdapter``: the module's own
#: ``Predict.forward`` plus ``ChatAdapter.format``, ``LM.__call__`` and
#: ``ChatAdapter.parse``.
_SPANS_PER_ROLLOUT = 4


class CapitalQA(dspy.Signature):
    """Answer the question with the capital city."""

    question: str = dspy.InputField()
    answer: str = dspy.OutputField()


class RecordingExporter:
    """Captures everything the callback exports, in export order."""

    def __init__(self) -> None:
        self.traces: list[Any] = []
        self.spans: list[Any] = []
        self.trace_starts: list[Any] = []
        self.eval_starts: list[Any] = []
        self.eval_runs: list[Any] = []

    def export_trace(self, trace: Any) -> None:
        self.traces.append(trace)

    def export_span(self, span: Any) -> None:
        self.spans.append(span)

    def export_trace_start(self, trace: Any) -> None:
        self.trace_starts.append(trace)

    def export_trace_finalize(self, trace: Any) -> None:
        self.traces.append(trace)

    def export_eval_start(self, eval_run: Any) -> str:
        self.eval_starts.append(eval_run)
        return f"ev_test{len(self.eval_starts):08d}"

    def export_eval_run(self, eval_run: Any) -> None:
        self.eval_runs.append(eval_run)


def _metric(example: dspy.Example, prediction: dspy.Prediction, trace: object = None) -> float:
    return 1.0 if (prediction.answer or "").strip() else 0.0


@pytest.fixture(autouse=True)
def _fake_provider():
    """Register the deterministic fake LM; restore the provider map afterwards."""
    saved = list(litellm.custom_provider_map)
    fake_lm.register()
    yield
    litellm.custom_provider_map = saved


@pytest.fixture(autouse=True)
def _sdk_configured():
    configure(api_key="test_key", endpoint="http://localhost:8000")
    yield
    clear_context()
    import cmpnd.configuration
    from cmpnd.exporter import shutdown_exporter

    cmpnd.configuration._config = None
    shutdown_exporter()


def _run_evaluate(num_threads: int, *, optimization: bool) -> tuple[Any, RecordingExporter]:
    """Run a real ``dspy.Evaluate`` under the callback; return it and what it exported."""
    from cmpnd.callback import CmpndCallback

    with mock.patch("cmpnd.exporter.ensure_exporter_started"):
        callback = CmpndCallback()
    recorder = RecordingExporter()

    if optimization:
        # What the tracker sets for the duration of a GEPA compile.
        callback._active_optimization_run_id = "opt_test123"

    devset = [
        dspy.Example(question=question, answer=answer).with_inputs("question") for question, answer in _CAPITALS.items()
    ]
    evaluate = dspy.Evaluate(
        devset=devset,
        metric=_metric,
        num_threads=num_threads,
        display_progress=False,
        display_table=False,
    )

    saved_callbacks = list(dspy.settings.callbacks or [])
    try:
        dspy.settings.configure(callbacks=[callback])
        with (
            mock.patch("cmpnd.exporter.get_exporter", return_value=recorder),
            dspy.context(lm=dspy.LM(fake_lm.FAKE_MODEL, cache=False)),
        ):
            evaluate(dspy.Predict(CapitalQA))
    finally:
        dspy.settings.configure(callbacks=saved_callbacks)

    return callback, recorder


def _rollout_traces(recorder: RecordingExporter) -> list[Any]:
    """The program-rooted traces, one per evaluated example."""
    return [t for t in recorder.traces if module_class(t) != "GEPA"]


@pytest.mark.parametrize("num_threads", [1, 2])
@pytest.mark.parametrize("optimization", [False, True])
class TestEvaluateTraceGrouping:
    """Grouping must not depend on how many threads DSPy chose to use."""

    def test_each_program_run_produces_one_trace(self, num_threads: int, optimization: bool):
        _callback, recorder = _run_evaluate(num_threads, optimization=optimization)

        traces = _rollout_traces(recorder)
        assert len(traces) == len(_CAPITALS), (
            f"expected one trace per evaluated example, got {len(traces)} "
            f"(module classes: {[module_class(t) for t in recorder.traces]})"
        )
        # Distinct runs, not one trace reused across examples.
        assert len({str(t.trace_id) for t in traces}) == len(traces)

    def test_all_spans_of_a_run_share_its_trace_id(self, num_threads: int, optimization: bool):
        _callback, recorder = _run_evaluate(num_threads, optimization=optimization)

        traces = _rollout_traces(recorder)
        # Guard against passing vacuously when no trace was created at all.
        assert traces, "no program-rooted trace to check spans against"
        for trace in traces:
            spans = trace.spans
            assert len(spans) == _SPANS_PER_ROLLOUT, (
                f"trace {trace.trace_id} carried {len(spans)} spans, expected {_SPANS_PER_ROLLOUT}: "
                f"{[s.name for s in spans]}"
            )
            assert {str(s.trace_id) for s in spans} == {str(trace.trace_id)}
            # Exactly one root: the module call the trace was opened for.
            roots = [s for s in spans if s.parent_span_id is None]
            assert len(roots) == 1, f"expected a single root span, got {[s.name for s in roots]}"

    def test_no_rollout_span_is_orphaned(self, num_threads: int, optimization: bool):
        """No span is exported outside a trace, not even the ``Evaluate`` span."""
        _callback, recorder = _run_evaluate(num_threads, optimization=optimization)

        orphaned = [s.name for s in recorder.spans]
        assert orphaned == [], f"spans exported as orphans: {orphaned}"

    def test_eval_run_gets_its_traces_for_correlation(self, num_threads: int, optimization: bool):
        """``_eval_traces`` feeds per-example trace_id/tokens/cost and the GEPA tracker."""
        callback, recorder = _run_evaluate(num_threads, optimization=optimization)

        assert len(callback._last_eval_trace_ids or []) == len(_CAPITALS)
        assert recorder.eval_runs, "the eval run itself was never exported"
        # The run records the adapter DSPy used, its default here: XMLAdapter from DSPy 3.5.
        default_adapter = "XMLAdapter" if _traced_run.TYPED_PROMPTS else "ChatAdapter"
        assert recorder.eval_runs[0].adapter_type == default_adapter


@pytest.mark.parametrize("num_threads", [1, 2])
def test_student_rollout_calls_are_not_labelled_gepa(num_threads: int):
    """The "GEPA" label is for reflection and judge calls, never a student rollout.

    ``_open_standalone_lm_trace`` exists for LM calls the optimizer makes
    outside any program rollout. When a rollout's own ``LM.__call__`` reaches it
    instead, the traces list fills with one-span "GEPA" traces tagged
    ``optimization_phase: metric`` and no program-rooted trace appears at all.
    """
    _callback, recorder = _run_evaluate(num_threads, optimization=True)

    mislabelled = [t for t in recorder.traces if module_class(t) == "GEPA"]
    assert mislabelled == [], (
        f"{len(mislabelled)} student rollout call(s) emitted as standalone optimization traces "
        f"(phases: {[t.tags.get('optimization_phase') for t in mislabelled]})"
    )
    # And every rollout trace is linked to the run instead.
    for trace in _rollout_traces(recorder):
        assert trace.started.optimization_run_id == "opt_test123"
