"""A callback can stream every trace it owns, and can be told its first root trace's ID.

A runtime that runs a program on someone else's behalf (a worker's kernel) needs both:
every span leaves as it ends, so a call that stops early keeps what it already did, and
the runtime knows the root trace's ID before the program runs, so it can name that trace
even when nothing else comes back. Outside such a runtime the defaults keep today's
behavior: only an RLM root streams, and every trace mints its own ID.

These drive a real ``dspy.Predict`` under the real callback with ``DummyLM``.
"""

from __future__ import annotations

from typing import Any
from uuid import UUID

import dspy
import pytest
from dspy.utils.dummies import DummyLM

from tests._traced_run import make_callback, run


class _Recorder:
    """Every exporter call, by kind, in the order the callback made them."""

    def __init__(self) -> None:
        self.calls: list[tuple[str, str]] = []
        self.lm: Any = None

    def export_trace_start(self, trace: Any) -> None:
        self.calls.append(("start", str(trace.trace_id)))

    def export_span(self, span: Any) -> None:
        self.calls.append(("span", str(span.trace_id)))

    def export_trace_finalize(self, trace: Any) -> None:
        self.calls.append(("finalize", str(trace.trace_id)))

    def export_trace(self, trace: Any) -> None:
        self.calls.append(("trace", str(trace.trace_id)))


def _drive(callback: Any, calls: int = 1) -> list[tuple[str, str]]:
    from unittest import mock

    recorder = _Recorder()
    lm = DummyLM([{"answer": f"a{i}"} for i in range(calls)])
    predict = dspy.Predict("question -> answer")
    with mock.patch("cmpnd.exporter.get_exporter", autospec=True, return_value=recorder):
        with dspy.context(lm=lm, adapter=dspy.ChatAdapter(), callbacks=[callback]):
            for i in range(calls):
                predict(question=f"q{i}")
    return recorder.calls


ROOT = "6b1f6f3e-6a2c-4f5e-9d0e-1c2b3a4d5e6f"


def test_by_default_a_predict_trace_is_sent_whole():
    calls = _drive(make_callback())
    kinds = [kind for kind, _ in calls]
    assert kinds == ["start", "trace"], calls


def test_streaming_owned_traces_sends_each_span_and_then_a_finalize():
    calls = _drive(make_callback(stream_owned_traces=True))
    kinds = [kind for kind, _ in calls]
    assert kinds[0] == "start" and kinds[-1] == "finalize", calls
    assert "trace" not in kinds, "a streamed trace must never also go whole"
    assert kinds.count("span") >= 1, calls
    trace_ids = {trace_id for _, trace_id in calls}
    assert len(trace_ids) == 1, calls


def test_streaming_owned_traces_sends_the_start_even_when_starts_are_configured_off():
    # A runtime that streams a program's traces needs each trace's start: a receiver
    # drops streamed spans and a finalize for a trace it never saw start. So a program
    # that turns starts off for itself cannot turn them off for the runtime.
    from unittest import mock

    from cmpnd.configuration import Config

    starts_off = Config(api_key="ct_test", stream_trace_starts=False)
    with mock.patch("cmpnd.configuration.get_config", autospec=True, return_value=starts_off):
        assert _drive(make_callback())[0][0] == "trace", "the program's own setting holds without streaming"
        calls = _drive(make_callback(stream_owned_traces=True))
        kinds = [kind for kind, _ in calls]
        assert kinds[0] == "start" and kinds[-1] == "finalize", calls
        calls = _drive(make_callback(stream_owned_traces=True, stream_trace_starts=False))
        assert calls[0][0] == "start", calls


def test_the_first_root_trace_takes_the_supplied_id_and_later_roots_mint_their_own():
    calls = _drive(make_callback(stream_owned_traces=True, root_trace_id=ROOT), calls=2)
    starts = [trace_id for kind, trace_id in calls if kind == "start"]
    assert len(starts) == 2, calls
    assert starts[0] == ROOT
    assert starts[1] != ROOT
    UUID(starts[1])


def test_a_root_trace_id_is_used_without_streaming_too():
    calls = _drive(make_callback(root_trace_id=UUID(ROOT)))
    assert calls == [("start", ROOT), ("trace", ROOT)], calls


def test_a_malformed_root_trace_id_is_refused_at_construction():
    with pytest.raises(ValueError, match="root_trace_id"):
        make_callback(root_trace_id="not-a-uuid")


def test_the_supplied_root_id_reaches_the_spans_of_that_trace():
    result, exp = run(
        dspy.Predict("question -> answer"),
        DummyLM([{"answer": "a"}]),
        dspy.ChatAdapter(),
        callback=make_callback(stream_owned_traces=True, root_trace_id=ROOT),
        question="q",
    )
    assert result.answer == "a"
    assert exp.spans and all(str(span.trace_id) == ROOT for span in exp.spans)
