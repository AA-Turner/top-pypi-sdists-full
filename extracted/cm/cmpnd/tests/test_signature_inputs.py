"""A signature passed as an input is recorded by name, not by its repr.

DSPy hands a hook the called method's arguments. Two of those arguments are
signature classes: every adapter ``format``/``parse`` call takes the predictor's
``signature``, and DSPy's RLM on ``main`` passes ``signature=`` to its per-turn
``Predict`` on every turn. The repr of a signature class embeds its whole
instructions and every field's metadata, so recording it verbatim copies
kilobytes of prompt into each span, every turn. The span already records the
signature's fields and instructions once, as its own attributes.

These drive real DSPy dispatch over DSPy's ``DummyLM`` on every supported
version.
"""

from __future__ import annotations

import inspect
import json
from typing import Any
from unittest import mock

import pytest

from cmpnd.configuration import configure
from cmpnd.context import clear_context

dspy = pytest.importorskip("dspy")

from dspy.utils.dummies import DummyLM  # noqa: E402

from cmpnd_ingest.bodies import span_body  # noqa: E402
from tests.load.rlm_size_report import rlm_thought_field  # noqa: E402
from tests.test_eval_trace_grouping import RecordingExporter  # noqa: E402

#: A phrase that appears only in the signature's instructions, so finding it in
#: a span's inputs means the signature's repr got in.
_SENTINEL = "Consult the gazetteer of seventeen capitals before answering"


class GazetteerQA(dspy.Signature):
    __doc__ = f"{_SENTINEL}. Answer with the capital city alone."

    question: str = dspy.InputField()
    answer: str = dspy.OutputField()


class OverridingProgram(dspy.Module):
    """Calls its predictor with ``signature=``, as DSPy main's RLM does each turn."""

    def __init__(self) -> None:
        super().__init__()
        self.predict = dspy.Predict("question -> answer")

    def forward(self, question: str) -> Any:
        return self.predict(signature=GazetteerQA, question=question)


@pytest.fixture(autouse=True)
def _sdk_configured():
    configure(api_key="test_key", endpoint="http://localhost:8000")
    yield
    clear_context()
    import cmpnd.configuration
    from cmpnd.exporter import shutdown_exporter

    cmpnd.configuration._config = None
    shutdown_exporter()


def _spans(program: Any, lm: Any, **inputs: Any) -> list[Any]:
    """Run ``program`` under the callback; return every span it exported."""
    from cmpnd.callback import CmpndCallback

    with mock.patch("cmpnd.exporter.ensure_exporter_started", autospec=True):
        callback = CmpndCallback()
    recorder = RecordingExporter()

    with (
        mock.patch("cmpnd.exporter.get_exporter", autospec=True, return_value=recorder),
        dspy.context(lm=lm, callbacks=[callback]),
    ):
        program(**inputs)

    spans = [s for t in recorder.traces for s in t.spans] + recorder.spans
    assert spans, "the run exported no spans"
    return spans


def _inputs_json(span: Any) -> str:
    return json.dumps(span_body(span).get("inputs") or {})


def _of_type(spans: list[Any], span_type: str) -> list[Any]:
    found = [s for s in spans if s.span_type == span_type]
    assert found, f"no {span_type} span among {[s.name for s in spans]}"
    return found


def test_adapter_spans_record_the_signature_by_name():
    spans = _spans(dspy.Predict(GazetteerQA), DummyLM([{"answer": "Paris"}]), question="Capital of France?")

    for span_type in ("adapter_format", "adapter_parse"):
        for span in _of_type(spans, span_type):
            assert _SENTINEL not in _inputs_json(span), f"{span.name} inputs carry the signature's instructions"
            assert span_body(span)["inputs"]["signature"] == "GazetteerQA"


def test_a_predict_called_with_signature_records_it_by_name():
    spans = _spans(OverridingProgram(), DummyLM([{"answer": "Paris"}]), question="Capital of France?")

    (predict,) = _of_type(spans, "predict")
    assert _SENTINEL not in _inputs_json(predict)
    inputs = span_body(predict)["inputs"]
    assert inputs["signature"] == "GazetteerQA"
    assert inputs["question"] == "Capital of France?"


def test_a_string_signature_is_recorded_by_its_fields():
    """A signature built from a string has no class name of its own."""
    spans = _spans(dspy.Predict("question -> answer"), DummyLM([{"answer": "Paris"}]), question="Capital of France?")

    for span in _of_type(spans, "adapter_format"):
        assert span_body(span)["inputs"]["signature"] == "question -> answer"


def _rlm_takes_an_interpreter_factory() -> bool:
    rlm = getattr(dspy, "RLM", None)
    return rlm is not None and "interpreter_factory" in inspect.signature(rlm.__init__).parameters


@pytest.mark.skipif(not _rlm_takes_an_interpreter_factory(), reason="this DSPy's RLM takes no interpreter_factory")
def test_an_rlm_turn_carries_no_action_instructions():
    """One RLM turn, with an interpreter that runs no Deno and submits at once."""
    from dspy.primitives.python_interpreter import FinalOutput

    class SubmittingInterpreter:
        tools: dict[str, Any] = {}

        def start(self) -> None:
            pass

        def shutdown(self) -> None:
            pass

        def execute(self, code: str, variables: Any = None) -> Any:
            return FinalOutput({"answer": "Paris"})

    rlm = dspy.RLM(GazetteerQA, interpreter_factory=SubmittingInterpreter, max_iters=2)
    turn = {rlm_thought_field(): "look it up", "code": "```python\nSUBMIT(answer='Paris')\n```"}
    spans = _spans(rlm, DummyLM([turn] * 2), question="Capital of France?")

    action_instructions = rlm.generate_action.signature.instructions
    assert _SENTINEL in action_instructions, "premise: RLM's action instructions embed the task's"
    for span_type in ("predict", "adapter_format", "adapter_parse"):
        for span in _of_type(spans, span_type):
            assert _SENTINEL not in _inputs_json(span), f"{span.name} inputs carry RLM's action instructions"
