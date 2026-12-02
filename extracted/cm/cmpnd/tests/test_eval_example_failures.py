"""A local ``dspy.Evaluate`` records each example's failure and leaves no orphan trace.

``dspy.Evaluate`` swallows an exception from the program or the metric: its
executor logs it and hands back ``(dspy.Prediction(), failure_score)`` in that
example's slot. The eval record must still say the example failed, why, and
which trace the program run left. These tests drive a real ``dspy.Evaluate``
over a real ``dspy.Predict`` against the fake LM, on one thread and on two,
because the executor takes a different path for each.
"""

from __future__ import annotations

from typing import Any
from unittest import mock

import dspy
import litellm
import pytest

from cmpnd import models
from cmpnd.configuration import configure
from cmpnd.context import clear_context
from tests._lifecycle import module_class
from tests.e2e import fake_lm
from tests.test_eval_trace_grouping import _CAPITALS, CapitalQA, RecordingExporter

_FAILING_QUESTION = "What is the capital of Italy?"


class MetricBroke(ValueError):
    pass


def _metric(example: dspy.Example, prediction: dspy.Prediction, trace: object = None) -> float:
    if example.question == _FAILING_QUESTION:
        raise MetricBroke(f"cannot grade {prediction.answer!r}")
    return 1.0 if (prediction.answer or "").strip() else 0.0


@pytest.fixture(autouse=True)
def _fake_provider():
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


def _devset() -> list[dspy.Example]:
    return [dspy.Example(question=q, answer=a).with_inputs("question") for q, a in _CAPITALS.items()]


def _evaluate(evaluate: dspy.Evaluate, program: Any = None, **call_kwargs: Any) -> RecordingExporter:
    """Run ``evaluate`` on ``program``, a real ``dspy.Predict`` by default, under the callback.

    Returns what the callback exported.
    """
    from cmpnd.callback import CmpndCallback

    with mock.patch("cmpnd.exporter.ensure_exporter_started", autospec=True):
        callback = CmpndCallback()
    recorder = RecordingExporter()
    saved_callbacks = list(dspy.settings.callbacks or [])
    try:
        dspy.settings.configure(callbacks=[callback])
        with (
            mock.patch("cmpnd.exporter.get_exporter", autospec=True, return_value=recorder),
            dspy.context(lm=dspy.LM(fake_lm.FAKE_MODEL, cache=False)),
        ):
            evaluate(program if program is not None else dspy.Predict(CapitalQA), **call_kwargs)
    finally:
        dspy.settings.configure(callbacks=saved_callbacks)
    return recorder


def _examples_by_question(recorder: RecordingExporter) -> dict[str, models.EvalExampleBuilder]:
    (run,) = recorder.eval_runs
    return {ex.inputs["question"]: ex for ex in run._examples}


def _trace_for(recorder: RecordingExporter, question: str) -> Any:
    """The program run that answered ``question``, found by its root span's inputs."""
    (trace,) = [
        t
        for t in recorder.traces
        for root in t.spans
        if root.parent_span_id is None and root.detail.inputs.get("question") == question
    ]
    return trace


@pytest.mark.parametrize("num_threads", [1, 2])
class TestMetricThatRaises:
    def test_example_records_the_error_and_its_trace(self, num_threads: int):
        evaluate = dspy.Evaluate(
            devset=_devset(), metric=_metric, num_threads=num_threads, display_progress=False, display_table=False
        )
        recorder = _evaluate(evaluate)

        failed = _examples_by_question(recorder)[_FAILING_QUESTION]
        assert failed.status == models.EvalExampleStatus.ERROR
        assert failed.error_type == "MetricBroke"
        assert failed.error_message == "cannot grade 'fake'"
        assert failed.passed is False
        # The program ran and answered; only the metric failed.
        assert failed.actual_output == {"answer": "fake"}
        assert failed.trace_id == _trace_for(recorder, _FAILING_QUESTION).trace_id

        wire = failed.to_api_dict()
        assert wire["status"] == "error"
        assert wire["error_type"] == "MetricBroke"
        assert wire["trace_id"] == str(failed.trace_id)

    def test_other_examples_and_the_run_counts_are_unaffected(self, num_threads: int):
        evaluate = dspy.Evaluate(
            devset=_devset(), metric=_metric, num_threads=num_threads, display_progress=False, display_table=False
        )
        recorder = _evaluate(evaluate)

        ok = _examples_by_question(recorder)["What is the capital of France?"]
        assert ok.status == models.EvalExampleStatus.COMPLETED
        assert ok.error_type is None and ok.error_message is None
        assert ok.trace_id == _trace_for(recorder, "What is the capital of France?").trace_id
        (run,) = recorder.eval_runs
        assert (run.passed_examples, run.failed_examples, run.error_examples) == (1, 0, 1)
        # Some examples errored, so the run completed and its counts say how many.
        assert run.status == models.EvalRunStatus.COMPLETED
        assert run.error_message is None

    def test_evaluate_keeps_its_own_metric(self, num_threads: int):
        evaluate = dspy.Evaluate(
            devset=_devset(), metric=_metric, num_threads=num_threads, display_progress=False, display_table=False
        )
        _evaluate(evaluate)

        assert evaluate.metric is _metric


@pytest.mark.parametrize("num_threads", [1, 2])
def test_metric_passed_to_the_call_still_marks_the_example_failed(num_threads: int):
    """DSPy keeps no exception for a metric passed to the call, so the record says only that it failed."""
    evaluate = dspy.Evaluate(devset=_devset(), num_threads=num_threads, display_progress=False, display_table=False)
    recorder = _evaluate(evaluate, metric=_metric)

    failed = _examples_by_question(recorder)[_FAILING_QUESTION]
    assert failed.status == models.EvalExampleStatus.ERROR
    assert failed.error_type is None
    assert failed.error_message
    ok = _examples_by_question(recorder)["What is the capital of France?"]
    assert ok.status == models.EvalExampleStatus.COMPLETED


@pytest.mark.parametrize("num_threads", [1, 2])
def test_evaluate_outside_a_trace_exports_no_span(num_threads: int):
    """The Evaluate span parents nothing, and the eval record carries what it holds.

    Exported on its own, it became a one-span trace with no start that never
    finished.
    """
    evaluate = dspy.Evaluate(
        devset=_devset(), metric=_metric, num_threads=num_threads, display_progress=False, display_table=False
    )
    recorder = _evaluate(evaluate)

    assert [s.name for s in recorder.spans] == []
    assert all(module_class(t) != "Evaluate" for t in recorder.traces)


class ProgramBroke(RuntimeError):
    pass


class RaisingProgram(dspy.Module):
    """A program that raises on every example."""

    def forward(self, question: str) -> dspy.Prediction:
        raise ProgramBroke(f"cannot answer {question!r}")


@pytest.mark.parametrize("num_threads", [1, 2])
def test_a_run_whose_every_example_errored_is_recorded_as_failed(num_threads: int):
    evaluate = dspy.Evaluate(
        devset=_devset(), metric=_metric, num_threads=num_threads, display_progress=False, display_table=False
    )
    recorder = _evaluate(evaluate, RaisingProgram())

    (run,) = recorder.eval_runs
    n = len(_devset())
    assert (run.total_examples, run.passed_examples, run.failed_examples, run.error_examples) == (n, 0, 0, n)
    assert run.status == models.EvalRunStatus.FAILED
    assert run.error_message == f"All {n} examples errored."
    wire = run.to_api_dict()
    assert wire["status"] == "failed"
    assert wire["error_examples"] == n
    assert wire["error_message"] == f"All {n} examples errored."
