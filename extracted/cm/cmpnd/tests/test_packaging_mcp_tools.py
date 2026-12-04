"""Tests for how `cmpnd.packaging` carries a tool whose body is not source.

Two kinds of MCP tool reach here and they part ways on one fact: whether the server it
came from is recoverable at all.

`cmpnd.mcp_tools` records the server, so the bundle states `cmpnd.mcp_tools(url)` again
in `program.py`, with the URL and no credential, and selects each tool by its name. The
import check and the worker build the tools from that call, and the manifest carries the
registry's pinned declaration of each.

A bare `dspy.Tool.from_mcp_tool` records nothing, and is refused. The trap it exists for
is that `inspect.getsource` on DSPy's closure SUCCEEDS — it hands back DSPy's own
three-line body — so without the refusal a deploy ships a program whose tool silently
does nothing the user wrote.

Local, packaged-source tools are unchanged by all of this and one test here says so.
"""

from __future__ import annotations

import functools
from typing import Any

import pytest

dspy = pytest.importorskip("dspy")

import cmpnd  # noqa: E402
from cmpnd import mcp_servers  # noqa: E402
from cmpnd._runtime_tools import mark_runtime_tool  # noqa: E402
from cmpnd.packaging import declared_module_tools, generate_program_files  # noqa: E402

global_search_tool: Any = None
global_search_tools: Any = None


class _FakeMcpTool:
    name = "web_search"
    description = "Search the web for a query."
    inputSchema = {  # noqa: N815 — the MCP wire name, not ours
        "type": "object",
        "properties": {"q": {"type": "string"}},
        "required": ["q"],
    }


class _FakeSession:
    async def call_tool(self, name: str, arguments: dict[str, Any]) -> Any:
        return {}


def _react_with(tool: Any) -> dspy.Module:
    return dspy.ReAct("question -> answer", tools=[tool])


# The real thing: Exa's own `web_search_exa`, through the reducer's shape. `numResults`
# really is declared `number` and not `integer`, which is why it synthesizes as `float`.
_EXA_SERVER = "https://mcp.exa.ai/mcp"
_EXA_SEARCH = mcp_servers.PinnedTool(
    server_url=_EXA_SERVER,
    tool_name="web_search_exa",
    schema_hash="c" * 64,
    input_schema={
        "type": ["object"],
        "properties": {
            "numResults": {"type": ["number"], "description": "Number of search results to return"},
            "query": {"type": ["string"], "description": "Search query"},
        },
        "required": ["query"],
    },
    description="Search the web and get contents from the results.",
)


def _exa_tools(monkeypatch: pytest.MonkeyPatch, tool_name: str = "web_search_exa") -> list[Any]:
    """Tools as `cmpnd.mcp_tools` returns them, with the network stood in for."""

    class _ServerTool:
        name = tool_name
        description = "Search the web and get contents from the results."
        inputSchema = {  # noqa: N815
            "type": "object",
            "properties": {"query": {"type": "string"}, "numResults": {"type": "number"}},
            "required": ["query"],
        }

    monkeypatch.setattr(
        mcp_servers,
        "_connect",
        lambda url, headers, timeout_s: (_FakeSession(), [_ServerTool()]),
    )
    return mcp_servers.mcp_tools(_EXA_SERVER, auth=mcp_servers.Bearer("notarealkey"))


def _source(module: Any) -> str:
    files = generate_program_files(module)
    return files.program + "\n" + files.entrypoint


@pytest.fixture
def registry_tools(monkeypatch: pytest.MonkeyPatch) -> None:
    """`cmpnd.mcp_tools(url)` as the import check runs it: tools built from the registry's pins."""

    def built(url: str, **_: Any) -> list[Any]:
        reference = mcp_servers.McpToolReference(server_url=url, tool_name="web_search_exa")
        return [mcp_servers._tool_from_pinned(_EXA_SEARCH, reference, "{tool} has no session in this test")]

    monkeypatch.setattr(cmpnd, "mcp_tools", built)


class TestTheServerCall:
    """What an MCP tool becomes: the `cmpnd.mcp_tools(url)` call the notebook made."""

    def test_program_py_states_the_server_and_no_credential(self, monkeypatch):
        files = generate_program_files(_react_with(_exa_tools(monkeypatch)[0]))
        assert "import cmpnd" in files.program
        assert (
            f"_tools_at_mcp_exa_ai = {{tool.name: tool for tool in cmpnd.mcp_tools({_EXA_SERVER!r})}}" in files.program
        )
        assert "notarealkey" not in files.program + files.entrypoint + files.state

    def test_the_entrypoint_selects_the_tool_by_name(self, monkeypatch):
        files = generate_program_files(_react_with(_exa_tools(monkeypatch)[0]))
        assert "from program import _tools_at_mcp_exa_ai" in files.entrypoint
        assert "tools=[_tools_at_mcp_exa_ai['web_search_exa']]" in files.entrypoint

    def test_no_stub_and_no_declaration_in_the_source(self, monkeypatch):
        source = _source(_react_with(_exa_tools(monkeypatch)[0]))
        assert "def web_search_exa" not in source
        assert "__cmpnd" not in source
        assert "_mcp_tool(" not in source

    def test_a_stated_credential_name_is_stated_again(self, monkeypatch):
        monkeypatch.setattr(mcp_servers, "_connect", lambda url, headers, timeout_s: (_FakeSession(), [_FakeMcpTool()]))
        tool = mcp_servers.mcp_tools(_EXA_SERVER, auth=mcp_servers.Bearer("notarealkey"), credential_name="exa-prod")[0]
        files = generate_program_files(_react_with(tool))
        assert f"cmpnd.mcp_tools({_EXA_SERVER!r}, credential_name='exa-prod')" in files.program

    def test_the_source_is_valid_python(self, monkeypatch):
        files = generate_program_files(_react_with(_exa_tools(monkeypatch)[0]))
        compile(files.program, "program.py", "exec")
        compile(files.entrypoint, "entrypoint.py", "exec")

    def test_an_rlm_program_carries_its_mcp_tools_too(self, monkeypatch):
        files = generate_program_files(dspy.RLM("question -> answer", tools=[_exa_tools(monkeypatch)[0]]))
        assert "cmpnd.mcp_tools(" in files.program
        assert "tools=[_tools_at_mcp_exa_ai['web_search_exa']]" in files.entrypoint

    def test_a_renamed_mcp_tool_is_refused(self, monkeypatch):
        tool = _exa_tools(monkeypatch)[0]
        tool.name = "fetch_pages"
        with pytest.raises(ValueError, match=r"web_search_exa.*fetch_pages.*cmpnd deploy FILE"):
            generate_program_files(_react_with(tool))

    def test_no_cmpnd_import_when_the_program_has_no_mcp_tools(self):
        files = generate_program_files(_react_with(dspy.Tool(_add_at_module_scope)))
        assert "cmpnd" not in files.program + files.entrypoint

    @pytest.mark.parametrize("binding", ["closure", "global", "list", "global_list", "equivalent"])
    @pytest.mark.usefixtures("registry_tools")
    def test_composed_source_preserves_mcp_bindings(self, monkeypatch, binding):
        search_tool = _exa_tools(monkeypatch)[0]
        search_tools = [search_tool, dspy.Tool(_add_at_module_scope)]
        equivalent_tool = _exa_tools(monkeypatch)[0]
        monkeypatch.setitem(globals(), "global_search_tool", search_tool)
        monkeypatch.setitem(globals(), "global_search_tools", search_tools)

        class ClosureSearch(dspy.Module):
            def __init__(self):
                super().__init__()
                self.react = dspy.ReAct("question -> answer", tools=[search_tool], max_iters=1)

        class GlobalSearch(dspy.Module):
            def __init__(self):
                super().__init__()
                self.react = dspy.ReAct("question -> answer", tools=[global_search_tool], max_iters=1)

        class ListSearch(dspy.Module):
            def __init__(self):
                super().__init__()
                self.react = dspy.ReAct("question -> answer", tools=search_tools, max_iters=1)

        class GlobalListSearch(dspy.Module):
            def __init__(self):
                super().__init__()
                self.react = dspy.ReAct("question -> answer", tools=global_search_tools, max_iters=1)

        class EquivalentSearch(dspy.Module):
            def __init__(self):
                super().__init__()
                self.react = dspy.ReAct("question -> answer", tools=[search_tool], max_iters=1)
                self.second = dspy.ReAct("question -> answer", tools=[equivalent_tool], max_iters=1)

        cls = {
            "closure": ClosureSearch,
            "global": GlobalSearch,
            "list": ListSearch,
            "global_list": GlobalListSearch,
            "equivalent": EquivalentSearch,
        }[binding]
        files = generate_program_files(cls())
        namespace: dict[str, Any] = {}
        exec(compile(files.program, "program.py", "exec"), namespace)  # noqa: S102
        rebuilt = namespace[cls.__name__]()
        tool = rebuilt.react.tools["web_search_exa"]
        assert rebuilt.react.max_iters == 1
        assert set(tool.args) == {"query", "numResults"}
        assert mcp_servers.mcp_tool_reference(tool) is not None
        if binding in ("list", "global_list"):
            assert rebuilt.react.tools["_add_at_module_scope"](x=2, y=3) == 5

    @pytest.mark.parametrize(
        "unsupported",
        ["cycle", "key", "partial", "callable", "lambda", "bound_method", "wrapped_partial", "wrapped_callable"],
    )
    def test_unsupported_tool_containers_refuse_packaging(self, monkeypatch, unsupported):
        search_tools: Any = [_exa_tools(monkeypatch)[0]]
        if unsupported == "cycle":
            search_tools.append(search_tools)
        elif unsupported == "key":
            search_tools = {object(): search_tools[0]}
        else:

            class Add:
                def __call__(self, x: int, y: int) -> int:
                    return x + y

            local_tool = functools.partial(_add_at_module_scope, x=2) if "partial" in unsupported else Add()
            if unsupported == "lambda":
                local_tool = lambda x, y: x + y  # noqa: E731 — exercise an unsupported lambda binding
            elif unsupported == "bound_method":
                local_tool = Add().__call__
            if unsupported.startswith("wrapped_"):
                local_tool = dspy.Tool(local_tool, name="local_add", desc="Add numbers")
            search_tools.append(local_tool)

        class Research(dspy.Module):
            def __init__(self):
                super().__init__()
                self.react = dspy.ReAct("question -> answer", tools=[])

            def forward(self, question):
                return search_tools

        module = Research()
        module.react = _react_with(_exa_tools(monkeypatch)[0])
        with pytest.raises(ValueError, match="deploy the authored source file"):
            generate_program_files(module)


class TestBareFromMcpTool:
    def test_the_refusal_names_the_constructor_and_shows_the_one_line_change(self):
        module = _react_with(dspy.Tool.from_mcp_tool(_FakeSession(), _FakeMcpTool()))
        with pytest.raises(ValueError) as excinfo:
            generate_program_files(module)
        message = str(excinfo.value)
        assert "cmpnd.mcp_tools" in message
        assert "web_search" in message
        assert "dspy.ReAct" in message, "the message should show the change, not just name it"

    def test_dspys_own_closure_body_is_never_what_gets_packaged(self):
        """The regression this refusal exists to prevent, asserted directly.

        Before the refusal, the generated source carried `await session.call_tool(...)` —
        DSPy's internals, extracted as if the user had written them.
        """
        module = _react_with(dspy.Tool.from_mcp_tool(_FakeSession(), _FakeMcpTool()))
        with pytest.raises(ValueError):
            generate_program_files(module)


class TestPlainToolsAreUnaffected:
    def test_a_source_tool_still_packages(self):
        # Module-level, because that is what source extraction can reach; the point
        # here is only that the MCP check did not fire on an ordinary tool.
        module = _react_with(dspy.Tool(_add_at_module_scope))
        assert "def _add_at_module_scope(" in generate_program_files(module).program

    def test_a_source_tool_and_an_mcp_tool_ride_together(self, monkeypatch):
        """A second kind of tool beside packaged source, not a replacement."""
        tools = _exa_tools(monkeypatch)
        module = dspy.ReAct("question -> answer", tools=[tools[0], dspy.Tool(_add_at_module_scope)])
        files = generate_program_files(module)
        assert "return x + y" in files.program, "the local tool's body is still extracted as source"
        assert "tools=[_tools_at_mcp_exa_ai['web_search_exa'], _add_at_module_scope]" in files.entrypoint

    def test_user_tool_in_the_platform_namespace_is_refused(self):
        module = dspy.ReAct(
            "question -> answer",
            tools=[dspy.Tool(_add_at_module_scope, name="cmpnd_inspect_tool_schema")],
        )
        with pytest.raises(ValueError, match="cmpnd_inspect_tool_schema.*rename"):
            generate_program_files(module)

    def test_user_cannot_claim_platform_provenance_with_a_boolean_attribute(self):
        tool = dspy.Tool(_add_at_module_scope, name="ordinary_tool")
        tool._cmpnd_runtime_tool = True
        module = _react_with(tool)
        del module.tools[tool.name]
        module.tools["cmpnd_inspect_tool_schema"] = tool

        with pytest.raises(ValueError, match="cmpnd_inspect_tool_schema.*rename"):
            generate_program_files(module)

    def test_runtime_platform_tool_is_not_packaged(self):
        module = _react_with(dspy.Tool(_add_at_module_scope))
        ambient = mark_runtime_tool(dspy.Tool(_runtime_inspector_at_module_scope, name="cmpnd_inspect_tool_schema"))
        module.tools[ambient.name] = ambient

        assert "cmpnd_inspect_tool_schema" not in declared_module_tools(module)

    def test_marked_non_platform_tool_is_still_packaged(self):
        module = _react_with(dspy.Tool(_add_at_module_scope))
        marked = dspy.Tool(_add_at_module_scope, name="inspect_tool_schema")
        marked._cmpnd_runtime_tool = True
        module.tools[marked.name] = marked

        assert "inspect_tool_schema" in declared_module_tools(module)


def _add_at_module_scope(x: int, y: int) -> int:
    """Add two numbers."""
    return x + y


def _runtime_inspector_at_module_scope(tool: str) -> str:
    """Test-only stand-in for the worker's ambient schema inspector."""
    return tool
