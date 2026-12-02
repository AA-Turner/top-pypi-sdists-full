"""One adapter span per adapter call, however deep the adapter's class sits.

``Adapter.__init_subclass__`` wraps ``format`` and ``parse`` with
``with_callbacks`` on every subclass, so a ``JSONAdapter.format`` call fires the
format hooks twice and a ``BAMLAdapter.format`` call three times, each with a
fresh ``call_id`` and the same instance. The callback records the outermost call
only. These tests run the real adapters under DSPy's own dispatch.
"""

from __future__ import annotations

import dataclasses

import pytest

pytest.importorskip("dspy")

import dspy
from dspy.adapters.baml_adapter import BAMLAdapter
from dspy.utils.dummies import DummyLM

from cmpnd.configuration import configure
from cmpnd.context import clear_context, get_current_span
from tests import _traced_run

ADAPTERS = [dspy.ChatAdapter, dspy.JSONAdapter, dspy.XMLAdapter, BAMLAdapter]


@pytest.fixture(autouse=True)
def _configured():
    configure(api_key="test_key", endpoint="http://localhost:8000")
    yield
    clear_context()
    import cmpnd.configuration

    cmpnd.configuration._config = None


def _predict_once(adapter_cls, callbacks=True):
    program = dspy.Predict("question -> answer")
    lm = DummyLM([{"answer": "Paris"}], adapter=adapter_cls())
    if not callbacks:
        with dspy.context(lm=lm, adapter=adapter_cls()):
            return program(question="What is the capital of France?"), None
    return _traced_run.run(program, lm, adapter_cls(), question="What is the capital of France?")


@pytest.mark.parametrize("adapter_cls", ADAPTERS, ids=lambda a: a.__name__)
def test_one_format_and_one_parse_span_per_call(adapter_cls):
    result, exp = _predict_once(adapter_cls)
    wire = exp.wire()

    formats = _traced_run.of_type(wire, "adapter_format")
    parses = _traced_run.of_type(wire, "adapter_parse")
    assert len(formats) == 1, [s["name"] for s in formats]
    assert len(parses) == 1, [s["name"] for s in parses]
    assert formats[0]["name"] == f"{adapter_cls.__name__}.format"
    assert parses[0]["name"] == f"{adapter_cls.__name__}.parse"
    assert result.answer == "Paris"


@pytest.mark.parametrize("adapter_cls", ADAPTERS, ids=lambda a: a.__name__)
def test_the_kept_span_records_what_the_lm_received(adapter_cls):
    _, exp = _predict_once(adapter_cls)
    wire = exp.wire()
    (fmt,) = _traced_run.of_type(wire, "adapter_format")
    (parse,) = _traced_run.of_type(wire, "adapter_parse")
    (predict,) = _traced_run.of_type(wire, "predict")

    # The kept span hangs directly under the Predict, not under a collapsed twin.
    assert fmt["parent_span_id"] == predict["span_id"]
    assert parse["parent_span_id"] == predict["span_id"]
    messages = _traced_run.as_chat(_traced_run.rendering(fmt["outputs"]))
    assert [m["role"] for m in messages] == ["system", "user"]
    assert "What is the capital of France?" in messages[-1]["content"]
    assert parse["outputs"] == {"answer": "Paris"}


@pytest.mark.parametrize("adapter_cls", ADAPTERS, ids=lambda a: a.__name__)
def test_the_kept_span_records_named_inputs(adapter_cls):
    """An outer wrapper sees only ``*args``; the kept span carries the method's names."""
    _, exp = _predict_once(adapter_cls)
    wire = exp.wire()
    (fmt,) = _traced_run.of_type(wire, "adapter_format")
    (parse,) = _traced_run.of_type(wire, "adapter_parse")
    assert set(fmt["inputs"]) == {"signature", "demos", "inputs"}
    assert fmt["inputs"]["inputs"] == {"question": "What is the capital of France?"}
    assert set(parse["inputs"]) == {"signature", "completion"}


@pytest.mark.parametrize("adapter_cls", ADAPTERS, ids=lambda a: a.__name__)
def test_program_output_is_unchanged_by_tracing(adapter_cls):
    traced, _ = _predict_once(adapter_cls)
    untraced, _ = _predict_once(adapter_cls, callbacks=False)
    assert traced.toDict() == untraced.toDict()


def test_the_context_stack_is_balanced_after_collapsed_calls():
    """A skipped call's end hook must not pop a span it never pushed."""
    _predict_once(BAMLAdapter or dspy.JSONAdapter)
    assert get_current_span() is None


def test_a_user_adapter_calling_super_format_yields_one_span():
    class ShoutingAdapter(dspy.JSONAdapter):
        def format(self, signature, demos, inputs):
            rendered = super().format(signature, demos, inputs)
            if _traced_run.TYPED_PROMPTS:  # DSPy 3.5 renders a frozen Prompt.
                return dataclasses.replace(rendered, system=rendered.system + "\nANSWER LOUDLY.")
            rendered[-1]["content"] = rendered[-1]["content"] + "\nANSWER LOUDLY."
            return rendered

    _, exp = _predict_once(ShoutingAdapter)
    wire = exp.wire()
    formats = _traced_run.of_type(wire, "adapter_format")
    assert len(formats) == 1
    # The outer span is the one kept, so it records what the LM received.
    shouted = _traced_run.as_chat(_traced_run.rendering(formats[0]["outputs"]))
    assert any(m["content"].endswith("ANSWER LOUDLY.") for m in shouted)


def test_two_calls_on_one_adapter_are_two_spans():
    """The guard collapses re-entrant wrappers, not sequential calls."""
    adapter = dspy.JSONAdapter()
    program = dspy.Predict("question -> answer")
    lm = DummyLM([{"answer": "Paris"}, {"answer": "Rome"}], adapter=adapter)

    class Twice(dspy.Module):
        def __init__(self):
            super().__init__()
            self.p = program

        def forward(self, question):
            self.p(question=question)
            return self.p(question=question + " again")

    _, exp = _traced_run.run(Twice(), lm, adapter, question="Capital?")
    wire = exp.wire()
    assert len(_traced_run.of_type(wire, "adapter_format")) == 2
    assert len(_traced_run.of_type(wire, "adapter_parse")) == 2
