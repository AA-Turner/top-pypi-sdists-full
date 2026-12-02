"""A callback that traces one optimization phase on behalf of a run it does not own.

A worker kernel scores a hosted rollout with the author's metric and runs the author's
GEPA proposer, and both may call a model. The kernel knows the program the run
optimizes but not the run's id: serve stamps that from the run key the traces are
pushed with. So the kernel builds its callback with ``optimization_phase`` and these
calls must come out as a local optimization's judge and reflection calls do:

* an LM call outside any trace is a standalone one-span ``GEPA`` trace, with
  ``gepa.phase`` and ``optimization.role`` on its span and ``optimization_phase`` in
  its tags;
* a call made through a dspy module roots a trace at that module, tagged with the phase
  so a program's trace list tells it from a rollout of the same module class;
* every such trace carries the configured program id, and no run id.

A local GEPA run owns its run, so its callback declares no phase. It runs each metric
call under ``context.optimization_phase("metric")`` instead, and a trace the metric's
grading module roots there carries the same tag a hosted judge trace does.

Driven through real DSPy dispatch (``dspy.Predict`` and ``DummyLM``), because the
paths under test are which callback hooks DSPy fires and with what trace in scope.
"""

from __future__ import annotations

import dataclasses
from typing import Any

import dspy
import pytest
from dspy.utils.dummies import DummyLM

from cmpnd import configuration, context
from cmpnd.configuration import configure
from cmpnd.context import clear_context
from cmpnd_ingest.bodies import span_body
from tests._lifecycle import module_class
from tests._traced_run import make_callback, run

PROGRAM_ID = "p_0123456789Ab"


@pytest.fixture(autouse=True)
def configured_program():
    """The kernel's config: the SDK configured, holding the deployment's program id."""
    clear_context()
    config = configure(api_key="test_key", endpoint="http://localhost:8000")
    with configuration._config_lock:
        configuration._config = dataclasses.replace(config, program_id=PROGRAM_ID)
    yield
    clear_context()
    configuration._config = None
    from cmpnd.exporter import shutdown_exporter

    shutdown_exporter()


def _lm(answers: list[dict[str, str]]) -> DummyLM:
    return DummyLM(answers, adapter=dspy.ChatAdapter())


def _direct_judge(lm: Any):
    """A metric that asks its model directly, with no dspy module in between."""

    def judge() -> Any:
        return lm("Is 'four' right for 2+2? Say yes or no.")

    return judge


class TestADirectCallIsAStandaloneTrace:
    @pytest.mark.parametrize(("phase", "role"), [("metric", "rollout"), ("reflection", "reflection")])
    def test_it_is_one_gepa_span_carrying_the_phase_and_the_program(self, phase: str, role: str):
        lm = _lm([{"answer": "yes"}])
        _, exp = run(_direct_judge(lm), lm, dspy.ChatAdapter(), callback=make_callback(optimization_phase=phase))

        assert len(exp.traces) == 1, exp.traces
        trace = exp.traces[0]
        assert module_class(trace) == "GEPA"
        assert trace.labels["cmpnd.optimization.phase"] == phase
        assert trace.started.program_id == PROGRAM_ID
        # Serve stamps the run from the key the trace is pushed with; the kernel claims none.
        assert trace.started.optimization_run_id is None
        assert len(trace.spans) == 1
        span = trace.spans[0]
        assert span.span_type == "lm_call"
        assert span.parent_span_id is None
        assert span.trace_id == trace.trace_id
        wire = span_body(span)
        assert wire["attributes"]["gepa.phase"] == phase
        assert wire["attributes"]["optimization.role"] == role

    def test_each_call_is_its_own_trace(self):
        lm = _lm([{"answer": "yes"}, {"answer": "no"}])
        judge = _direct_judge(lm)

        def judge_twice() -> None:
            judge()
            judge()

        _, exp = run(judge_twice, lm, dspy.ChatAdapter(), callback=make_callback(optimization_phase="metric"))

        assert len(exp.traces) == 2
        assert len({trace.trace_id for trace in exp.traces}) == 2


class TestACallThroughAModuleRootsItsOwnTrace:
    @pytest.mark.parametrize(("phase", "role"), [("metric", "rollout"), ("reflection", "reflection")])
    def test_the_module_trace_is_tagged_with_the_phase(self, phase: str, role: str):
        lm = _lm([{"verdict": "right"}])
        grader = dspy.Predict("question, answer -> verdict: str")
        _, exp = run(
            grader,
            lm,
            dspy.ChatAdapter(),
            callback=make_callback(optimization_phase=phase),
            question="2+2?",
            answer="four",
        )

        assert len(exp.traces) == 1, exp.traces
        trace = exp.traces[0]
        assert module_class(trace) == "Predict"
        assert trace.labels["cmpnd.optimization.phase"] == phase
        assert trace.started.program_id == PROGRAM_ID
        assert trace.started.optimization_run_id is None
        lm_spans = [span_body(span) for span in exp.spans if span.span_type == "lm_call"]
        assert lm_spans, exp.wire()
        assert all(span["attributes"]["optimization.role"] == role for span in lm_spans)
        assert all("gepa.phase" not in span["attributes"] for span in lm_spans)


class TestWithoutAPhase:
    def test_a_program_trace_carries_no_phase(self):
        """A rollout's own callback declares no phase, so its traces stay rollouts."""
        lm = _lm([{"answer": "4"}])
        _, exp = run(dspy.Predict("question -> answer"), lm, dspy.ChatAdapter(), question="2+2?")

        assert len(exp.traces) == 1
        assert "cmpnd.optimization.phase" not in exp.traces[0].labels
        assert all("optimization.role" not in span_body(span)["attributes"] for span in exp.spans)

    def test_a_direct_call_outside_an_optimization_is_a_trace_with_no_phase(self):
        lm = _lm([{"answer": "yes"}])
        _, exp = run(_direct_judge(lm), lm, dspy.ChatAdapter())

        assert len(exp.traces) == 1, exp.traces
        trace = exp.traces[0]
        assert module_class(trace) == "DummyLM"
        assert trace.started.program_id == PROGRAM_ID
        assert "cmpnd.optimization.phase" not in trace.labels
        (span,) = trace.spans
        assert span.parent_span_id is None
        assert "gepa.phase" not in span_body(span)["attributes"]


class TestALocalMetricCallsPhase:
    """The phase a local run sets around its metric, read by a callback that declares none."""

    def test_a_module_the_metric_grades_through_is_tagged_as_the_metric(self):
        lm = _lm([{"verdict": "right"}])
        grader = dspy.Predict("question, answer -> verdict: str")

        def grade() -> Any:
            with context.optimization_phase("metric"):
                return grader(question="2+2?", answer="four")

        _, exp = run(grade, lm, dspy.ChatAdapter())

        assert len(exp.traces) == 1, exp.traces
        assert module_class(exp.traces[0]) == "Predict"
        assert exp.traces[0].labels["cmpnd.optimization.phase"] == "metric"
        # Only the trace's label changes: its spans are built as any module trace's are.
        assert all("optimization.role" not in span_body(span)["attributes"] for span in exp.spans)

    def test_a_program_traced_after_the_metric_returns_carries_no_phase(self):
        lm = _lm([{"verdict": "right"}, {"answer": "4"}])
        grader = dspy.Predict("question, answer -> verdict: str")
        program = dspy.Predict("question -> answer")

        def grade_then_run() -> None:
            with context.optimization_phase("metric"):
                grader(question="2+2?", answer="four")
            program(question="2+2?")

        _, exp = run(grade_then_run, lm, dspy.ChatAdapter())

        assert [trace.labels.get("cmpnd.optimization.phase") for trace in exp.traces] == ["metric", None]

    def test_a_direct_call_outside_an_optimization_carries_no_phase(self):
        """The phase tags module traces only: a direct call outside a run is a plain LM trace."""
        lm = _lm([{"answer": "yes"}])
        judge = _direct_judge(lm)

        def judge_in_phase() -> None:
            with context.optimization_phase("metric"):
                judge()

        _, exp = run(judge_in_phase, lm, dspy.ChatAdapter())

        assert len(exp.traces) == 1, exp.traces
        assert module_class(exp.traces[0]) == "DummyLM"
        assert "cmpnd.optimization.phase" not in exp.traces[0].labels


def test_an_unknown_phase_is_refused():
    with pytest.raises(ValueError, match="optimization_phase"):
        make_callback(optimization_phase="rollout")
