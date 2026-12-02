"""Every span the callback exports belongs to a trace whose start it sends.

Serve files each span under its ``trace_id``. A span whose trace never gets a
start becomes a trace of its own with no start, which the trace list shows as an
unattributed row that never settles. These tests drive real DSPy tools, LMs and
``Evaluate`` under the real callback in the shapes that reach a hook with no
trace in context, and check that nothing the callback exports names a trace it
never started. An LM call with no trace roots a one-span trace of its own, so its
tokens and cost stay recorded. A tool call with no trace records nothing and
warns once, because a harness that runs tools on threads that do not carry the
caller's context would otherwise add a one-span trace for every call.
"""

from __future__ import annotations

import contextvars
import logging
import threading
from concurrent.futures import ThreadPoolExecutor
from typing import Any
from unittest import mock

import dspy
import pytest
from dspy.utils.callback import with_callbacks
from dspy.utils.dummies import DummyLM

import cmpnd
from cmpnd import context
from tests._lifecycle import module_class
from tests._traced_run import CaptureExporter, make_callback

pytest.importorskip("dspy")


@pytest.fixture(autouse=True)
def _fresh_context() -> Any:
    """Start each test with no trace open and no untraced-call warning yet given."""
    context.clear_context()
    yield
    context.clear_context()


class _EvalCaptureExporter(CaptureExporter):
    """Also answers an eval run's start, as serve does, so ``Evaluate`` opens its span."""

    def export_eval_start(self, eval_run: Any) -> str:
        return "ev_01arz3ndektsv4rrffq69g5fav"

    def export_eval_run(self, eval_run: Any) -> None:
        pass


def _stray(exp: CaptureExporter) -> list[tuple[str, bool]]:
    """Each exported span whose trace the callback never started, as (name, has parent)."""
    started = {t.trace_id for t in exp.traces}
    return [(s.name, s.parent_span_id is not None) for s in exp.spans if s.trace_id not in started]


def _search(query: str) -> str:
    return f"results for {query}"


class _ToolOnPlainThread(dspy.Module):
    """Calls a tool on a thread it starts itself, as a benchmark harness's agent loop does.

    A plain ``threading.Thread`` starts with an empty context, so the tool's hook
    runs with no trace and no span in scope while this module's trace is open on
    the calling thread.
    """

    def __init__(self, callback: Any) -> None:
        super().__init__()
        self.answer = dspy.Predict("question -> answer")
        self.tool = dspy.Tool(_search)
        self._callback = callback

    def forward(self, question: str) -> Any:
        found: list[str] = []

        def work() -> None:
            # DSPy settings reach a plain thread only through its global config;
            # the callback is installed for this thread the same way here.
            with dspy.context(callbacks=[self._callback]):
                found.append(self.tool(query=question))

        worker = threading.Thread(target=work)
        worker.start()
        worker.join(timeout=10)
        return self.answer(question=found[0])


def test_tool_on_a_plain_thread_exports_no_span_outside_a_started_trace() -> None:
    exp = CaptureExporter()
    cb = make_callback()
    lm = DummyLM([{"answer": "Paris"}] * 4)
    with mock.patch("cmpnd.exporter.get_exporter", autospec=True, return_value=exp):
        with dspy.context(lm=lm, adapter=dspy.ChatAdapter(), callbacks=[cb]):
            _ToolOnPlainThread(cb)(question="capital of France")

    assert not _stray(exp), f"spans exported under a trace the callback never started: {_stray(exp)}"
    assert [module_class(t) for t in exp.traces] == ["_ToolOnPlainThread"]
    assert not any(s.name == "Tool._search" for s in exp.spans)


def test_tool_called_outside_any_program_exports_nothing_and_warns_once(caplog: Any) -> None:
    exp = CaptureExporter()
    cb = make_callback()
    with mock.patch("cmpnd.exporter.get_exporter", autospec=True, return_value=exp):
        with dspy.context(callbacks=[cb]), caplog.at_level(logging.WARNING, logger="cmpnd"):
            dspy.Tool(_search)(query="q")
            dspy.Tool(_search)(query="again")

    assert exp.spans == [] and exp.traces == []
    warnings = [r.getMessage() for r in caplog.records if "no trace in its context" in r.getMessage()]
    assert len(warnings) == 1 and "tool call" in warnings[0], warnings
    assert "contextvars.copy_context()" in warnings[0]


def test_lm_called_outside_any_program_exports_no_span_outside_a_started_trace() -> None:
    exp = CaptureExporter()
    cb = make_callback()
    lm = DummyLM([{"answer": "Paris"}])
    with mock.patch("cmpnd.exporter.get_exporter", autospec=True, return_value=exp):
        with dspy.context(lm=lm, callbacks=[cb]):
            lm("What is the capital of France?")

    assert not _stray(exp), f"spans exported under a trace the callback never started: {_stray(exp)}"
    (trace,) = exp.traces
    (span,) = exp.spans
    assert module_class(trace) == "DummyLM"
    assert span.trace_id == trace.trace_id and span.parent_span_id is None


def test_metric_lm_call_under_evaluate_exports_no_span_outside_a_started_trace() -> None:
    """A metric that calls an LM directly, as an LLM judge does, under a one-thread Evaluate.

    ``Evaluate(num_threads=1)`` runs each example on the caller's thread, so the
    Evaluate span sits on the stack while the metric runs, after the program's
    own trace has closed. GEPA's ``DspyAdapter.evaluate`` hands each candidate's
    ``Evaluate`` one thread whenever candidates outnumber threads.
    """
    exp = _EvalCaptureExporter()
    cb = make_callback()
    program_lm = DummyLM([{"answer": "Paris"}] * 4)
    judge = DummyLM([{"verdict": "yes"}] * 4)

    def judged(example: Any, prediction: Any, trace: Any = None) -> float:
        judge(f"Is {prediction.answer!r} right for {example.question!r}?")
        return 1.0

    devset = [dspy.Example(question="capital of France", answer="Paris").with_inputs("question")]
    with mock.patch("cmpnd.exporter.get_exporter", autospec=True, return_value=exp):
        with dspy.context(lm=program_lm, adapter=dspy.ChatAdapter(), callbacks=[cb]):
            with mock.patch("cmpnd.eval_handler.EvalHandler._program_id", autospec=True, return_value=None):
                dspy.Evaluate(devset=devset, metric=judged, num_threads=1)(dspy.Predict("question -> answer"))

    assert not _stray(exp), f"spans exported under a trace the callback never started: {_stray(exp)}"
    judge_trace = next(t for t in exp.traces if module_class(t) == "DummyLM")
    (judge_span,) = judge_trace.spans
    assert judge_span.parent_span_id is None
    assert judge_trace.started.eval_run_id == "ev_01arz3ndektsv4rrffq69g5fav"


class _RetryingWrapperLM(dspy.BaseLM):
    """An LM that wraps another and calls it on a pool thread, retrying once on a rate limit.

    The shape of a custom rate-limit wrapper: its own ``__call__`` fires the LM
    hooks, and the wrapped LM's call fires them again from inside it. Each
    attempt runs in a copy of the caller's context, as ``asyncify`` and a
    timeout-bounded pool call do.
    """

    def __init__(self, inner: Any) -> None:
        super().__init__(model=inner.model)
        self.inner = inner
        self.attempts = 0

    @with_callbacks
    def __call__(self, *args: Any, **kwargs: Any) -> Any:
        while True:
            self.attempts += 1
            with ThreadPoolExecutor(max_workers=1) as pool:
                outputs = pool.submit(contextvars.copy_context().run, self.inner, *args, **kwargs).result(timeout=10)
            if self.attempts > 1:
                return outputs


def test_lm_wrapper_calling_its_inner_lm_on_another_thread_keeps_the_trace() -> None:
    exp = CaptureExporter()
    cb = make_callback()
    wrapper = _RetryingWrapperLM(DummyLM([{"answer": "Paris"}] * 4))
    with mock.patch("cmpnd.exporter.get_exporter", autospec=True, return_value=exp):
        with dspy.context(lm=wrapper, adapter=dspy.ChatAdapter(), callbacks=[cb]):
            dspy.Predict("question -> answer")(question="capital of France")

    names = [s.name for s in exp.spans]
    assert names.count("DummyLM.__call__") == 2 and "_RetryingWrapperLM.__call__" in names, names
    spans = {s.span_id: s for s in exp.spans}
    wrapper_span = next(s for s in exp.spans if s.name == "_RetryingWrapperLM.__call__")
    for inner in (s for s in exp.spans if s.name == "DummyLM.__call__"):
        assert inner.parent_span_id == wrapper_span.span_id
        assert inner.trace_id == spans[inner.parent_span_id].trace_id
    assert not _stray(exp), f"spans exported under a trace the callback never started: {_stray(exp)}"


def test_custom_span_in_a_metric_under_evaluate_is_not_exported() -> None:
    """A custom span opened by a metric sits under the detached Evaluate span, which joined no trace."""
    exp = _EvalCaptureExporter()
    cb = make_callback()
    program_lm = DummyLM([{"answer": "Paris"}] * 4)

    def spanned(example: Any, prediction: Any, trace: Any = None) -> float:
        with cmpnd.start_span("grading"):
            pass
        return 1.0

    devset = [dspy.Example(question="capital of France", answer="Paris").with_inputs("question")]
    with mock.patch("cmpnd.exporter.get_exporter", autospec=True, return_value=exp):
        with dspy.context(lm=program_lm, adapter=dspy.ChatAdapter(), callbacks=[cb]):
            with mock.patch("cmpnd.eval_handler.EvalHandler._program_id", autospec=True, return_value=None):
                dspy.Evaluate(devset=devset, metric=spanned, num_threads=1)(dspy.Predict("question -> answer"))

    assert not _stray(exp), f"spans exported under a trace the callback never started: {_stray(exp)}"
    assert "grading" not in [s.name for s in exp.spans]
