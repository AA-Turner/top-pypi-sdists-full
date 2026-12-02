"""Hypothesis properties over live ``dspy.Module`` shapes (§15c).

These exercise the reflector contract via real DSPy modules — no mocks.
"""

from __future__ import annotations

import keyword

import dspy
import pytest
from hypothesis import HealthCheck, assume, given, settings
from hypothesis import strategies as st

from cmpnd._runtime_tools import mark_runtime_tool
from cmpnd.ir import (
    ChainOfThought as IR_ChainOfThought,
)
from cmpnd.ir import (
    Composite as IR_Composite,
)
from cmpnd.ir import (
    Predict as IR_Predict,
)
from cmpnd.ir import program_signature_hash, reflect

ASCII_NAME = st.text(
    alphabet=st.characters(min_codepoint=ord("a"), max_codepoint=ord("z")),
    min_size=1,
    max_size=8,
).filter(lambda s: not keyword.iskeyword(s) and not keyword.issoftkeyword(s) and not hasattr(dspy.Signature, s))


def _make_signature(input_names: list[str], output_names: list[str]) -> str:
    return f"{', '.join(input_names)} -> {', '.join(output_names)}"


@settings(suppress_health_check=[HealthCheck.too_slow], max_examples=30, deadline=None)
@given(
    inputs=st.lists(ASCII_NAME, min_size=1, max_size=3, unique=True),
    outputs=st.lists(ASCII_NAME, min_size=1, max_size=3, unique=True),
)
def test_predict_reflects_to_ir_predict(inputs: list[str], outputs: list[str]) -> None:
    assume(not (set(inputs) & set(outputs)))
    sig_str = _make_signature(inputs, outputs)
    p = dspy.Predict(sig_str)
    ir = reflect(p)
    assert isinstance(ir, IR_Predict)
    assert {n for n, _ in ir.signature.inputs} == set(inputs)
    assert {n for n, _ in ir.signature.outputs} == set(outputs)


@settings(suppress_health_check=[HealthCheck.too_slow], max_examples=30, deadline=None)
@given(
    inputs=st.lists(ASCII_NAME, min_size=1, max_size=3, unique=True),
    outputs=st.lists(ASCII_NAME, min_size=1, max_size=3, unique=True),
)
def test_chain_of_thought_reflects_to_ir_chain_of_thought(inputs: list[str], outputs: list[str]) -> None:
    assume(not (set(inputs) & set(outputs)))
    assume("reasoning" not in inputs and "reasoning" not in outputs)
    sig_str = _make_signature(inputs, outputs)
    cot = dspy.ChainOfThought(sig_str)
    ir = reflect(cot)
    assert isinstance(ir, IR_ChainOfThought)


def test_predict_attr_rename_preserves_composite_hash() -> None:
    """Renaming a Predict attribute on a composite should not change the hash."""

    class AppA(dspy.Module):
        def __init__(self) -> None:
            super().__init__()
            self.qa = dspy.Predict("q -> a")

    class AppB(dspy.Module):
        def __init__(self) -> None:
            super().__init__()
            self.factual = dspy.Predict("q -> a")

    h1 = program_signature_hash(reflect(AppA()))
    h2 = program_signature_hash(reflect(AppB()))
    assert h1 == h2


def test_predict_attr_reorder_preserves_composite_hash() -> None:
    class AppA(dspy.Module):
        def __init__(self) -> None:
            super().__init__()
            self.first = dspy.Predict("q -> a")
            self.second = dspy.Predict("a -> summary")

    class AppB(dspy.Module):
        def __init__(self) -> None:
            super().__init__()
            self.second = dspy.Predict("a -> summary")
            self.first = dspy.Predict("q -> a")

    assert program_signature_hash(reflect(AppA())) == program_signature_hash(reflect(AppB()))


def test_container_stored_predict_visible() -> None:
    """Predict stored inside a container attribute is reachable via named_predictors."""

    class App(dspy.Module):
        def __init__(self) -> None:
            super().__init__()
            self.predictors_list = [dspy.Predict("q -> a")]

    ir = reflect(App())
    # Either Composite with one child or Opaque if the container walker missed it.
    # named_predictors handles containers, so this should be Composite (or Predict
    # if DSPy unwraps a single-element container).
    assert isinstance(ir, (IR_Composite, IR_Predict))


def test_different_field_names_produce_different_hashes() -> None:
    p1 = dspy.Predict("q -> a")
    p2 = dspy.Predict("question -> a")
    assert program_signature_hash(reflect(p1)) != program_signature_hash(reflect(p2))


def test_predict_and_chain_of_thought_differ() -> None:
    """Same user sig — class tag must split them."""
    p = dspy.Predict("q -> a")
    cot = dspy.ChainOfThought("q -> a")
    assert program_signature_hash(reflect(p)) != program_signature_hash(reflect(cot))


def test_react_carries_tool_names() -> None:
    import cmpnd.ir

    def search(query: str) -> str:
        return query

    def weather(city: str) -> str:
        return city

    r = dspy.ReAct("q -> a", tools=[search, weather])
    ir = reflect(r)
    assert isinstance(ir, cmpnd.ir.ReAct)
    assert set(ir.tools) >= {"search", "weather"}


def test_react_tool_set_changes_hash() -> None:
    def a(x: str) -> str:
        return x

    def b(x: str) -> str:
        return x

    def c(x: str) -> str:
        return x

    r1 = dspy.ReAct("q -> a", tools=[a, b])
    r2 = dspy.ReAct("q -> a", tools=[a, c])
    assert program_signature_hash(reflect(r1)) != program_signature_hash(reflect(r2))


def test_react_platform_tool_does_not_change_hash() -> None:
    def search(query: str) -> str:
        return query

    def inspect_schema(tool: str) -> str:
        return tool

    react = dspy.ReAct("q -> a", tools=[search])
    before = program_signature_hash(reflect(react))
    ambient = mark_runtime_tool(dspy.Tool(inspect_schema, name="cmpnd_inspect_tool_schema"))
    react.tools[ambient.name] = ambient

    assert program_signature_hash(reflect(react)) == before


def test_react_user_tool_with_platform_prefix_remains_part_of_identity() -> None:
    def inspect_schema(tool: str) -> str:
        return tool

    plain = dspy.ReAct("q -> a", tools=[])
    user_tool = dspy.ReAct(
        "q -> a",
        tools=[dspy.Tool(inspect_schema, name="cmpnd_inspect_tool_schema")],
    )

    assert program_signature_hash(reflect(user_tool)) != program_signature_hash(reflect(plain))


def test_react_boolean_marker_cannot_remove_an_exposed_alias_from_identity() -> None:
    def inspect_schema(tool: str) -> str:
        return tool

    plain = dspy.ReAct("q -> a", tools=[])
    user_tool = dspy.Tool(inspect_schema, name="ordinary_tool")
    user_tool._cmpnd_runtime_tool = True
    forged = dspy.ReAct("q -> a", tools=[user_tool])
    del forged.tools[user_tool.name]
    forged.tools["cmpnd_inspect_tool_schema"] = user_tool

    assert program_signature_hash(reflect(forged)) != program_signature_hash(reflect(plain))


def test_react_marked_non_platform_tool_remains_part_of_identity() -> None:
    def inspect_schema(tool: str) -> str:
        return tool

    plain = dspy.ReAct("q -> a", tools=[])
    user_tool = dspy.Tool(inspect_schema, name="inspect_tool_schema")
    user_tool._cmpnd_runtime_tool = True
    marked = dspy.ReAct("q -> a", tools=[user_tool])

    assert program_signature_hash(reflect(marked)) != program_signature_hash(reflect(plain))


def test_refine_distinct_from_inner() -> None:
    import cmpnd.ir

    inner = dspy.Predict("q -> a")
    refined = dspy.Refine(module=inner, reward_fn=lambda *_: 1.0, threshold=0.5, N=3)
    ir = reflect(refined)
    assert isinstance(ir, cmpnd.ir.Refine)
    assert program_signature_hash(reflect(refined)) != program_signature_hash(reflect(inner))


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
