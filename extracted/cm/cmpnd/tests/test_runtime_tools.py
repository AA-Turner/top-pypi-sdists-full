from __future__ import annotations

import copy

import dspy

from cmpnd._runtime_tools import is_react_final_tool, is_runtime_tool, mark_runtime_tool


def _lookup(query: str) -> str:
    """Look a query up."""
    return query


def test_reacts_own_final_tool_is_recognized_on_every_dspy() -> None:
    react = dspy.ReAct("q -> a", tools=[_lookup])

    final = [name for name, tool in react.tools.items() if is_react_final_tool(name, tool)]

    assert final in (["finish"], ["submit"])
    assert [name for name, tool in react.deepcopy().tools.items() if is_react_final_tool(name, tool)] == final


def test_a_users_tool_named_submit_is_not_reacts_final_tool() -> None:
    def submit(form: str) -> str:
        return form

    assert not is_react_final_tool("submit", dspy.Tool(submit))


def test_an_arbitrary_boolean_on_a_tool_is_not_runtime_provenance() -> None:
    def inspect_schema(tool: str) -> str:
        return tool

    tool = dspy.Tool(inspect_schema, name="cmpnd_inspect_tool_schema")
    tool._cmpnd_runtime_tool = True

    assert not is_runtime_tool(tool)


def test_an_arbitrary_boolean_on_a_function_is_not_runtime_provenance() -> None:
    def inspect_schema(tool: str) -> str:
        return tool

    inspect_schema._cmpnd_runtime_tool = True

    assert not is_runtime_tool(dspy.Tool(inspect_schema, name="cmpnd_inspect_tool_schema"))


def test_runtime_provenance_survives_tool_and_module_copies() -> None:
    def inspect_schema(tool: str) -> str:
        return tool

    tool = mark_runtime_tool(dspy.Tool(inspect_schema, name="cmpnd_inspect_tool_schema"))
    react = dspy.ReAct("q -> a", tools=[tool])

    assert is_runtime_tool(copy.copy(tool))
    assert is_runtime_tool(copy.deepcopy(tool))
    assert is_runtime_tool(react.deepcopy().tools[tool.name])


def test_runtime_provenance_survives_callable_normalization() -> None:
    def inspect_schema(tool: str) -> str:
        return tool

    marked = mark_runtime_tool(inspect_schema)

    assert is_runtime_tool(dspy.Tool(marked, name="cmpnd_inspect_tool_schema"))
