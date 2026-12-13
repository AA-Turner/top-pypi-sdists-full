"""Tests for `cmpnd.mcp_tools` — the constructor that makes an MCP tool deployable.

Three properties carry the whole surface, and each of them is a refusal or an
absence rather than a feature, so each needs a test that fails loudly when it
regresses:

* the server URL, the credential's name and its placement are RECORDED on every
  tool returned, because a deploy cannot recover them from the closure DSPy's
  own conversion builds;
* a URL carrying its own query string is REFUSED, because a tool server's
  identity is its credential-free URL;
* no environment variable but the one named after the server's stated credential is
  read (`tests/test_mcp_credentials.py` covers that one), so a key reaches a server
  no file or registry describes only because the caller passed it in.
"""

from __future__ import annotations

import asyncio
import sys
import time
from typing import Any

import httpx
import pytest

dspy = pytest.importorskip("dspy")

import cmpnd  # noqa: E402
from cmpnd import configuration, mcp_servers  # noqa: E402


class _FakeMcpTool:
    """The shape `dspy.Tool.from_mcp_tool` reads off an `mcp.types.Tool`."""

    def __init__(self, name: str, description: str, schema: dict[str, Any]) -> None:
        self.name = name
        self.description = description
        self.inputSchema = schema  # noqa: N815 — the MCP wire name, not ours


_SEARCH = _FakeMcpTool(
    "web_search",
    "Search the web for a query.",
    {"type": "object", "properties": {"q": {"type": "string", "description": "the query"}}, "required": ["q"]},
)


class _FakeSession:
    """Stands in for `mcp.ClientSession`; only `call_tool` is ever reached."""

    def __init__(self) -> None:
        self.calls: list[tuple[str, dict[str, Any]]] = []

    async def call_tool(self, name: str, arguments: dict[str, Any]) -> Any:
        self.calls.append((name, arguments))
        return {"echoed": arguments}


class _Recorder:
    """Captures what the constructor would have dialled, in place of a network."""

    def __init__(self, tools: list[_FakeMcpTool] | None = None) -> None:
        self.url: str | None = None
        self.headers: dict[str, str] = {}
        self.session = _FakeSession()
        self._tools = tools if tools is not None else [_SEARCH]

    def __call__(self, url: str, headers: dict[str, str], timeout_s: float) -> tuple[Any, list[Any]]:
        self.url = url
        self.headers = dict(headers)
        return self.session, list(self._tools)


@pytest.fixture
def dialled(monkeypatch: pytest.MonkeyPatch) -> _Recorder:
    recorder = _Recorder()
    monkeypatch.setattr(mcp_servers, "_connect", recorder)
    return recorder


def test_named_tool_requires_exactly_one_match(dialled):
    url = "https://mcp.example.test/mcp"
    with pytest.raises(ValueError, match="missing"):
        cmpnd.mcp_tool(url, "missing")
    dialled._tools.append(_SEARCH)
    with pytest.raises(ValueError, match="ambiguous.*web_search"):
        cmpnd.mcp_tool(url, "web_search")
    with pytest.raises(ValueError, match="result mode"):
        cmpnd.mcp_tools(url, result_mode="json")


@pytest.mark.parametrize(
    "fields, expected", [({}, "fallback"), ({"structuredContent": {}}, {}), ({"structuredContent": {"n": 3}}, {"n": 3})]
)
def test_one_tool_direct_async_and_in_rlm(dialled, fields, expected):
    types = pytest.importorskip("mcp.types")
    url = "https://mcp.example.test/mcp"
    result = types.CallToolResult.model_validate({"content": [{"type": "text", "text": "fallback"}], **fields})

    async def call(name, arguments):
        assert (name, arguments) == ("web_search", {"q": "sky"})
        return result

    dialled.session.call_tool = call
    with dspy.context(allow_tool_async_sync_conversion=False):
        tool = cmpnd.mcp_tool(url, "web_search", result_mode="structured")
        assert isinstance(tool, dspy.Tool)
        assert tool(q="sky") == expected
        assert asyncio.run(tool.acall(q="sky")) == expected
        rlm = dspy.RLM("question -> answer", tools=[tool])
        invoke = rlm._make_interpreter_tool(rlm.tools["web_search"])
        answer = invoke(q="sky")
        assert (asyncio.run(answer) if asyncio.iscoroutine(answer) else answer) == expected
        assert cmpnd.mcp_tool(url, "web_search")(q="sky") == "fallback"
        assert not dspy.settings.allow_tool_async_sync_conversion
        result.isError = True
        with pytest.raises(RuntimeError, match="fallback"):
            tool(q="sky")


class TestUrlRefusal:
    """A tool server's identity is its credential-free URL, so a URL with a query is refused."""

    def test_a_credential_shaped_query_parameter_is_refused_without_echoing_it(self, dialled):
        with pytest.raises(ValueError) as excinfo:
            mcp_servers.mcp_tools("https://mcp.exa.ai/mcp?exaApiKey=notarealkey")
        message = str(excinfo.value)
        assert "notarealkey" not in message, "the refusal echoed the secret it exists to keep out"
        assert "QueryParam" in message, "the refusal does not name the explicit form to use instead"
        assert "exaApiKey" in message, "the refusal should name the parameter so the fix is mechanical"
        assert dialled.url is None, "the constructor dialled the server before refusing"

    def test_any_query_string_is_refused_not_only_a_credential_shaped_one(self, dialled):
        """`?locale=en` and `?exaApiKey=…` are refused alike, and that is the point.

        Deduplication is keyed on the server's URL. If some query strings survived into
        the stored identity, "same server, different key" would be indistinguishable from
        "different server", and the org's named credentials and allow-list both hang off
        that distinction.
        """
        with pytest.raises(ValueError) as excinfo:
            mcp_servers.mcp_tools("https://mcp.example.test/mcp?locale=en")
        assert "locale" in str(excinfo.value)

    def test_the_refusal_shows_the_credential_free_url_to_retype(self):
        with pytest.raises(ValueError) as excinfo:
            mcp_servers.mcp_tools("https://mcp.exa.ai/mcp?exaApiKey=notarealkey")
        assert "https://mcp.exa.ai/mcp" in str(excinfo.value)

    def test_a_credential_in_the_authority_is_refused_without_echoing_it(self, dialled):
        with pytest.raises(ValueError) as excinfo:
            mcp_servers.mcp_tools("https://someone:notarealkey@mcp.example.test/mcp")
        message = str(excinfo.value)
        assert "notarealkey" not in message
        assert "Bearer" in message

    def test_a_transport_credentialed_egress_cannot_dial_is_refused(self, dialled):
        with pytest.raises(ValueError) as excinfo:
            mcp_servers.mcp_tools("stdio:///usr/local/bin/my-server")
        assert "https" in str(excinfo.value)


class TestNothingIsHarvestedFromTheEnvironment:
    """For a server no file or registry describes, a key reaches it because the caller
    passed it, or it does not reach it."""

    _PLAUSIBLE = {
        "EXA_API_KEY": "env-exa",
        "MCP_API_KEY": "env-mcp",
        "MCP_SERVER_TOKEN": "env-token",
        "OPENAI_API_KEY": "env-openai",
        "CMPND_API_KEY": "env-cmpnd",
    }

    def test_no_environment_variable_reaches_the_server(self, dialled, monkeypatch):
        for name, value in self._PLAUSIBLE.items():
            monkeypatch.setenv(name, value)
        mcp_servers.mcp_tools("https://mcp.exa.ai/mcp")
        dialled_text = f"{dialled.url}{sorted(dialled.headers.items())}"
        for value in self._PLAUSIBLE.values():
            assert value not in dialled_text, f"{value} was harvested out of the environment"
        assert dialled.headers == {}

    def test_no_environment_variable_reaches_the_recorded_metadata(self, dialled, monkeypatch):
        for name, value in self._PLAUSIBLE.items():
            monkeypatch.setenv(name, value)
        tools = mcp_servers.mcp_tools("https://mcp.exa.ai/mcp")
        recorded = repr(mcp_servers.mcp_tool_reference(tools[0]))
        for value in self._PLAUSIBLE.values():
            assert value not in recorded


class TestAuthPlacements:
    def test_bearer_goes_out_as_an_authorization_header(self, dialled):
        mcp_servers.mcp_tools("https://mcp.example.test/mcp", auth=mcp_servers.Bearer("t0ken"))
        assert dialled.headers["Authorization"] == "Bearer t0ken"

    def test_query_param_is_composed_into_the_local_url_only(self, dialled):
        mcp_servers.mcp_tools("https://mcp.exa.ai/mcp", auth=mcp_servers.QueryParam("exaApiKey", "k/v&x"))
        assert dialled.url is not None
        assert dialled.url.startswith("https://mcp.exa.ai/mcp?exaApiKey=")
        # Encoded, or a value carrying `&` or `/` escapes the query into the path.
        assert "k%2Fv%26x" in dialled.url
        assert dialled.headers == {}

    def test_oauth_exchanges_the_client_secret_for_a_token(self, dialled, monkeypatch):
        asked: dict[str, Any] = {}

        def _fake_exchange(auth: Any, timeout_s: float) -> str:
            asked["token_url"] = auth.token_url
            asked["client_id"] = auth.client_id
            return "access-abc"

        monkeypatch.setattr(mcp_servers, "_exchange_client_credentials", _fake_exchange)
        mcp_servers.mcp_tools(
            "https://mcp.example.test/mcp",
            auth=mcp_servers.OAuthClientCredentials(
                token_url="https://auth.example.test/token",
                client_id="cid",
                client_secret="csecret",
                scope="tools",
            ),
        )
        assert asked == {"token_url": "https://auth.example.test/token", "client_id": "cid"}
        assert dialled.headers["Authorization"] == "Bearer access-abc"


class TestRecordedMetadata:
    def test_every_tool_carries_the_server_the_credential_and_the_placement(self, dialled):
        tools = mcp_servers.mcp_tools(
            "https://mcp.exa.ai/mcp",
            auth=mcp_servers.QueryParam("exaApiKey", "notarealkey"),
            credential_name="exa-prod",
        )
        ref = mcp_servers.mcp_tool_reference(tools[0])
        assert ref is not None
        assert ref.server_url == "https://mcp.exa.ai/mcp"
        assert ref.tool_name == "web_search"
        assert ref.credential_name == "exa-prod"
        assert ref.placement == "query_param"
        assert ref.placement_fields == {"query_param_name": "exaApiKey"}

    def test_the_secret_is_not_recorded_for_any_placement(self, dialled, monkeypatch):
        monkeypatch.setattr(mcp_servers, "_exchange_client_credentials", lambda auth, timeout_s: "access-abc")
        cases = [
            (mcp_servers.Bearer("notarealkey"), "notarealkey"),
            (mcp_servers.QueryParam("exaApiKey", "notarealkey"), "notarealkey"),
            (
                mcp_servers.OAuthClientCredentials(
                    token_url="https://auth.example.test/token",
                    client_id="cid",
                    client_secret="notarealkey",
                    scope="tools",
                ),
                "notarealkey",
            ),
        ]
        for auth, secret in cases:
            tools = mcp_servers.mcp_tools("https://mcp.example.test/mcp", auth=auth)
            ref = mcp_servers.mcp_tool_reference(tools[0])
            assert ref is not None
            assert secret not in repr(ref), f"{type(auth).__name__} recorded its secret on the tool"
            # Also not the whole tool: a `dspy.Tool` is serialized into prompts.
            assert secret not in repr(tools[0])

    def test_a_server_with_no_credential_records_that_it_has_none(self, dialled):
        tools = mcp_servers.mcp_tools("https://mcp.example.test/mcp")
        ref = mcp_servers.mcp_tool_reference(tools[0])
        assert ref is not None
        assert ref.placement is None
        assert ref.credential_name is None
        assert ref.placement_fields == {}

    def test_oauth_records_its_non_secret_fields(self, dialled, monkeypatch):
        monkeypatch.setattr(mcp_servers, "_exchange_client_credentials", lambda auth, timeout_s: "access-abc")
        tools = mcp_servers.mcp_tools(
            "https://mcp.example.test/mcp",
            auth=mcp_servers.OAuthClientCredentials(
                token_url="https://auth.example.test/token",
                client_id="cid",
                client_secret="notarealkey",
                scope="tools",
            ),
        )
        ref = mcp_servers.mcp_tool_reference(tools[0])
        assert ref is not None
        assert ref.placement_fields == {
            "oauth_token_url": "https://auth.example.test/token",
            "oauth_client_id": "cid",
            "oauth_scope": "tools",
        }


def _registered(pinned: mcp_servers.PinnedTool) -> mcp_servers.McpServer:
    """A registry entry as today's routes answer it: a credential name, no placement."""
    return mcp_servers.McpServer(
        url=pinned.server_url,
        credential_name="search",
        placement=None,
        placement_fields={},
        tools=(pinned,),
        source="your organization's tool-server registry",
    )


class TestRegistryFirstDiscovery:
    def test_registry_discovery_returns_only_tools_the_org_allowed(self, monkeypatch):
        monkeypatch.setattr(configuration, "_config", None)
        configuration.configure(api_key="test-key", endpoint="https://platform.example.test")
        real_client = httpx.Client

        def platform(request: httpx.Request) -> httpx.Response:
            if request.url.path == "/api/v1/org/tool-servers":
                return httpx.Response(
                    200,
                    json={"tool_servers": [{"id": "ts_example", "url": "https://mcp.example.test/mcp"}]},
                )
            return httpx.Response(
                200,
                json={
                    "tools": [
                        {
                            "name": "allowed_search",
                            "schema_hash": "sha256:allowed",
                            "input_schema": {"type": "object"},
                            "allow_listed": True,
                        },
                        {
                            "name": "denied_fetch",
                            "schema_hash": "sha256:denied",
                            "input_schema": {"type": "object"},
                            "allow_listed": False,
                        },
                    ]
                },
            )

        monkeypatch.setattr(
            mcp_servers.httpx,
            "Client",
            lambda **kwargs: real_client(
                **kwargs,
                transport=httpx.MockTransport(platform),
            ),
        )

        registered = mcp_servers._registered_server("https://mcp.example.test/mcp", 5)

        assert isinstance(registered, mcp_servers.McpServer)
        assert [tool.tool_name for tool in registered.tools] == ["allowed_search"]

    def test_configured_sdk_uses_pinned_registry_tools_without_dialling(self, dialled, monkeypatch):
        monkeypatch.setattr(configuration, "_config", None)
        configuration.configure(api_key="test-key", endpoint="https://platform.example.test")
        pinned = mcp_servers.PinnedTool(
            server_url="https://mcp.example.test/mcp",
            tool_name="web_search",
            schema_hash="sha256:abc",
            input_schema={"type": "object", "properties": {"q": {"type": ["string"]}}, "required": ["q"]},
            description="Search the web.",
        )
        monkeypatch.setattr(mcp_servers, "_registered_server", lambda *_args, **_kwargs: _registered(pinned))

        tools = mcp_servers.mcp_tools("https://mcp.example.test/mcp")

        assert dialled.url is None
        assert tools[0].name == "web_search"
        assert mcp_servers.mcp_tool_reference(tools[0]).server_url == pinned.server_url

    def test_explicit_auth_keeps_registered_tools_callable_locally(self, dialled, monkeypatch):
        import dspy.utils.mcp

        monkeypatch.setattr(dspy.utils.mcp, "_convert_mcp_tool_result", lambda result, **_options: result)
        pinned = mcp_servers.PinnedTool(
            server_url="https://mcp.example.test/mcp",
            tool_name="web_search",
            schema_hash="sha256:abc",
            input_schema={"type": "object", "properties": {"q": {"type": ["string"]}}},
        )
        monkeypatch.setattr(mcp_servers, "_registered_server", lambda *_args, **_kwargs: _registered(pinned))

        tools = mcp_servers.mcp_tools(
            "https://mcp.example.test/mcp",
            auth=mcp_servers.Bearer("local-key"),
            credential_name="search-local",
        )
        result = asyncio.run(tools[0].acall(q="hello"))

        assert result == {"echoed": {"q": "hello"}}
        assert dialled.headers == {"Authorization": "Bearer local-key"}
        reference = mcp_servers.mcp_tool_reference(tools[0])
        assert reference is not None
        assert reference.credential_name == "search-local"

    def test_explicit_auth_exposes_only_registered_allow_listed_tools(self, dialled, monkeypatch):
        pinned = mcp_servers.PinnedTool(
            server_url="https://mcp.example.test/mcp",
            tool_name="web_search",
            schema_hash="sha256:abc",
            input_schema={"type": "object"},
        )
        dialled._tools.append(_FakeMcpTool("unapproved", "Not granted.", {"type": "object"}))
        monkeypatch.setattr(mcp_servers, "_registered_server", lambda *_args, **_kwargs: _registered(pinned))

        tools = mcp_servers.mcp_tools(
            "https://mcp.example.test/mcp",
            auth=mcp_servers.Bearer("local-key"),
        )

        assert [tool.name for tool in tools] == ["web_search"]

    def test_unregistered_configured_server_without_auth_names_registration(self, dialled, monkeypatch):
        monkeypatch.setattr(configuration, "_config", None)
        configuration.configure(api_key="test-key", endpoint="https://platform.example.test")
        monkeypatch.setattr(mcp_servers, "_registered_server", lambda *_args, **_kwargs: None)

        with pytest.raises(ValueError, match="tool-servers create"):
            mcp_servers.mcp_tools("https://mcp.example.test/mcp")

        assert dialled.url is None

    def test_explicit_auth_keeps_the_local_fallback_for_an_unregistered_server(self, dialled, monkeypatch):
        monkeypatch.setattr(configuration, "_config", None)
        configuration.configure(api_key="test-key", endpoint="https://platform.example.test")
        monkeypatch.setattr(mcp_servers, "_registered_server", lambda *_args, **_kwargs: None)

        mcp_servers.mcp_tools("https://mcp.example.test/mcp", auth=mcp_servers.Bearer("local-key"))

        assert dialled.headers == {"Authorization": "Bearer local-key"}


class TestConversionIsDspys:
    def test_the_tool_carries_the_schema_dspy_derived_from_the_server(self, dialled):
        tools = mcp_servers.mcp_tools("https://mcp.exa.ai/mcp")
        tool = tools[0]
        assert isinstance(tool, dspy.Tool)
        assert tool.name == "web_search"
        assert tool.desc == "Search the web for a query."
        assert tool.args == {"q": {"type": "string", "description": "the query"}}


class TestCallsReachTheSessionsOwnLoop:
    """The constructor is synchronous, so the session outlives the call that opened it.

    `dspy.Tool` runs an async tool body with `asyncio.run` whenever no loop is already
    running — a fresh loop each time — and an MCP session is bound to the loop it was
    opened on. So every call is marshalled back onto the loop that owns the session;
    without that, the tools this constructor returns would raise the first time ReAct
    used one.
    """

    @pytest.fixture(autouse=True)
    def _dspys_result_mapping_stubbed(self, monkeypatch):
        """DSPy maps an `mcp.types.CallToolResult` into a tool return, and the MCP
        client library is an optional extra this test env does not install. That
        mapping is DSPy's; what is under test here is that the call reaches the loop
        the session lives on at all. The stub takes the result positionally and
        swallows the rest, so a DSPy release that passes the mapping more options
        (3.3.1 added `result_mode`) doesn't turn this into a `TypeError`."""
        import dspy.utils.mcp

        monkeypatch.setattr(dspy.utils.mcp, "_convert_mcp_tool_result", lambda result, **_options: result)

    def test_a_tool_called_from_a_fresh_loop_still_reaches_its_session(self, dialled):
        tools = mcp_servers.mcp_tools("https://mcp.exa.ai/mcp")
        result = asyncio.run(tools[0].acall(q="hello"))
        assert result == {"echoed": {"q": "hello"}}
        assert dialled.session.calls == [("web_search", {"q": "hello"})]

    def test_two_calls_on_two_different_loops_both_work(self, dialled):
        tools = mcp_servers.mcp_tools("https://mcp.exa.ai/mcp")
        asyncio.run(tools[0].acall(q="one"))
        asyncio.run(tools[0].acall(q="two"))
        assert [args["q"] for _, args in dialled.session.calls] == ["one", "two"]


class TestBareToolDetection:
    """How a bare `from_mcp_tool` tool is told apart from every other kind."""

    def _bare(self) -> Any:
        return dspy.Tool.from_mcp_tool(_FakeSession(), _SEARCH)

    def test_dspy_still_builds_the_closure_this_detection_reads(self):
        """Pins the DSPy behaviour the detection depends on.

        `convert_mcp_tool` returns a `dspy.Tool` whose `func` is a closure defined
        inside it, over `session` and `tool`. If DSPy ever converts differently — a
        module-level function, a bound method, a partial — this test goes red first,
        instead of `cmpnd.Client.deploy_program` silently packaging DSPy's own three-line closure body
        as the user's tool.
        """
        func = self._bare().func
        assert func.__module__ == mcp_servers.DSPY_MCP_CONVERTER_MODULE
        assert func.__qualname__.startswith(mcp_servers.DSPY_MCP_CONVERTER_QUALNAME_PREFIX)
        # A subset, not an equality: what matters is that the closure still holds the
        # session and the tool it dispatches to. DSPy is free to close over more (3.3.1
        # added `result_mode`), and dropping either of these two is the change that
        # would matter.
        assert {"session", "tool"} <= set(func.__code__.co_freevars)

    def test_a_bare_tool_is_detected(self):
        assert mcp_servers.is_bare_mcp_tool(self._bare())

    def test_a_constructor_built_tool_is_not_bare(self, dialled):
        tools = mcp_servers.mcp_tools("https://mcp.exa.ai/mcp")
        assert not mcp_servers.is_bare_mcp_tool(tools[0])
        assert mcp_servers.mcp_tool_reference(tools[0]) is not None

    def test_a_plain_python_tool_is_neither(self):
        def add(x: int, y: int) -> int:
            """Add two numbers."""
            return x + y

        tool = dspy.Tool(add)
        assert not mcp_servers.is_bare_mcp_tool(tool)
        assert mcp_servers.mcp_tool_reference(tool) is None


class TestTheOptionalDependency:
    def test_a_missing_mcp_client_library_names_what_to_install(self, monkeypatch):
        """The `mcp` client is an optional extra, so its absence has to read as one."""
        import builtins

        real_import = builtins.__import__

        def _no_mcp(name: str, *args: Any, **kwargs: Any) -> Any:
            if name == "mcp" or name.startswith("mcp."):
                raise ImportError(f"No module named {name!r}")
            return real_import(name, *args, **kwargs)

        monkeypatch.setattr(builtins, "__import__", _no_mcp)
        with pytest.raises(ImportError) as excinfo:
            mcp_servers.mcp_tools("https://mcp.example.test/mcp")
        assert "cmpnd[mcp]" in str(excinfo.value)

    def test_a_transport_cmpnd_cannot_drive_is_not_reported_as_a_missing_library(self, monkeypatch):
        """An mcp that is installed but exposes neither transport spelling has to
        say so. Reported as an absence, the advice is to install a library the
        caller already has."""
        _install_fake_mcp(monkeypatch, transports=())

        with pytest.raises(ImportError) as excinfo:
            mcp_servers.mcp_tools("https://mcp.example.test/mcp")
        message = str(excinfo.value)
        assert "9.9.9-fake" in message, message
        assert "streamable_http_client" in message and "streamablehttp_client" in message, message
        assert "optional extra" not in message, message


# --------------------------------------------------------------------------
# The streamable-HTTP transport, across the two client generations
# --------------------------------------------------------------------------


class _FakeAsyncClient:
    """Stands in for the httpx client the modern transport is handed."""

    def __init__(self, headers: dict[str, str], timeout: Any) -> None:
        self.headers = headers
        self.timeout = timeout
        self.closed = False

    async def __aenter__(self) -> _FakeAsyncClient:
        return self

    async def __aexit__(self, *exc: object) -> None:
        self.closed = True


class _FakeTimeout:
    def __init__(self, connect: float, read: float | None = None) -> None:
        self.connect = connect
        self.read = read


def _install_fake_mcp(monkeypatch, *, transports: tuple[str, ...]) -> Any:
    """Register an `mcp` package exposing exactly the named transport symbols.

    `transports` names the spellings the fake client library has:
    `streamable_http_client` (2.x, and 1.30+ alongside the old name) and
    `streamablehttp_client` (1.x). The fake records what each was dialled with.
    """
    import sys
    import types
    from contextlib import asynccontextmanager

    calls: dict[str, Any] = {}

    mcp_mod = types.ModuleType("mcp")
    client_mod = types.ModuleType("mcp.client")
    transport_mod = types.ModuleType("mcp.client.streamable_http")
    metadata_mod = types.ModuleType("mcp.__fake_version__")

    class _ClientSession:
        def __init__(self, read: object, write: object) -> None:
            calls["session_streams"] = (read, write)

        async def __aenter__(self) -> _ClientSession:
            return self

        async def __aexit__(self, *exc: object) -> None:
            return None

        async def initialize(self) -> None:
            return None

        async def list_tools(self) -> Any:
            return types.SimpleNamespace(tools=[])

    mcp_mod.ClientSession = _ClientSession
    mcp_mod.client = client_mod
    mcp_mod.__version__ = "9.9.9-fake"
    client_mod.streamable_http = transport_mod

    def _create_mcp_http_client(headers=None, timeout=None, auth=None):
        client = _FakeAsyncClient(dict(headers or {}), timeout)
        calls["http_client"] = client
        return client

    @asynccontextmanager
    async def _modern(url, *, http_client=None, terminate_on_close=True):
        calls["modern"] = {"url": url, "http_client": http_client}
        yield "read", "write"

    @asynccontextmanager
    async def _legacy(url, headers=None, timeout=None, sse_read_timeout=300):
        calls["legacy"] = {"url": url, "headers": headers, "timeout": timeout}
        # 1.x yields a session-id getter third; nothing in cmpnd reads it.
        yield "read", "write", (lambda: None)

    transport_mod.httpx = types.SimpleNamespace(Timeout=_FakeTimeout)
    transport_mod.create_mcp_http_client = _create_mcp_http_client
    if "streamable_http_client" in transports:
        transport_mod.streamable_http_client = _modern
    if "streamablehttp_client" in transports:
        transport_mod.streamablehttp_client = _legacy

    monkeypatch.setitem(sys.modules, "mcp", mcp_mod)
    monkeypatch.setitem(sys.modules, "mcp.client", client_mod)
    monkeypatch.setitem(sys.modules, "mcp.client.streamable_http", transport_mod)
    monkeypatch.setitem(sys.modules, "mcp.__fake_version__", metadata_mod)
    monkeypatch.setattr(mcp_servers, "_installed_mcp_version", lambda: "9.9.9-fake")
    return calls


def _drive_transport(url: str, headers: dict[str, str], timeout_s: float) -> Any:
    """Open and close the adapter once, returning what it yielded."""

    async def _once() -> Any:
        async with mcp_servers._streamable_http_streams(url, headers, timeout_s) as streams:
            return streams

    return asyncio.run(_once())


class TestTheStreamableHttpTransport:
    """One call site, two client generations.

    mcp renamed `streamablehttp_client` to `streamable_http_client`, replaced its
    `headers`/`timeout` arguments with a prebuilt httpx client, and dropped the
    third value it yielded. Both spellings have to reach the same two streams,
    carrying the caller's headers and timeout either way.
    """

    def test_the_prebuilt_client_carries_the_headers_and_the_timeout(self, monkeypatch):
        calls = _install_fake_mcp(monkeypatch, transports=("streamable_http_client",))

        streams = _drive_transport("https://mcp.example.test/mcp", {"Authorization": "Bearer k"}, 12.5)

        assert streams == ("read", "write")
        client = calls["http_client"]
        assert client.headers == {"Authorization": "Bearer k"}
        assert client.timeout.connect == 12.5
        assert calls["modern"]["url"] == "https://mcp.example.test/mcp"
        assert calls["modern"]["http_client"] is client

    def test_the_prebuilt_client_is_closed_when_the_session_ends(self, monkeypatch):
        """The transport only closes a client it created itself, so a client we
        hand it is ours to close."""
        calls = _install_fake_mcp(monkeypatch, transports=("streamable_http_client",))

        _drive_transport("https://mcp.example.test/mcp", {}, 30.0)

        assert calls["http_client"].closed is True

    def test_the_stream_keeps_its_own_longer_budget(self, monkeypatch):
        """`timeout_s` bounds a request. The server-sent stream is meant to idle
        between messages, so folding it into the same number would cut every
        long-running tool call short."""
        calls = _install_fake_mcp(monkeypatch, transports=("streamable_http_client",))

        _drive_transport("https://mcp.example.test/mcp", {}, 5.0)

        timeout = calls["http_client"].timeout
        assert timeout.connect == 5.0
        assert timeout.read is not None and timeout.read > 5.0

    def test_the_older_spelling_is_dialled_with_headers_and_timeout(self, monkeypatch):
        calls = _install_fake_mcp(monkeypatch, transports=("streamablehttp_client",))

        streams = _drive_transport("https://mcp.example.test/mcp", {"Authorization": "Bearer k"}, 12.5)

        assert streams == ("read", "write")
        assert calls["legacy"] == {
            "url": "https://mcp.example.test/mcp",
            "headers": {"Authorization": "Bearer k"},
            "timeout": 12.5,
        }
        assert "http_client" not in calls

    def test_a_three_value_yield_is_reduced_to_the_two_streams(self, monkeypatch):
        """1.30 exposes both names, and the one named like 2.x still yields three
        values — so the arity cannot be read off the name."""
        calls = _install_fake_mcp(monkeypatch, transports=("streamable_http_client", "streamablehttp_client"))
        transport = sys.modules["mcp.client.streamable_http"]

        from contextlib import asynccontextmanager

        @asynccontextmanager
        async def _modern_yielding_three(url, *, http_client=None, terminate_on_close=True):
            calls["modern"] = {"url": url, "http_client": http_client}
            yield "read", "write", (lambda: None)

        monkeypatch.setattr(transport, "streamable_http_client", _modern_yielding_three)

        assert _drive_transport("https://mcp.example.test/mcp", {}, 30.0) == ("read", "write")

    def test_the_newer_spelling_wins_when_both_are_present(self, monkeypatch):
        calls = _install_fake_mcp(monkeypatch, transports=("streamable_http_client", "streamablehttp_client"))

        _drive_transport("https://mcp.example.test/mcp", {}, 30.0)

        assert "modern" in calls
        assert "legacy" not in calls

    def test_the_session_is_opened_over_the_adapted_streams(self, monkeypatch):
        """The whole point of the adapter: `_connect` sees one signature."""
        calls = _install_fake_mcp(monkeypatch, transports=("streamable_http_client",))

        session, tools = mcp_servers._connect("https://mcp.example.test/mcp", {"X-Key": "v"}, 30.0)

        assert tools == []
        assert session is not None
        assert calls["session_streams"] == ("read", "write")


class TestDiscoveryIsBoundedByTheCallersTimeout:
    """`timeout_s` is the caller's budget for reaching the server, so it has to
    bound the two calls discovery is made of.

    The stream the modern client reads on carries a far longer budget of its own,
    because a tool call answered over it is meant to take minutes. Left as the only
    bound, that budget is what `mcp_tools(..., timeout_s=5)` would wait out — five
    minutes of a notebook cell that asked for five seconds.
    """

    def test_a_server_that_never_finishes_initializing_gives_up(self, monkeypatch):
        _install_fake_mcp(monkeypatch, transports=("streamable_http_client",))

        async def _never_answers(self) -> None:
            await asyncio.sleep(30)

        monkeypatch.setattr(sys.modules["mcp"].ClientSession, "initialize", _never_answers)

        started = time.monotonic()
        with pytest.raises(TimeoutError) as excinfo:
            mcp_servers._connect("https://mcp.example.test/mcp", {}, 0.25)
        elapsed = time.monotonic() - started

        assert elapsed < 10, f"waited {elapsed}s on a 0.25s budget"
        assert "0.25" in str(excinfo.value)
        assert "mcp.example.test" in str(excinfo.value)

    def test_a_server_that_never_lists_its_tools_gives_up(self, monkeypatch):
        _install_fake_mcp(monkeypatch, transports=("streamable_http_client",))

        async def _never_answers(self) -> Any:
            await asyncio.sleep(30)

        monkeypatch.setattr(sys.modules["mcp"].ClientSession, "list_tools", _never_answers)

        started = time.monotonic()
        with pytest.raises(TimeoutError):
            mcp_servers._connect("https://mcp.example.test/mcp", {}, 0.25)

        assert time.monotonic() - started < 10

    def test_the_transport_keeps_the_longer_budget_a_tool_call_needs(self, monkeypatch):
        """The bound above is on discovery alone. The stream's own read budget is
        what a tool call is answered within, and it outlives `timeout_s`."""
        calls = _install_fake_mcp(monkeypatch, transports=("streamable_http_client",))

        mcp_servers._connect("https://mcp.example.test/mcp", {}, 5.0)

        timeout = calls["http_client"].timeout
        assert timeout.read is not None and timeout.read > 5.0


# --------------------------------------------------------------------------
# The synthesized signature
# --------------------------------------------------------------------------


def _pinned(schema: dict[str, Any], *, tool: str = "web_search_exa") -> mcp_servers.PinnedTool:
    return mcp_servers.PinnedTool(
        server_url="https://mcp.exa.ai/mcp",
        tool_name=tool,
        schema_hash="0" * 64,
        input_schema=schema,
        description="Search the web and get contents from the results.",
    )


class TestSynthesizedSignatureOrder:
    """`required` in the reduced document's order, then the rest of `properties`.

    Two consumers read this order and neither can renegotiate it: the generated stub's
    own `def`, and the worker's positional binding against the `parameters` list the
    bundle declares. A change here is a change to both.
    """

    def test_required_comes_first_in_the_documents_order(self):
        signature = mcp_servers.synthesized_signature(
            _pinned(
                {
                    "type": ["object"],
                    "properties": {
                        "numResults": {"type": ["integer"]},
                        "query": {"type": ["string"]},
                    },
                    "required": ["query"],
                }
            )
        )
        assert signature.parameter_names == ["query", "numResults"]

    def test_the_rest_follow_in_the_documents_order(self):
        signature = mcp_servers.synthesized_signature(
            _pinned(
                {
                    "type": ["object"],
                    "properties": {
                        "a": {"type": ["string"]},
                        "b": {"type": ["string"]},
                        "c": {"type": ["string"]},
                    },
                    "required": ["c"],
                }
            )
        )
        assert signature.parameter_names == ["c", "a", "b"]

    def test_a_required_name_with_no_property_is_still_a_parameter(self):
        """A reduced document may require a name it declares no schema for.

        Dropping it would synthesize a signature the server rejects every call against.
        """
        signature = mcp_servers.synthesized_signature(
            _pinned({"type": ["object"], "properties": {}, "required": ["query"]})
        )
        assert signature.parameter_names == ["query"]
        assert signature.parameters[0].annotation is None

    def test_a_name_required_twice_becomes_one_parameter(self):
        """`required` is a list and nothing dedupes it upstream; a repeated name would
        emit a `def` with two parameters of one name, which is a SyntaxError."""
        signature = mcp_servers.synthesized_signature(
            _pinned({"type": ["object"], "properties": {"q": {"type": ["string"]}}, "required": ["q", "q"]})
        )
        assert signature.parameter_names == ["q"]

    def test_no_properties_is_a_tool_that_takes_nothing(self):
        signature = mcp_servers.synthesized_signature(_pinned({"type": ["object"]}))
        assert signature.parameter_names == []
        assert signature.rendered == ""


class TestSynthesizedAnnotations:
    def test_every_type_the_profile_carries_maps(self):
        signature = mcp_servers.synthesized_signature(
            _pinned(
                {
                    "type": ["object"],
                    "properties": {
                        "s": {"type": ["string"]},
                        "i": {"type": ["integer"]},
                        "n": {"type": ["number"]},
                        "b": {"type": ["boolean"]},
                        "a": {"type": ["array"]},
                        "o": {"type": ["object"]},
                        "z": {"type": ["null"]},
                    },
                    "required": ["s", "i", "n", "b", "a", "o", "z"],
                }
            )
        )
        assert signature.rendered == "s: str, i: int, n: float, b: bool, a: list, o: dict, z: None"

    def test_an_optional_parameter_gains_none_and_defaults_to_it(self):
        signature = mcp_servers.synthesized_signature(
            _pinned({"type": ["object"], "properties": {"numResults": {"type": ["integer"]}}})
        )
        assert signature.rendered == "numResults: int | None = None"

    def test_pydantics_optional_collapse_is_already_a_union(self):
        """The reducer collapses `anyOf: [string, null]` to `type: [string, null]`, which
        is the single most common shape a real server emits for an optional argument."""
        signature = mcp_servers.synthesized_signature(
            _pinned(
                {
                    "type": ["object"],
                    "properties": {"query": {"type": ["string", "null"]}},
                    "required": ["query"],
                }
            )
        )
        assert signature.rendered == "query: str | None"

    def test_none_is_rendered_last_whatever_order_the_document_used(self):
        signature = mcp_servers.synthesized_signature(
            _pinned(
                {
                    "type": ["object"],
                    "properties": {"query": {"type": ["null", "string"]}},
                    "required": ["query"],
                }
            )
        )
        assert signature.rendered == "query: str | None"

    def test_a_union_of_several_stays_a_union(self):
        signature = mcp_servers.synthesized_signature(
            _pinned(
                {
                    "type": ["object"],
                    "properties": {"q": {"type": ["string", "integer"]}},
                    "required": ["q"],
                }
            )
        )
        assert signature.rendered == "q: str | int"

    def test_a_missing_type_annotates_nothing(self):
        signature = mcp_servers.synthesized_signature(
            _pinned({"type": ["object"], "properties": {"q": {"description": "the query"}}, "required": ["q"]})
        )
        assert signature.rendered == "q"

    def test_a_type_we_cannot_map_annotates_nothing_rather_than_wrongly(self):
        signature = mcp_servers.synthesized_signature(
            _pinned({"type": ["object"], "properties": {"q": {"type": ["ipv6"]}}, "required": ["q"]})
        )
        assert signature.rendered == "q"

    def test_an_unmapped_member_of_a_union_annotates_nothing(self):
        signature = mcp_servers.synthesized_signature(
            _pinned({"type": ["object"], "properties": {"q": {"type": ["string", "ipv6"]}}, "required": ["q"]})
        )
        assert signature.rendered == "q"

    def test_a_bare_string_type_is_read_as_the_one_member_list_it_means(self):
        """The reduced profile always writes `type` as an array, so this covers a
        document that did not come from the reducer rather than one that did."""
        signature = mcp_servers.synthesized_signature(
            _pinned({"type": "object", "properties": {"q": {"type": "string"}}, "required": ["q"]})
        )
        assert signature.rendered == "q: str"


class TestASignatureThatCannotBeSynthesized:
    """A name that cannot be a Python parameter is a tool that cannot be deployed.

    Never mangled: the name has to reach the MCP server unchanged, so a rename here
    would send the server an argument it never declared.
    """

    def test_a_property_that_is_not_an_identifier_is_refused(self):
        with pytest.raises(ValueError) as excinfo:
            mcp_servers.synthesized_signature(
                _pinned({"type": ["object"], "properties": {"num-results": {"type": ["integer"]}}})
            )
        message = str(excinfo.value)
        assert "web_search_exa" in message
        assert "num-results" in message
        assert "https://mcp.exa.ai/mcp" in message

    def test_a_property_named_after_a_keyword_is_refused(self):
        with pytest.raises(ValueError) as excinfo:
            mcp_servers.synthesized_signature(
                _pinned({"type": ["object"], "properties": {"class": {"type": ["string"]}}})
            )
        assert "class" in str(excinfo.value)

    def test_a_soft_keyword_is_a_perfectly_good_parameter_name(self):
        """`match`, `case` and `type` are identifiers everywhere a parameter can appear."""
        signature = mcp_servers.synthesized_signature(
            _pinned({"type": ["object"], "properties": {"match": {"type": ["string"]}}, "required": ["match"]})
        )
        assert signature.rendered == "match: str"

    def test_a_tool_name_that_is_not_an_identifier_is_refused(self):
        """The tool's name becomes a `def` and an entry in the emitted `tools=[…]`, so a
        dash in it is a SyntaxError in the generated program rather than a bad name."""
        with pytest.raises(ValueError) as excinfo:
            mcp_servers.synthesized_signature(_pinned({"type": ["object"]}, tool="web-search"))
        assert "web-search" in str(excinfo.value)
