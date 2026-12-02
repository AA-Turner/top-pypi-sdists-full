"""Tests for how `cmpnd.packaging` carries a tool whose body is not source.

Two kinds of MCP tool reach here and they part ways on one fact: whether the server and
the credential it was reached with are recoverable at all.

`cmpnd.mcp_tools` records both, so a deploy resolves the reference against the org's
tool-server registry and the bundle carries a **declaration plus a signature** — a real
`def` synthesized from the pinned reduced schema, and a module-level
`__cmpnd_mcp_tools__` naming what was resolved. The body is a refusal, because the worker
answers the call before it runs.

A bare `dspy.Tool.from_mcp_tool` records neither, and is refused. The trap it exists for
is that `inspect.getsource` on DSPy's closure SUCCEEDS — it hands back DSPy's own
three-line body — so without the refusal a deploy ships a program whose tool silently
does nothing the user wrote.

Local, packaged-source tools are unchanged by all of this and one test here says so.
"""

from __future__ import annotations

import ast
import functools
import io
import json
import zipfile
from typing import Any

import pytest

dspy = pytest.importorskip("dspy")

from cmpnd import mcp_servers  # noqa: E402
from cmpnd._runtime_tools import is_react_final_tool, mark_runtime_tool  # noqa: E402
from cmpnd.packaging import declared_module_tools, generate_program_source, generate_source_zip  # noqa: E402


def _authored_tool_names(module: Any) -> set[str]:
    """The rebuilt ReAct's tool names, less the final-output tool ReAct adds itself."""
    return {name for name, tool in module.tools.items() if not is_react_final_tool(name, tool)}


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


class TestTheGeneratedStub:
    """What a resolved MCP tool becomes: a declaration plus a signature."""

    def _source(self, monkeypatch: pytest.MonkeyPatch, module_factory=_react_with) -> str:
        tools = _exa_tools(monkeypatch)
        return generate_program_source(
            module_factory(tools[0]),
            mcp_tools={(_EXA_SERVER, "web_search_exa"): _EXA_SEARCH},
        )

    def test_the_def_carries_the_synthesized_signature(self, monkeypatch):
        source = self._source(monkeypatch)
        assert "def web_search_exa(query: str, numResults: float | None = None) -> dict:" in source

    def test_the_docstring_leads_with_the_servers_own_description(self, monkeypatch):
        source = self._source(monkeypatch)
        assert '"""Search the web and get contents from the results.' in source

    def test_the_docstring_says_the_worker_answers_the_call(self, monkeypatch):
        source = self._source(monkeypatch)
        assert "MCP tool server registered to this org" in source

    def test_the_docstring_states_the_shape_the_result_comes_back_as(self, monkeypatch):
        """The model is this docstring's reader, and the deployed return shape is the
        protocol's own result object — not the flattened string a local run produces."""
        source = self._source(monkeypatch)
        assert '"content"' in source
        assert '"isError"' in source

    def test_the_body_refuses_rather_than_returning_something_wrong(self, monkeypatch):
        source = self._source(monkeypatch)
        assert "raise RuntimeError(" in source
        assert "this MCP tool requires a worker with registered tool support" in source

    def test_the_declaration_names_what_was_resolved(self, monkeypatch):
        source = self._source(monkeypatch)
        assert "__cmpnd_mcp_tools__ = [" in source
        assert "'tool': 'web_search_exa'" in source
        assert f"'server': {_EXA_SERVER!r}" in source
        assert f"'schema_hash': {'c' * 64!r}" in source
        assert "'input_schema'" not in source
        assert "'parameters': ['query', 'numResults']" in source

    def test_the_declared_parameters_are_the_defs_own_in_order(self, monkeypatch):
        """The worker binds a positionally-called stub against this list, so a drift
        between the `def` and the declaration is a call bound to the wrong arguments."""
        source = self._source(monkeypatch)
        namespace: dict[str, Any] = {}
        exec(compile(source, "<generated>", "exec"), namespace)  # noqa: S102
        import inspect

        declared = namespace["__cmpnd_mcp_tools__"][0]
        stub = namespace[declared["tool"]]
        assert list(inspect.signature(stub).parameters) == declared["parameters"]
        assert "input_schema" not in declared

    def test_the_zip_manifest_carries_the_same_pinned_declaration(self, monkeypatch):
        tools = _exa_tools(monkeypatch)
        archive_bytes = generate_source_zip(
            _react_with(tools[0]),
            mcp_tools={(_EXA_SERVER, "web_search_exa"): _EXA_SEARCH},
        )
        with zipfile.ZipFile(io.BytesIO(archive_bytes)) as archive:
            manifest = json.loads(archive.read("manifest.json"))
            namespace: dict[str, Any] = {}
            exec(compile(archive.read("program_source.py"), "<generated>", "exec"), namespace)  # noqa: S102

        assert manifest["tools"] == namespace["__cmpnd_mcp_tools__"]

    def test_the_zip_preserves_an_alias_while_the_declaration_keeps_the_route(self, monkeypatch):
        tool = _exa_tools(monkeypatch)[0]
        tool.name = "fetch_pages"
        archive_bytes = generate_source_zip(
            _react_with(tool),
            mcp_tools={(_EXA_SERVER, "web_search_exa"): _EXA_SEARCH},
        )
        with zipfile.ZipFile(io.BytesIO(archive_bytes)) as archive:
            manifest = json.loads(archive.read("manifest.json"))
            namespace: dict[str, Any] = {}
            exec(compile(archive.read("program_source.py"), "<generated>", "exec"), namespace)  # noqa: S102

        rebuilt = namespace["module"]
        assert _authored_tool_names(rebuilt) == {"fetch_pages"}
        assert rebuilt.tools["fetch_pages"].func.__name__ == "web_search_exa"
        assert manifest["tools"] == [
            {
                "tool": "web_search_exa",
                "server": _EXA_SERVER,
                "schema_hash": "c" * 64,
                "parameters": ["query", "numResults"],
            }
        ]

    def test_two_aliases_share_one_canonical_declaration(self, monkeypatch):
        first = _exa_tools(monkeypatch)[0]
        second = _exa_tools(monkeypatch)[0]
        first.name = "fetch_pages"
        second.name = "search_pages"
        archive_bytes = generate_source_zip(
            dspy.ReAct("question -> answer", tools=[first, second]),
            mcp_tools={(_EXA_SERVER, "web_search_exa"): _EXA_SEARCH},
        )
        with zipfile.ZipFile(io.BytesIO(archive_bytes)) as archive:
            manifest = json.loads(archive.read("manifest.json"))
            namespace: dict[str, Any] = {}
            exec(compile(archive.read("program_source.py"), "<generated>", "exec"), namespace)  # noqa: S102

        rebuilt = namespace["module"]
        assert _authored_tool_names(rebuilt) == {"fetch_pages", "search_pages"}
        assert {rebuilt.tools[name].func.__name__ for name in ("fetch_pages", "search_pages")} == {"web_search_exa"}
        assert len(manifest["tools"]) == 1
        assert manifest["tools"][0]["tool"] == "web_search_exa"
        assert "input_schema" not in manifest["tools"][0]

    def test_the_generated_source_names_the_stub_in_the_tools_kwarg(self, monkeypatch):
        source = self._source(monkeypatch)
        assert "tools=[web_search_exa]" in source

    def test_the_source_is_valid_python(self, monkeypatch):
        compile(self._source(monkeypatch), "<generated>", "exec")

    def test_the_body_actually_raises_when_reached(self, monkeypatch):
        """Reaching the body means no tool token was dispatched for the call. Silence
        there would be a program answering the model with None."""
        source = self._source(monkeypatch)
        namespace: dict[str, Any] = {}
        exec(compile(source, "<generated>", "exec"), namespace)  # noqa: S102
        with pytest.raises(RuntimeError):
            namespace["web_search_exa"](query="anything")

    def test_an_rlm_program_carries_its_mcp_tools_too(self, monkeypatch):
        source = self._source(monkeypatch, module_factory=lambda tool: dspy.RLM("question -> answer", tools=[tool]))
        assert "def web_search_exa(" in source
        assert "tools=[web_search_exa]" in source
        assert "__cmpnd_mcp_tools__" in source

    def test_no_declaration_at_all_when_the_program_has_no_mcp_tools(self):
        source = generate_program_source(_react_with(dspy.Tool(_add_at_module_scope)))
        assert "__cmpnd_mcp_tools__" not in source

    @pytest.mark.parametrize("binding", ["closure", "global", "list", "global_list", "equivalent"])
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
        source = generate_program_source(cls(), mcp_tools={(_EXA_SERVER, "web_search_exa"): _EXA_SEARCH})
        tree = ast.parse(source)
        # The kernel consumes these state markers before executing composed source.
        tree.body = [node for node in tree.body if not isinstance(node, ast.Expr)]
        namespace: dict[str, Any] = {}
        exec(compile(tree, "<generated>", "exec"), namespace)  # noqa: S102
        rebuilt = namespace[cls.__name__]()
        tool = rebuilt.react.tools["web_search_exa"]
        assert rebuilt.react.max_iters == 1
        assert list(tool.args) == ["query", "numResults"]
        with pytest.raises(RuntimeError, match="registered tool support"):
            tool(query="wasmtime")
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
            generate_program_source(module, mcp_tools={(_EXA_SERVER, "web_search_exa"): _EXA_SEARCH})


class TestWhatDspyRecoversFromTheStub:
    """The reason the signature is synthesized at all, asserted through DSPy itself.

    `dspy.RLM` builds each callable stub and each prompt entry from
    `inspect.signature(tool.func)`. DSPy's own MCP conversion gives its closure a bare
    `(*args, **kwargs)`, so a bundle that carried that closure's shape would deploy a
    tool the model cannot call. These assertions are on DSPy's derived view of the stub,
    not on our source, because DSPy's view is what reaches the model.
    """

    def _rebuilt(self, monkeypatch: pytest.MonkeyPatch) -> Any:
        tools = _exa_tools(monkeypatch)
        source = generate_program_source(
            dspy.RLM("question -> answer", tools=[tools[0]]),
            mcp_tools={(_EXA_SERVER, "web_search_exa"): _EXA_SEARCH},
        )
        namespace: dict[str, Any] = {}
        exec(compile(source, "<generated>", "exec"), namespace)  # noqa: S102
        return namespace["module"]

    def test_dspy_recovers_the_arguments_and_which_are_required(self, monkeypatch):
        tool = self._rebuilt(monkeypatch).tools["web_search_exa"]
        assert list(tool.args) == ["query", "numResults"]
        assert tool.args["query"] == {"type": "string"}
        assert tool.args["numResults"]["default"] is None

    def test_dspy_recovers_the_description_the_server_gave(self, monkeypatch):
        tool = self._rebuilt(monkeypatch).tools["web_search_exa"]
        assert tool.desc.startswith("Search the web and get contents from the results.")

    def test_the_prompt_entry_names_the_parameters_rather_than_star_args(self, monkeypatch):
        """The regression this whole path exists to prevent: `(*args, **kwargs)` in the
        prompt is a tool the model has no way to call correctly."""
        module = self._rebuilt(monkeypatch)
        docs = module._format_tool_docs(module._user_tools)
        assert "web_search_exa(query:" in docs
        assert "*args" not in docs


class TestAReferenceNothingResolved:
    def test_the_refusal_names_the_tool_the_server_and_the_path_that_resolves_it(self, monkeypatch):
        """`generate_program_source` never dials anything; `cmpnd.Client.deploy_program` resolves the
        references and hands them in. Packaging one unresolved would emit a stub whose
        signature nothing downstream agreed to."""
        tools = _exa_tools(monkeypatch)
        with pytest.raises(ValueError) as excinfo:
            generate_program_source(_react_with(tools[0]))
        message = str(excinfo.value)
        assert "web_search_exa" in message
        assert _EXA_SERVER in message
        assert "cmpnd.Client.deploy_program" in message
        assert "notarealkey" not in message


class TestBareFromMcpTool:
    def test_the_refusal_names_the_constructor_and_shows_the_one_line_change(self):
        module = _react_with(dspy.Tool.from_mcp_tool(_FakeSession(), _FakeMcpTool()))
        with pytest.raises(ValueError) as excinfo:
            generate_program_source(module)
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
            generate_program_source(module)


class TestPlainToolsAreUnaffected:
    def test_a_source_tool_still_packages(self):
        # Module-level, because that is what source extraction can reach; the point
        # here is only that the MCP check did not fire on an ordinary tool.
        module = _react_with(dspy.Tool(_add_at_module_scope))
        source = generate_program_source(module)
        assert "_add_at_module_scope" in source

    def test_a_source_tool_and_an_mcp_tool_ride_together(self, monkeypatch):
        """A second kind of tool beside packaged source, not a replacement."""
        tools = _exa_tools(monkeypatch)
        module = dspy.ReAct("question -> answer", tools=[tools[0], dspy.Tool(_add_at_module_scope)])
        source = generate_program_source(module, mcp_tools={(_EXA_SERVER, "web_search_exa"): _EXA_SEARCH})
        assert "def web_search_exa(" in source
        assert "return x + y" in source, "the local tool's body is still extracted as source"
        assert "'tool': 'web_search_exa'" in source
        assert "'_add_at_module_scope'" not in source, "a source tool is not an MCP declaration"

    def test_user_tool_in_the_platform_namespace_is_refused(self):
        module = dspy.ReAct(
            "question -> answer",
            tools=[dspy.Tool(_add_at_module_scope, name="cmpnd_inspect_tool_schema")],
        )
        with pytest.raises(ValueError, match="cmpnd_inspect_tool_schema.*rename"):
            generate_program_source(module)

    def test_user_cannot_claim_platform_provenance_with_a_boolean_attribute(self):
        tool = dspy.Tool(_add_at_module_scope, name="ordinary_tool")
        tool._cmpnd_runtime_tool = True
        module = _react_with(tool)
        del module.tools[tool.name]
        module.tools["cmpnd_inspect_tool_schema"] = tool

        with pytest.raises(ValueError, match="cmpnd_inspect_tool_schema.*rename"):
            generate_program_source(module)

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
