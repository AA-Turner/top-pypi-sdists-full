"""A child span stays in its parent's trace when DSPy runs programs concurrently.

DSPy and asyncio both run concurrent work in a *copy* of the caller's context:
GEPA's ``DspyAdapter.batch_evaluate`` hands each candidate a ``copy_context()``,
and ``asyncio.gather`` gives each task one. A copy shares every mutable object
the caller's context holds. The span stack is such an object once the caller has
opened any span, so concurrent runs in copies would read each other's spans as
their parent while each keeps its own trace. These tests run real DSPy programs
under the real callback in that shape and check that every span the callback
exports names a parent from its own trace.
"""

from __future__ import annotations

import asyncio
import contextvars
import threading
from concurrent.futures import ThreadPoolExecutor
from typing import Any
from unittest import mock

import dspy
import pytest
from dspy.utils.dummies import DummyLM

from tests._traced_run import CaptureExporter, make_callback

pytest.importorskip("dspy")


class _Gated(dspy.Module):
    """Answers through a Predict, pausing inside ``forward`` until released.

    The pause holds this run's module span open on the stack while another run
    starts, which is the overlap every concurrent evaluation produces.
    """

    def __init__(self, entered: threading.Event, release: threading.Event) -> None:
        super().__init__()
        self.answer = dspy.Predict("question -> answer")
        self._entered = entered
        self._release = release

    def forward(self, question: str) -> Any:
        self._entered.set()
        assert self._release.wait(timeout=10)
        return self.answer(question=question)


def _assert_children_share_parent_trace(exp: CaptureExporter) -> None:
    spans = {s.span_id: s for s in exp.spans}
    assert spans, "the callback exported no spans"
    mismatched = [
        (s.name, str(s.trace_id)[:8], spans[s.parent_span_id].name, str(spans[s.parent_span_id].trace_id)[:8])
        for s in exp.spans
        if s.parent_span_id is not None and s.parent_span_id in spans and s.trace_id != spans[s.parent_span_id].trace_id
    ]
    assert not mismatched, f"child spans carry a trace_id other than their parent's: {mismatched}"
    trace_ids = {t.trace_id for t in exp.traces}
    stray = sorted({s.name for s in exp.spans if s.trace_id not in trace_ids})
    assert not stray, f"spans exported under a trace the callback never started: {stray}"


def test_runs_in_copied_contexts_on_threads_keep_children_in_their_own_trace() -> None:
    """GEPA's ``batch_evaluate`` shape: each run in a ``copy_context()`` on a pool thread."""
    exp = CaptureExporter()
    cb = make_callback()
    first_entered, second_entered, release = threading.Event(), threading.Event(), threading.Event()
    lm = DummyLM([{"answer": "Paris"}] * 8)
    with mock.patch("cmpnd.exporter.get_exporter", autospec=True, return_value=exp):
        with dspy.context(lm=lm, adapter=dspy.ChatAdapter(), callbacks=[cb]):
            # One run on the caller's thread first: any span the caller has ever
            # opened leaves the span stack set in the context the copies share.
            dspy.Predict("question -> answer")(question="warm-up")

            first = _Gated(first_entered, release)
            second = _Gated(second_entered, release)
            with ThreadPoolExecutor(max_workers=2) as pool:
                a = pool.submit(contextvars.copy_context().run, first, question="a")
                assert first_entered.wait(timeout=10)
                b = pool.submit(contextvars.copy_context().run, second, question="b")
                assert second_entered.wait(timeout=10)
                release.set()
                a.result(timeout=10)
                b.result(timeout=10)

    _assert_children_share_parent_trace(exp)


def test_concurrent_async_runs_keep_children_in_their_own_trace() -> None:
    """``asyncio.gather`` over ``acall``: each task runs in a copy of the caller's context."""
    exp = CaptureExporter()
    cb = make_callback()

    class Yielding(dspy.Module):
        """Yields to the event loop inside ``aforward``, so the gathered runs overlap."""

        def __init__(self) -> None:
            super().__init__()
            self.answer = dspy.Predict("question -> answer")

        async def aforward(self, question: str) -> Any:
            await asyncio.sleep(0.01)
            return await self.answer.acall(question=question)

    async def main() -> None:
        dspy.Predict("question -> answer")(question="warm-up")
        await asyncio.gather(*(Yielding().acall(question=str(i)) for i in range(3)))

    lm = DummyLM([{"answer": "Paris"}] * 8)
    with mock.patch("cmpnd.exporter.get_exporter", autospec=True, return_value=exp):
        with dspy.context(lm=lm, adapter=dspy.ChatAdapter(), callbacks=[cb]):
            asyncio.run(main())

    _assert_children_share_parent_trace(exp)


# Module-level so ``DspyAdapter.build_program``'s deepcopy of the student leaves it shared.
_candidates_in_forward = threading.Barrier(2, timeout=10)


class _Rendezvous(dspy.Module):
    """Answers through a Predict once every concurrent candidate is inside ``forward``."""

    def __init__(self) -> None:
        super().__init__()
        self.answer = dspy.Predict("question -> answer")

    def forward(self, question: str) -> Any:
        _candidates_in_forward.wait()
        return self.answer(question=question)


def test_gepa_batch_evaluate_keeps_children_in_their_own_trace() -> None:
    """DSPy's own GEPA adapter evaluating two candidates at once, as GEPA's engine does."""
    from dspy.teleprompt.gepa.gepa_utils import DspyAdapter

    if not hasattr(DspyAdapter, "batch_evaluate"):
        pytest.skip("this DSPy's GEPA adapter has no batch_evaluate")
    _candidates_in_forward.reset()
    exp = CaptureExporter()
    cb = make_callback()
    student = _Rendezvous()
    adapter = DspyAdapter(student, metric_fn=lambda *a, **k: 1.0, feedback_map={}, num_threads=2)
    batch = [dspy.Example(question="q", answer="Paris").with_inputs("question")]
    candidate = {name: "Answer." for name, _ in student.named_predictors()}
    lm = DummyLM([{"answer": "Paris"}] * 8)
    with mock.patch("cmpnd.exporter.get_exporter", autospec=True, return_value=exp):
        with dspy.context(lm=lm, adapter=dspy.ChatAdapter(), callbacks=[cb]):
            dspy.Predict("question -> answer")(question="warm-up")
            adapter.batch_evaluate([(candidate, batch), (candidate, batch)], capture_traces=False)

    _assert_children_share_parent_trace(exp)
