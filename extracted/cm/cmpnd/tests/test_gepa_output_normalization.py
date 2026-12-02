"""GEPA bootstrap traces stay inside GEPA and out of parent span outputs."""

from __future__ import annotations

from types import MethodType
from uuid import uuid4

import dspy
import pytest
from dspy.teleprompt.bootstrap_trace import FailedPrediction
from dspy.utils.dummies import DummyLM

import cmpnd
from cmpnd import context, models
from cmpnd.configuration import configure
from cmpnd.context import clear_context, set_current_optimization_run_id
from cmpnd.trace_lifecycle import TraceDraft
from tests import _traced_run


@pytest.fixture(autouse=True)
def _configured():
    configure(api_key="test_key", endpoint="http://localhost:8000")
    yield
    clear_context()
    import cmpnd.configuration

    cmpnd.configuration._config = None


class SimpleProgram(dspy.Module):
    def __init__(self):
        super().__init__()
        self.predict = dspy.Predict("question -> answer")

    def forward(self, question: str):
        return self.predict(question=question)


class DirectProgram(dspy.Module):
    def forward(self, question: str):
        return dspy.Prediction(answer=question.upper())


class FailedPredictionProgram(dspy.Module):
    def __init__(self):
        super().__init__()
        self.predict = dspy.Predict("question -> answer")

    def forward(self, question: str):
        self.predict(question=question)
        return FailedPrediction(completion_text="invalid response", format_reward=-1)


class TupleProgram(dspy.Module):
    def forward(self, question: str):
        return question.upper(), []


class PredictionTupleProgram(dspy.Module):
    def forward(self, question: str):
        return dspy.Prediction(answer=question.upper()), []


class MalformedTraceProgram(dspy.Module):
    def forward(self, question: str):
        prediction = dspy.Prediction(answer=question.upper())
        return prediction, [("not a module", {}, prediction)]


class NestedTupleModule(dspy.Module):
    def forward(self, question: str):
        return dspy.Prediction(answer=question.upper()), []


class ProgramWithNestedTuple(dspy.Module):
    def __init__(self):
        super().__init__()
        self.nested = NestedTupleModule()

    def forward(self, question: str):
        prediction, _trace = self.nested(question=question)
        return prediction


def _wrap_like_gepa(program: dspy.Module, *, trace_repetitions: int = 1) -> dspy.Module:
    original_forward = object.__getattribute__(program, "forward")

    def patched_forward(self, **kwargs):
        with dspy.context(trace=[]):
            prediction = original_forward(**kwargs)
            return prediction, dspy.settings.trace.copy() * trace_repetitions

    patched_forward.__module__ = "dspy.teleprompt.bootstrap_trace"
    program.forward = MethodType(patched_forward, program)
    return program


def test_active_gepa_capture_records_prediction_and_keeps_child_spans():
    program = SimpleProgram()
    program.predict.history = [{"messages": [{"content": "x" * 100_000}]}]
    callback = _traced_run.make_callback()
    callback._active_optimization_run_id = "op_0123456789Ab"

    result, exporter = _traced_run.run(
        _wrap_like_gepa(program, trace_repetitions=12),
        DummyLM([{"answer": "Paris"}]),
        dspy.ChatAdapter(),
        callback=callback,
        question="What is the capital of France?",
    )

    wire = exporter.wire()
    (root,) = _traced_run.of_type(wire, "module")
    (predict,) = _traced_run.of_type(wire, "predict")

    assert root["outputs"] == {"answer": "Paris"}
    assert predict["outputs"] == {"answer": "Paris"}
    assert result[0].answer == "Paris"
    assert len(result[1]) == 12
    assert cmpnd.trace_id(result[0]) == str(exporter.traces[0].trace_id)


def test_active_gepa_capture_accepts_an_empty_bootstrap_trace():
    callback = _traced_run.make_callback()
    set_current_optimization_run_id(str(uuid4()))

    result, exporter = _traced_run.run(
        _wrap_like_gepa(DirectProgram()),
        DummyLM([]),
        dspy.ChatAdapter(),
        callback=callback,
        question="quiet",
    )

    (root,) = _traced_run.of_type(exporter.wire(), "module")
    assert root["outputs"] == {"answer": "QUIET"}
    assert result[1] == []


def test_active_gepa_capture_records_failed_prediction_without_bootstrap_trace():
    callback = _traced_run.make_callback()
    callback._active_optimization_run_id = "op_0123456789Ab"

    result, exporter = _traced_run.run(
        _wrap_like_gepa(FailedPredictionProgram()),
        DummyLM([{"answer": "unused"}]),
        dspy.ChatAdapter(),
        callback=callback,
        question="quiet",
    )

    modules = _traced_run.of_type(exporter.wire(), "module")
    root = next(span for span in modules if span["parent_span_id"] is None)

    assert root["outputs"] == {"result": {"completion_text": "invalid response", "format_reward": -1}}
    assert isinstance(result[0], FailedPrediction)
    assert len(result[1]) == 1


def test_active_gepa_capture_keeps_a_nested_module_tuple_unchanged():
    callback = _traced_run.make_callback()
    callback._active_optimization_run_id = "op_0123456789Ab"

    result, exporter = _traced_run.run(
        _wrap_like_gepa(ProgramWithNestedTuple()),
        DummyLM([]),
        dspy.ChatAdapter(),
        callback=callback,
        question="quiet",
    )

    modules = _traced_run.of_type(exporter.wire(), "module")
    root = next(span for span in modules if span["parent_span_id"] is None)
    nested = next(span for span in modules if span["parent_span_id"] == root["span_id"])

    assert root["outputs"] == {"answer": "QUIET"}
    assert nested["outputs"] == {"result": [{"answer": "QUIET"}, []]}
    assert result[0].answer == "QUIET"


def test_active_gepa_capture_inside_an_existing_trace_normalizes_the_evaluated_program():
    callback = _traced_run.make_callback()
    callback._active_optimization_run_id = "op_0123456789Ab"
    trace = TraceDraft(streaming=True).start()
    context.set_current_trace(trace)
    evaluation = context.create_child_span("Evaluate", models.SpanType.EVALUATION)
    context.push_span(evaluation)

    try:
        result, exporter = _traced_run.run(
            _wrap_like_gepa(ProgramWithNestedTuple()),
            DummyLM([]),
            dspy.ChatAdapter(),
            callback=callback,
            question="quiet",
        )
    finally:
        context.pop_span()
        context.set_current_trace(None)

    modules = _traced_run.of_type(exporter.wire(), "module")
    program = next(span for span in modules if span["parent_span_id"] == str(evaluation.span_id))
    nested = next(span for span in modules if span["parent_span_id"] == program["span_id"])

    assert program["outputs"] == {"answer": "QUIET"}
    assert nested["outputs"] == {"result": [{"answer": "QUIET"}, []]}
    assert result[0].answer == "QUIET"


def test_ordinary_evaluated_prediction_tuple_inside_an_optimization_stays_a_tuple():
    callback = _traced_run.make_callback()
    callback._active_optimization_run_id = "op_0123456789Ab"
    trace = TraceDraft(streaming=True).start()
    context.set_current_trace(trace)
    evaluation = context.create_child_span("Evaluate", models.SpanType.EVALUATION)
    context.push_span(evaluation)

    try:
        result, exporter = _traced_run.run(
            PredictionTupleProgram(),
            DummyLM([]),
            dspy.ChatAdapter(),
            callback=callback,
            question="quiet",
        )
    finally:
        context.pop_span()
        context.set_current_trace(None)

    (program,) = _traced_run.of_type(exporter.wire(), "module")
    assert program["outputs"] == {"result": [{"answer": "QUIET"}, []]}
    assert result[0].answer == "QUIET"


def test_bootstrap_shaped_tuple_outside_an_optimization_stays_a_tuple():
    result, exporter = _traced_run.run(
        _wrap_like_gepa(DirectProgram()),
        DummyLM([]),
        dspy.ChatAdapter(),
        question="quiet",
    )

    (root,) = _traced_run.of_type(exporter.wire(), "module")
    assert root["outputs"] == {"result": [{"answer": "QUIET"}, []]}
    assert result[0].answer == "QUIET"


def test_unrecognized_tuple_inside_an_optimization_stays_a_tuple():
    callback = _traced_run.make_callback()
    callback._active_optimization_run_id = "op_0123456789Ab"

    result, exporter = _traced_run.run(
        TupleProgram(),
        DummyLM([]),
        dspy.ChatAdapter(),
        callback=callback,
        question="quiet",
    )

    (root,) = _traced_run.of_type(exporter.wire(), "module")
    assert root["outputs"] == {"result": ["QUIET", []]}
    assert result == ("QUIET", [])


def test_prediction_tuple_at_an_optimization_trace_root_stays_a_tuple():
    callback = _traced_run.make_callback()
    callback._active_optimization_run_id = "op_0123456789Ab"

    result, exporter = _traced_run.run(
        PredictionTupleProgram(),
        DummyLM([]),
        dspy.ChatAdapter(),
        callback=callback,
        question="quiet",
    )

    (root,) = _traced_run.of_type(exporter.wire(), "module")
    assert root["outputs"] == {"result": [{"answer": "QUIET"}, []]}
    assert result[0].answer == "QUIET"


def test_malformed_bootstrap_trace_inside_an_optimization_stays_a_tuple():
    callback = _traced_run.make_callback()
    callback._active_optimization_run_id = "op_0123456789Ab"

    result, exporter = _traced_run.run(
        MalformedTraceProgram(),
        DummyLM([]),
        dspy.ChatAdapter(),
        callback=callback,
        question="quiet",
    )

    (root,) = _traced_run.of_type(exporter.wire(), "module")
    assert root["outputs"] == {
        "result": [
            {"answer": "QUIET"},
            [["not a module", {}, {"answer": "QUIET"}]],
        ]
    }
    assert result[0].answer == "QUIET"
