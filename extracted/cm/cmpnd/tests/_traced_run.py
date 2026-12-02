"""Run a real DSPy program under the real callback and collect what it exports.

The adapter-span and prompt-reference tests need DSPy's own dispatch, not
hand-driven hooks: the defects they pin come from how ``with_callbacks`` wraps
``format`` and ``parse`` once per subclass level, and from how the adapter hands
its rendered messages to the LM. So these helpers drive a real ``dspy.Predict``
(or ``dspy.RLM``) with a real adapter and ``DummyLM``, and capture the spans the
callback hands to its exporter, whether it streams them or batches them.
"""

from __future__ import annotations

import inspect
import json
from typing import Any
from unittest import mock

import dspy
import pytest
from dspy.utils.callback import BaseCallback
from dspy.utils.dummies import DummyLM

from cmpnd_ingest.bodies import span_body
from cmpnd_ingest.trace_records import ClosedSpan, CompletedTrace, TraceStart
from tests.load.rlm_size_report import FakeInterpreter, interpreter_output, rlm_answers

# DSPy 3.5 adapters render a typed `dspy.adapters.Prompt` rather than chat messages.
TYPED_PROMPTS = hasattr(dspy.adapters, "Prompt")
# The lm_call input that holds the prompt.
PROMPT_KEY = "prompt" if TYPED_PROMPTS else "messages"


def thought_field(signature: Any) -> str:
    """The field a predictor asks an LM with no native reasoning to write its thinking to.

    DSPy 3.5 types ``reasoning`` as ``dspy.Reasoning`` and asks such an LM for a ``plan``
    field instead. Earlier DSPy asks for ``reasoning``.
    """
    extra = signature.output_fields["reasoning"].json_schema_extra or {}
    return extra.get("__dspy_reasoning_fallback", "reasoning")


def as_chat(rendering: Any) -> list[dict[str, Any]]:
    """A resolved prompt as chat messages, the form DSPy records in ``lm.history``."""
    if not TYPED_PROMPTS:
        return rendering
    chat = [{"role": "system", "content": rendering["system"]}] if rendering.get("system") else []
    for message in rendering["messages"]:
        chat.append({"role": message["role"], "content": "".join(part["text"] for part in message["parts"])})
    return chat


def rendering(outputs: dict[str, Any]) -> Any:
    """The prompt an adapter_format span's outputs hold."""
    return outputs if TYPED_PROMPTS else outputs["result"]


class CaptureExporter:
    """An exporter double that keeps every closed span in the order it was handed over."""

    def __init__(self) -> None:
        self.spans: list[ClosedSpan] = []
        self.traces: list[CompletedTrace] = []
        # The LM the run called, so a test can read the prompts it received.
        self.lm: Any = None

    def export_span(self, span: ClosedSpan) -> None:
        self.spans.append(span)

    def export_trace(self, trace: CompletedTrace) -> None:
        self.traces.append(trace)
        self.spans.extend(trace.spans)

    def export_trace_start(self, trace: TraceStart) -> None:
        pass

    def export_trace_finalize(self, trace: CompletedTrace) -> None:
        self.traces.append(trace)

    def wire(self) -> list[dict[str, Any]]:
        """Each span as it goes on the wire, in export order."""
        return [span_body(s) for s in self.spans]


def make_callback(**kwargs: Any) -> Any:
    with mock.patch("cmpnd.exporter.ensure_exporter_started", autospec=True):
        from cmpnd.callback import CmpndCallback

        return CmpndCallback(**kwargs)


def run(program: Any, lm: Any, adapter: Any, callback: Any = None, **inputs: Any) -> tuple[Any, CaptureExporter]:
    """Call ``program(**inputs)`` with ``lm`` and ``adapter`` under the callback."""
    exp = CaptureExporter()
    exp.lm = lm
    cb = callback or make_callback()
    with mock.patch("cmpnd.exporter.get_exporter", autospec=True, return_value=exp):
        with dspy.context(lm=lm, adapter=adapter, callbacks=[cb]):
            result = program(**inputs)
    return result, exp


def run_rlm(
    turns: int, adapter: Any = None, callback: Any = None, output_size: int = 7_000
) -> tuple[Any, CaptureExporter]:
    """A real ``dspy.RLM`` for ``turns`` iterations, ending in its extract fallback.

    Skips the calling test on a DSPy without the interpreter hooks (before
    3.3.1), whose RLM takes neither ``max_iters`` nor a caller-owned interpreter.
    """
    if not hasattr(BaseCallback, "on_interpreter_execute_start"):
        pytest.skip("needs DSPy>=3.3.1 (RLM with a caller-owned CodeInterpreter)")
    rlm = dspy.RLM("question -> answer", max_iters=turns)
    adapter = adapter or dspy.ChatAdapter()
    interpreter = FakeInterpreter(lambda t: interpreter_output(t, output_size))
    # DSPy 3.4 renamed RLM.forward's caller-owned interpreter parameter from
    # positional ``interpreter`` to keyword-only ``interpreter_factory``.
    new_rlm_api = "interpreter_factory" in inspect.signature(getattr(rlm, "forward")).parameters

    def _call_rlm(**kw: Any) -> Any:
        if new_rlm_api:
            return rlm(interpreter_factory=lambda: interpreter, **kw)
        return rlm(interpreter, **kw)

    return run(
        _call_rlm,
        DummyLM(rlm_answers(turns), adapter=adapter),
        adapter,
        callback=callback,
        question="Which rows changed?",
    )


def of_type(wire: list[dict[str, Any]], span_type: str) -> list[dict[str, Any]]:
    return [s for s in wire if s["span_type"] == span_type]


def wire_bytes(span: dict[str, Any]) -> int:
    return len(json.dumps(span))
