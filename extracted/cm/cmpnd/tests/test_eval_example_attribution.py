"""Each evaluated example gets its OWN run's record, not a neighbour's.

When a metric asks a model to grade the answer, two things call the model per
example: the program under test, and the grader afterwards. The grader's call
has no trace in progress above it, so it opens a trace of its own — and the eval
run collects that trace too. ``_eval_traces`` then holds twice as many records
as there are results.

Matching them to examples by position therefore slides: example 2 is handed
example 1's grader record, with the grader's tokens, the grader's cost and a
"what ran here" link pointing at a grading call.

These tests drive a real ``dspy.Evaluate`` with a real grading metric against
the fake LM, and check the attribution against an oracle independent of the
mechanism that produces it: each trace's own request preview names the question
it ran, so the example whose question that is, is the example the trace belongs
to.

Eight examples, deliberately: with two, every thread count above one happens to
line up and the defect hides.
"""

from __future__ import annotations

from typing import Any
from unittest import mock

import dspy
import litellm
import pytest

from cmpnd.configuration import configure
from cmpnd.context import clear_context
from tests._lifecycle import module_class
from tests.e2e import fake_lm

pytest.importorskip("dspy")

#: Eight questions of differing lengths, so the fake LM's word-count-derived
#: usage differs per example and a mis-attributed record is a wrong number
#: rather than a coincidentally equal one.
_QUESTIONS = [
    "What is the capital of France?",
    "Which city is the capital of Italy, the one on the Tiber?",
    "Capital of Japan?",
    "What is the seat of government of the Federal Republic of Germany today?",
    "Name the capital of Spain.",
    "Of all the cities in Portugal, which one is its capital city?",
    "Canada's capital?",
    "What city serves as the capital of the Commonwealth of Australia?",
]


class CapitalQA(dspy.Signature):
    """Answer the question with the capital city."""

    question: str = dspy.InputField()
    answer: str = dspy.OutputField()


class Grade(dspy.Signature):
    """Judge whether the answer is a plausible capital city."""

    question: str = dspy.InputField()
    answer: str = dspy.InputField()
    verdict: str = dspy.OutputField()


class CapitalProgram(dspy.Module):
    """The program under test.

    A named module, not a bare ``dspy.Predict``, so its trace is
    distinguishable by ``module_class`` from the grader's — which is what lets
    the assertions below say "this example was given a grading call's record"
    without depending on the fix's own bookkeeping.
    """

    def __init__(self) -> None:
        super().__init__()
        self.predict = dspy.Predict(CapitalQA)

    def forward(self, question: str) -> Any:  # pyright: ignore[reportIncompatibleMethodOverride]
        return self.predict(question=question)


class RecordingExporter:
    def __init__(self) -> None:
        self.traces: list[Any] = []
        self.eval_runs: list[Any] = []
        self._eval_starts = 0

    def export_trace(self, trace: Any) -> None:
        self.traces.append(trace)

    def export_trace_finalize(self, trace: Any) -> None:
        self.traces.append(trace)

    def export_span(self, span: Any) -> None: ...

    def export_trace_start(self, trace: Any) -> None: ...

    def export_eval_start(self, eval_run: Any) -> str:
        self._eval_starts += 1
        return f"ev_test{self._eval_starts:08d}"

    def export_eval_run(self, eval_run: Any) -> None:
        self.eval_runs.append(eval_run)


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


def _run_evaluate(num_threads: int) -> tuple[Any, RecordingExporter]:
    """Run a real Evaluate with a model-calling metric; return the eval run + traces."""
    from cmpnd.callback import CmpndCallback

    with mock.patch("cmpnd.exporter.ensure_exporter_started"):
        callback = CmpndCallback()
    recorder = RecordingExporter()

    grader = dspy.Predict(Grade)

    def grading_metric(example: dspy.Example, prediction: dspy.Prediction, trace: object = None) -> float:
        # The defect's precondition: a model call after the program's own trace
        # has closed, so it starts a trace of its own.
        verdict = grader(question=example.question, answer=prediction.answer or "")
        return 1.0 if (verdict.verdict or "").strip() else 0.0

    devset = [dspy.Example(question=q, answer="x").with_inputs("question") for q in _QUESTIONS]
    evaluate = dspy.Evaluate(
        devset=devset,
        metric=grading_metric,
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
            evaluate(CapitalProgram())
    finally:
        dspy.settings.configure(callbacks=saved_callbacks)

    assert recorder.eval_runs, "the eval run was never exported"
    return recorder.eval_runs[0], recorder


def _traces_by_id(recorder: RecordingExporter) -> dict[str, Any]:
    return {str(t.trace_id): t for t in recorder.traces}


@pytest.mark.parametrize("num_threads", [1, 2, 4])
class TestExampleAttribution:
    def test_the_grader_opens_traces_of_its_own(self, num_threads: int):
        """The precondition. Without it the rest of this file proves nothing."""
        _eval_run, recorder = _run_evaluate(num_threads)

        program_traces = [t for t in recorder.traces if module_class(t) == "CapitalProgram"]
        grader_traces = [t for t in recorder.traces if module_class(t) == "Predict"]
        assert len(program_traces) == len(_QUESTIONS)
        assert len(grader_traces) == len(_QUESTIONS), (
            "the grading metric must produce one trace per example for this to be the defect's shape"
        )

    def test_no_example_is_given_a_grader_trace(self, num_threads: int):
        eval_run, recorder = _run_evaluate(num_threads)
        traces = _traces_by_id(recorder)

        misattributed = []
        for example in eval_run._examples:
            trace = traces.get(str(example.trace_id))
            if trace is not None and module_class(trace) != "CapitalProgram":
                misattributed.append((example.example_index, module_class(trace)))
        assert misattributed == [], f"examples given a grading call's record: {misattributed}"

    def test_each_example_links_to_the_trace_that_ran_its_own_question(self, num_threads: int):
        """The oracle: a trace's root span holds the question it was given."""
        eval_run, recorder = _run_evaluate(num_threads)
        traces = _traces_by_id(recorder)

        wrong = []
        for example in eval_run._examples:
            question = example.inputs.get("question")
            trace = traces.get(str(example.trace_id))
            if trace is None:
                wrong.append((example.example_index, "no trace linked"))
                continue
            root = next((span for span in trace.spans if span.parent_span_id is None), None)
            asked = (root.detail.inputs or {}).get("question") if root is not None else None
            if asked != question:
                wrong.append((example.example_index, asked))
        assert wrong == [], f"examples linked to a trace that ran a different question: {wrong}"

    def test_each_example_carries_its_own_traces_tokens_and_cost(self, num_threads: int):
        eval_run, recorder = _run_evaluate(num_threads)
        traces = _traces_by_id(recorder)

        for example in eval_run._examples:
            trace = traces[str(example.trace_id)]
            assert trace.total_tokens > 0, "the fake LM reports usage; a zero here means nothing was aggregated"
            assert example.total_tokens == trace.total_tokens
            assert example.cost == trace.total_cost

    def test_no_two_examples_share_a_trace(self, num_threads: int):
        eval_run, _recorder = _run_evaluate(num_threads)

        linked = [str(e.trace_id) for e in eval_run._examples]
        assert len(set(linked)) == len(linked), f"a trace was handed to more than one example: {linked}"

    def test_every_example_is_attributed(self, num_threads: int):
        """A run where every program returned a prediction leaves no example blank."""
        eval_run, _recorder = _run_evaluate(num_threads)

        assert len(eval_run._examples) == len(_QUESTIONS)
        unattributed = [e.example_index for e in eval_run._examples if e.trace_id is None]
        assert unattributed == [], f"examples with no trace link: {unattributed}"

    def test_grader_traces_are_still_exported(self, num_threads: int):
        """A grading call is a real run and stays visible; it is just not an example's."""
        _eval_run, recorder = _run_evaluate(num_threads)

        grader_traces = [t for t in recorder.traces if module_class(t) == "Predict"]
        assert len(grader_traces) == len(_QUESTIONS)
        # And they carry the eval run, so their cost is not lost to the run's total.
        assert all(t.started.eval_run_id is not None for t in grader_traces)


def test_a_result_with_no_stamped_trace_is_left_absent():
    """No positional fallback: an unmatched result gets no link, not a guess.

    A prediction that never passed through an instrumented root call carries no
    trace id. A trace guessed from position belongs to whichever run sorted into
    that index, not to the one that produced this result, so the example is left
    unlinked instead.
    """
    from cmpnd.callback import CmpndCallback

    with mock.patch("cmpnd.exporter.ensure_exporter_started"):
        callback = CmpndCallback()
    recorder = RecordingExporter()
    handler = callback._eval_handler

    with mock.patch("cmpnd.exporter.get_exporter", return_value=recorder):
        handler.on_evaluate_start(
            call_id="ev1",
            instance=mock.MagicMock(devset=None, metric=None),
            inputs={"program": CapitalProgram(), "devset": [], "metric": None},
        )
        eval_run = handler._eval_call_id_to_run["ev1"]
        # One real trace is collected, and one result that was never stamped
        # with it — the shape a mis-mapping would exploit.
        from tests._lifecycle import closed_span, started_trace

        started = started_trace(eval_run_id=str(eval_run.eval_run_id))
        collected = started.end([closed_span(started, total_tokens=999, cost=9.99)])
        handler.collect_trace(collected)

        results = [(dspy.Example(question="q").with_inputs("question"), dspy.Prediction(answer="a"), 1.0)]
        outputs = mock.MagicMock(score=1.0, results=results)
        handler.on_evaluate_end(call_id="ev1", outputs=outputs, exception=None)

    assert recorder.eval_runs
    example = recorder.eval_runs[0]._examples[0]
    assert example.trace_id is None
    assert example.total_tokens == 0
    assert example.cost == 0.0
