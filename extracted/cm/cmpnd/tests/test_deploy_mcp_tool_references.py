"""A program built with `cmpnd.mcp_tools` deploys, and the registry is what makes it one.

The SDK holds a tool's RAW schema, from the live session it listed the server on. The
PINNED reduced schema lives in the org's tool-server registry, and that is the document
every call downstream is validated against. So a deploy resolves the program's
references against the registry before it uploads anything, and the import check reads
the registry again for the bundle's own `cmpnd.mcp_tools(url)` call: it pins the same
document the platform will enforce, and it turns what would have been a runtime failure
(a deployed program whose tool nobody agreed to) into a refusal at the terminal the user
is sitting at.

Two refusals live here for the two ways that resolution comes up empty. serve refuses
both authoritatively as well; these are the earlier and friendlier ones, and they must
not say anything serve would contradict.
"""

from __future__ import annotations

import json
import threading
from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import dataclass
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any
from unittest import mock

import pytest

from tests._fake_clock import FakeClock

dspy = pytest.importorskip("dspy")

import cmpnd  # noqa: E402
from cmpnd import deployment, mcp_servers  # noqa: E402

_SERVER = "https://mcp.exa.ai/mcp"
_SCHEMA_HASH = "a1" * 32

#: What the registry answers for Exa's `web_search_exa`: the reduced document, `type`
#: always an array, `numResults` declared `number` and not `integer` — which is what the
#: real server says and why the synthesized annotation is `float`.
_PINNED_SCHEMA = {
    "type": ["object"],
    "properties": {
        "numResults": {"type": ["number"]},
        "query": {"type": ["string"]},
    },
    "required": ["query"],
}


@pytest.fixture(autouse=True)
def _configure_sdk():
    cmpnd.configuration._configure("ct_test_key", "http://127.0.0.1:9", None, "p_0123456789Ab")
    yield
    cmpnd.configuration._config = None


class _FakeSession:
    async def call_tool(self, name: str, arguments: dict[str, Any]) -> Any:
        return {}


class _ServerTool:
    name = "web_search_exa"
    description = "Search the web and get contents from the results."
    inputSchema = {  # noqa: N815 — the MCP wire name, not ours
        "type": "object",
        "properties": {"query": {"type": "string"}, "numResults": {"type": "number"}},
        "required": ["query"],
    }


@pytest.fixture
def exa_tool(monkeypatch):
    """One tool as `cmpnd.mcp_tools` returns it, with the network stood in for."""
    monkeypatch.setattr(mcp_servers, "_connect", lambda url, headers, timeout_s: (_FakeSession(), [_ServerTool()]))
    return mcp_servers.mcp_tools(_SERVER, auth=mcp_servers.Bearer("notarealkey"))[0]


@dataclass
class _Request:
    method: str
    path: str
    headers: dict[str, str]
    content: bytes


class _Platform:
    """A scripted platform on a loopback port, routed by path.

    A real server rather than an httpx mock, because the import check that reads the
    registry runs in a child process. A deploy with MCP tools makes two kinds of GET,
    the registry reads and the readiness polls, and the path tells them apart.
    """

    def __init__(self, *, servers=None, tools=None, server_status=200):
        self.servers = (
            servers
            if servers is not None
            else [{"id": "ts_1", "url": _SERVER, "name": "exa", "credential_name": "exa-prod"}]
        )
        self.tools = (
            tools
            if tools is not None
            else [
                {
                    "name": "web_search_exa",
                    "description": "Search the web and get contents from the results.",
                    "schema_hash": _SCHEMA_HASH,
                    "input_schema": _PINNED_SCHEMA,
                    "allow_listed": True,
                }
            ]
        )
        self.server_status = server_status
        self.requests: list[_Request] = []
        self.endpoint = ""

    def sent(self, method: str) -> list[_Request]:
        return [r for r in self.requests if r.method == method]

    def create_body(self) -> dict[str, Any]:
        return json.loads(self.sent("POST")[0].content)

    def answer(self, method: str, path: str) -> tuple[int, Any]:
        if path == "/api/v1/platform/addresses":
            return 200, {"app": self.endpoint, "api": self.endpoint, "ingest": self.endpoint}
        if path == "/api/v1/org/tool-servers":
            return 200, {"tool_servers": self.servers, "total": len(self.servers)}
        if path.startswith("/api/v1/org/tool-servers/"):
            if self.server_status != 200:
                return self.server_status, {"error": "no"}
            return 200, {"server": self.servers[0], "tools": self.tools}
        if method == "POST":
            return 201, {
                "deployment_id": "dep-123",
                "deploy_program_id": "prog-456",
                "upload_url": f"{self.endpoint}/upload",
                "upload_method": "PUT",
                "source_format": "authored",
            }
        if method == "PUT":
            return 200, {}
        return 200, {"deployment_id": "dep-123", "status": "ready"}


@contextmanager
def _running(platform: _Platform):
    class Handler(BaseHTTPRequestHandler):
        def _serve(self) -> None:
            length = int(self.headers.get("Content-Length") or 0)
            content = self.rfile.read(length) if length else b""
            platform.requests.append(_Request(self.command, self.path, dict(self.headers.items()), content))
            status, answer = platform.answer(self.command, self.path)
            payload = json.dumps(answer).encode()
            self.send_response(status)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(payload)))
            self.end_headers()
            self.wfile.write(payload)

        do_GET = do_POST = do_PUT = _serve

        def log_message(self, format: str, *args: Any) -> None:
            return

    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    platform.endpoint = f"http://127.0.0.1:{server.server_address[1]}"
    # A short poll, because `shutdown` waits up to one poll interval and every test
    # here stops a server.
    thread = threading.Thread(target=server.serve_forever, kwargs={"poll_interval": 0.01}, daemon=True)
    thread.start()
    try:
        with mock.patch.object(deployment, "time", FakeClock()):
            yield
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=5)


def _deploy(platform: _Platform, module):
    """Deploy ``module``, as ``cmpnd.Client.deploy_program`` deploys a program's module."""
    with _running(platform):
        cmpnd.configuration._configure("ct_test_key", platform.endpoint, None, "p_0123456789Ab")
        config = cmpnd.configuration.require_config()
        return deployment.deploy_module_under(module, None, 300, None, config.program_id, config)


def _registry_paths(platform: _Platform) -> set[str]:
    return {r.path for r in platform.sent("GET") if "tool-servers" in r.path}


@dataclass
class _Deployed:
    platform: _Platform
    result: Any


@pytest.fixture(scope="class")
def rlm_deployed() -> Iterator[_Deployed]:
    """One deploy of an RLM with an MCP tool, which every test in the class reads.

    A deploy with MCP tools runs the import check each time, because the check reads the
    registry, so the class shares one rather than paying a child process per assertion.
    """
    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(mcp_servers, "_connect", lambda url, headers, timeout_s: (_FakeSession(), [_ServerTool()]))
        tool = mcp_servers.mcp_tools(_SERVER, auth=mcp_servers.Bearer("notarealkey"))[0]
        platform = _Platform()
        result = _deploy(platform, dspy.RLM("question -> answer", tools=[tool]))
    cmpnd.configuration._config = None
    yield _Deployed(platform, result)


@pytest.fixture(scope="class")
def predict_deployed() -> Iterator[_Platform]:
    """One deploy of a program with no MCP tools, which both tests that read it share."""
    platform = _Platform()
    _deploy(platform, dspy.Predict("question -> answer"))
    cmpnd.configuration._config = None
    yield platform


class TestTheRoundTripToTheRegistry:
    def test_authored_program_pins_only_declared_route_tools(self):
        from cmpnd import authored

        platform = _Platform()
        platform.tools.append({**platform.tools[0], "name": "other"})
        with _running(platform):
            prepared = authored.prepare_stdin(
                f"""
import cmpnd
import dspy
from cmpnd.preview import Route

search, other = cmpnd.mcp_tools({_SERVER!r})

def lookup(question: str):
    return search(query=question)

program = cmpnd.Program("research", module=dspy.Predict("question -> answer"),
                        lm=dspy.LM("openai/gpt-5-mini"), routes=[Route.post("/lookup", lookup)],
                        tools=[search])
""",
                api_key="ct_test_key",
                endpoint=platform.endpoint,
            )
        assert [ref["tool"] for ref in prepared.facts.tool_references] == ["web_search_exa"]

    def test_python_deploy_pins_route_and_module_tools_together(self):
        import io
        import zipfile

        platform = _Platform()
        platform.tools.append({**platform.tools[0], "name": "lookup"})
        with _running(platform):
            cmpnd.configuration._configure("ct_test_key", platform.endpoint, None, "p_0123456789Ab")
            config = cmpnd.configuration.require_config()
            search, lookup = cmpnd.mcp_tools(_SERVER)

            def answer(question: str):
                return lookup(query=question)

            tools = [lookup]
            program = cmpnd.Program(
                "research",
                module=dspy.ReAct("question -> answer", tools=[search]),
                lm=dspy.LM("openai/gpt-5-mini"),
                routes=[cmpnd.preview.Route.post("/answer", answer)],
                tools=tools,
            )
            tools.clear()
            deployment.deploy_program_under(program, config.program_id, config)

        with zipfile.ZipFile(io.BytesIO(platform.sent("PUT")[0].content)) as archive:
            manifest = json.loads(archive.read("manifest.json"))
            source = archive.read("program.py")
        namespace = {}
        with mock.patch.object(cmpnd, "mcp_tools", autospec=True, return_value=[search, lookup]):
            exec(source, namespace)
        assert namespace["lookup"] is lookup
        assert sorted(tool["name"] for tool in manifest["tools"]) == ["lookup", "web_search_exa"]
        assert sorted(ref["tool"] for ref in platform.create_body()["tool_references"]) == ["lookup", "web_search_exa"]

    def test_program_tools_refuse_non_mcp_dependencies(self):
        program = cmpnd.Program(
            "research",
            module=dspy.Predict("question -> answer"),
            lm=dspy.LM("openai/gpt-5-mini"),
            tools=[dspy.Tool(look_up_the_weather)],
        )
        with pytest.raises(ValueError, match="cmpnd.mcp_tool"):
            deployment._mcp_tool_references(program)

    def test_authored_helper_pins_a_direct_tool(self):
        from cmpnd import authored

        platform = _Platform()
        with _running(platform):
            prepared = authored.prepare_stdin(
                f"""
import cmpnd
import dspy

search = cmpnd.mcp_tool({_SERVER!r}, "web_search_exa", result_mode="structured")

def lookup(question):
    return search(query=question)

class Research(dspy.Module):
    def forward(self, question):
        return dspy.Prediction(answer=lookup(question))

program = Research()
""",
                api_key="ct_test_key",
                endpoint=platform.endpoint,
            )
        assert [ref["tool"] for ref in prepared.facts.tool_references] == ["web_search_exa"]
        assert prepared.facts.tool_declarations[0]["schema_hash"] == _SCHEMA_HASH

    def test_direct_call_pins_the_tool_and_preserves_the_mode(self, monkeypatch):
        import inspect

        monkeypatch.setattr(mcp_servers, "_connect", lambda url, headers, timeout_s: (_FakeSession(), [_ServerTool()]))
        if "result_mode" not in inspect.signature(dspy.Tool.from_mcp_tool).parameters:
            with pytest.raises(ValueError, match="3.3.1"):
                cmpnd.mcp_tool(_SERVER, "web_search_exa", auth=cmpnd.Bearer("notarealkey"), result_mode="structured")
            return
        search = cmpnd.mcp_tool(_SERVER, "web_search_exa", auth=cmpnd.Bearer("notarealkey"), result_mode="structured")

        class Research(dspy.Module):
            def forward(self, question):
                return dspy.Prediction(answer=search(query=question))

        platform = _Platform()
        assert str(_deploy(platform, Research())) == "dep-123"
        assert [ref["tool"] for ref in platform.create_body()["tool_references"]] == ["web_search_exa"]
        assert "result_mode='structured'" in deployment.packaging.generate_program_files(Research()).program

    def test_an_rlm_with_an_mcp_tool_deploys(self, rlm_deployed):
        assert str(rlm_deployed.result) == "dep-123"

    def test_it_reads_the_listing_and_the_one_server_it_needs(self, rlm_deployed):
        assert _registry_paths(rlm_deployed.platform) == {
            "/api/v1/org/tool-servers",
            "/api/v1/org/tool-servers/ts_1",
        }

    def test_the_registry_reads_carry_the_api_key(self, rlm_deployed):
        registry = [r for r in rlm_deployed.platform.sent("GET") if "tool-servers" in r.path]
        assert registry
        assert all(r.headers["X-API-Key"] == "ct_test_key" for r in registry)

    def test_the_create_body_declares_each_reference(self, rlm_deployed):
        assert rlm_deployed.platform.create_body()["tool_references"] == [
            {
                "server_url": _SERVER,
                "tool": "web_search_exa",
                "schema_hash": _SCHEMA_HASH,
                "parameters": ["query", "numResults"],
            }
        ]

    def test_the_bundle_states_the_server_and_selects_the_tool_by_name(self, rlm_deployed):
        """The worker reads the tool's declaration from the manifest, and the program
        builds the tool from the same `cmpnd.mcp_tools(url)` call the notebook made."""
        import io
        import zipfile

        platform = rlm_deployed.platform
        with zipfile.ZipFile(io.BytesIO(platform.sent("PUT")[0].content)) as archive:
            manifest = json.loads(archive.read("manifest.json"))
            program = archive.read("program.py").decode()
            entrypoint = archive.read("entrypoint.py").decode()
        assert f"cmpnd.mcp_tools({_SERVER!r})" in program
        assert "notarealkey" not in program
        assert "_tools_at_mcp_exa_ai['web_search_exa']" in entrypoint
        sent = platform.create_body()["tool_references"][0]
        assert manifest["tools"][0]["parameters"] == sent["parameters"]
        assert manifest["tools"][0]["schema_hash"] == sent["schema_hash"]

    def test_the_field_is_absent_when_the_program_has_no_mcp_tools(self, predict_deployed):
        assert "tool_references" not in predict_deployed.create_body()

    def test_no_registry_read_at_all_when_the_program_has_no_mcp_tools(self, predict_deployed):
        """A deploy that needs nothing from the registry asks it nothing — the round trip
        costs a request and exists to pin a document, not to be a handshake."""
        assert _registry_paths(predict_deployed) == set()


class TestWhenTheRegistryCannotResolveIt:
    def test_a_missing_pinned_schema_refuses_before_upload(self, exa_tool):
        platform = _Platform(tools=[{"name": "web_search_exa", "schema_hash": _SCHEMA_HASH}])
        with pytest.raises(ValueError, match="pinned schema"):
            _deploy(platform, dspy.ReAct("question -> answer", tools=[exa_tool]))
        assert platform.sent("POST") == []
        assert platform.sent("PUT") == []

    def test_an_unregistered_server_is_refused_by_name_with_the_command_to_fix_it(self, exa_tool):
        platform = _Platform(servers=[])
        with pytest.raises(ValueError) as excinfo:
            _deploy(platform, dspy.RLM("question -> answer", tools=[exa_tool]))
        message = str(excinfo.value)
        assert _SERVER in message
        assert "web_search_exa" in message
        assert "cmpnd tool-servers create" in message
        assert "notarealkey" not in message

    def test_nothing_is_uploaded_when_a_reference_does_not_resolve(self, exa_tool):
        """The refusal comes before the deployment row exists, which is the point of
        resolving at deploy time rather than at dispatch."""
        platform = _Platform(servers=[])
        with pytest.raises(ValueError):
            _deploy(platform, dspy.RLM("question -> answer", tools=[exa_tool]))
        assert platform.sent("POST") == []
        assert platform.sent("PUT") == []

    def test_a_tool_the_registry_does_not_list_is_refused_by_name(self, exa_tool):
        platform = _Platform(tools=[{"name": "web_fetch_exa", "schema_hash": "b" * 64, "input_schema": {}}])
        with pytest.raises(ValueError) as excinfo:
            _deploy(platform, dspy.RLM("question -> answer", tools=[exa_tool]))
        message = str(excinfo.value)
        assert "web_search_exa" in message
        assert _SERVER in message
        assert "ts_1" in message, "the message should name the server id the fix commands take"
        assert "cmpnd tool-servers refresh" in message

    def test_a_trailing_slash_is_not_a_different_server(self, monkeypatch):
        """A registry row and a program's URL can differ by the slash a person typed."""
        monkeypatch.setattr(mcp_servers, "_connect", lambda url, headers, timeout_s: (_FakeSession(), [_ServerTool()]))
        tool = mcp_servers.mcp_tools(_SERVER + "/", auth=mcp_servers.Bearer("notarealkey"))[0]
        platform = _Platform()
        assert str(_deploy(platform, dspy.RLM("question -> answer", tools=[tool]))) == "dep-123"

    def test_an_explicit_credential_name_must_match_the_registered_binding(self, monkeypatch):
        monkeypatch.setattr(mcp_servers, "_connect", lambda url, headers, timeout_s: (_FakeSession(), [_ServerTool()]))
        tool = mcp_servers.mcp_tools(
            _SERVER,
            auth=mcp_servers.Bearer("notarealkey"),
            credential_name="exa-staging",
        )[0]
        platform = _Platform()

        with pytest.raises(ValueError, match=r"exa-staging.*exa-prod"):
            _deploy(platform, dspy.RLM("question -> answer", tools=[tool]))

        assert platform.sent("POST") == []


def look_up_the_weather(city: str) -> str:
    """An ordinary Python tool: source the packager extracts, running in the sandbox."""
    return f"sunny in {city}"


class TestReActTools:
    def test_a_react_program_that_declares_an_mcp_tool_deploys(self, exa_tool):
        platform = _Platform()
        assert str(_deploy(platform, dspy.ReAct("question -> answer", tools=[exa_tool]))) == "dep-123"

    def test_composed_react_discovers_registered_tools(self, exa_tool):
        from cmpnd.deployment import _mcp_tool_references

        class Research(dspy.Module):
            def __init__(self):
                self.solve = dspy.ReAct("question -> answer", tools=[exa_tool])

        references = _mcp_tool_references(Research())
        assert [reference.tool_name for reference in references] == ["web_search_exa"]

    def test_composed_react_refuses_a_local_tool_shadowing_a_registered_name(self, exa_tool):
        from cmpnd.deployment import _mcp_tool_references

        class Research(dspy.Module):
            def __init__(self):
                self.remote = dspy.ReAct("question -> answer", tools=[exa_tool])
                self.local = dspy.ReAct(
                    "question -> answer", tools=[dspy.Tool(look_up_the_weather, name="web_search_exa")]
                )

        with pytest.raises(ValueError, match="web_search_exa.*different tools"):
            _mcp_tool_references(Research())

    def test_composed_react_refuses_the_same_name_from_different_servers(self, exa_tool):
        import copy

        from cmpnd.deployment import _mcp_tool_references

        other = copy.copy(exa_tool)
        setattr(
            other,
            mcp_servers.MCP_REFERENCE_ATTR,
            mcp_servers.McpToolReference("https://other.example/mcp", "web_search_exa"),
        )

        class Research(dspy.Module):
            def __init__(self):
                self.solvers = [
                    dspy.ReAct("question -> answer", tools=[exa_tool]),
                    dspy.ReAct("question -> answer", tools=[other]),
                ]

        with pytest.raises(ValueError, match="web_search_exa.*different tools"):
            _mcp_tool_references(Research())

    def test_a_react_program_with_ordinary_python_tools_still_deploys(self):
        """The non-goal, pinned. Source tools run in the sandbox on every module, so this
        refusal must be invisible to every program that does not name an MCP server."""
        platform = _Platform()
        module = dspy.ReAct("question -> answer", tools=[look_up_the_weather])
        assert str(_deploy(platform, module)) == "dep-123"
        assert _registry_paths(platform) == set()
