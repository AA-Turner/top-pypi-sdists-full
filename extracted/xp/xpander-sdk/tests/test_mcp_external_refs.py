"""A remote MCP server whose key or header is ${ext:NAME} gets this run's own values from the controller, or is skipped with the reason."""

from types import SimpleNamespace

import pytest

from xpander_sdk.modules.agents.models.agent import AgentGraphItemType
from xpander_sdk.modules.backend.frameworks import agno as agno_module
from xpander_sdk.modules.backend.utils import mcp_connect, mcp_oauth
from xpander_sdk.modules.tools_repository.models.mcp import MCPServerAuthType, MCPServerDetails

URL = "https://mcp.example/mcp"


@pytest.fixture(autouse=True)
def _clean(monkeypatch):
    mcp_connect.clear_probe_cache()
    monkeypatch.setenv("XPANDER_MCP_STRICT_INIT", "true")
    yield
    mcp_connect.clear_probe_cache()


def _server():
    return MCPServerDetails(
        id="reg-1", url=URL, name="Search", auth_type=MCPServerAuthType.APIKey,
        api_key="${ext:mcp-key}", headers={"X-Tenant": "${ext:mcp-tenant}", "X-Plain": "p"},
    )


def _agent(mcp):
    node = SimpleNamespace(id="node-1", type=AgentGraphItemType.MCP, settings=SimpleNamespace(mcp_settings=SimpleNamespace(id="reg-1", url=URL)))
    return SimpleNamespace(
        id="agent1", mcp_servers=[mcp], tools=SimpleNamespace(functions=["base_tool"]),
        graph=SimpleNamespace(items=[node]), pre_auth_audiences=None, oidc_pre_auth_token_mcp_audience=None,
    )


def _task():
    return SimpleNamespace(
        id="exec-1", agent_id="agent1", input=SimpleNamespace(user=SimpleNamespace(id="u1")), mcp_servers=None,
        user_tokens=None, background_auth_eligible=False, payload_extension={"sso_fetch_key": "fk"},
    )


def _capture_probe(monkeypatch, seen):
    async def _probe(url, headers=None, transport="streamable-http"):
        seen.append(dict(headers or {}))
        return None

    monkeypatch.setattr(agno_module, "probe_mcp_server", _probe)


@pytest.mark.asyncio
async def test_references_are_replaced_by_this_runs_values_before_any_request(monkeypatch):
    seen, asked = [], []
    _capture_probe(monkeypatch, seen)

    async def _fetch(mcp_server, task):
        asked.append((mcp_server.id, task.id))
        return {"api_key": "live-key", "headers": {"X-Tenant": "live-tenant", "X-Plain": "p"}}

    monkeypatch.setattr(agno_module, "get_ext_credentials", _fetch)
    server = _server()
    notes = []
    tools = await agno_module._resolve_agent_tools(agent=_agent(server), task=_task(), skipped_notes=notes)
    assert len(tools) == 2 and not notes and asked == [("reg-1", "exec-1")]
    assert seen[0] == {"X-Tenant": "live-tenant", "X-Plain": "p", "Authorization": "Bearer live-key"}
    # the shared server object keeps the references, so the next run's person is asked again
    assert server.api_key == "${ext:mcp-key}" and server.headers["X-Tenant"] == "${ext:mcp-tenant}"


@pytest.mark.asyncio
async def test_a_refused_reference_skips_the_server_with_the_controllers_statement(monkeypatch):
    seen = []
    _capture_probe(monkeypatch, seen)

    async def _fetch(mcp_server, task):
        return {"message": "Search was not called: its credential comes from the external secret 'mcp-key', which is not shared."}

    monkeypatch.setattr(agno_module, "get_ext_credentials", _fetch)
    notes = []
    tools = await agno_module._resolve_agent_tools(agent=_agent(_server()), task=_task(), skipped_notes=notes)
    assert tools == ["base_tool"] and not seen
    assert notes and "'mcp-key'" in notes[0]


@pytest.mark.asyncio
async def test_an_unreachable_controller_skips_the_server_and_sends_no_reference(monkeypatch):
    seen = []
    _capture_probe(monkeypatch, seen)

    async def _fetch(mcp_server, task):
        raise ConnectionError("controller down")

    monkeypatch.setattr(agno_module, "get_ext_credentials", _fetch)
    notes = []
    await agno_module._resolve_agent_tools(agent=_agent(_server()), task=_task(), skipped_notes=notes)
    assert not seen and notes and "${ext:" not in notes[0]


@pytest.mark.asyncio
async def test_an_answer_still_holding_a_reference_is_never_sent(monkeypatch):
    seen = []
    _capture_probe(monkeypatch, seen)

    async def _fetch(mcp_server, task):
        return {"api_key": "${ext:mcp-key}", "headers": {}}

    monkeypatch.setattr(agno_module, "get_ext_credentials", _fetch)
    notes = []
    await agno_module._resolve_agent_tools(agent=_agent(_server()), task=_task(), skipped_notes=notes)
    assert not seen and notes


@pytest.mark.asyncio
async def test_the_fetch_names_the_run_and_carries_its_fetch_key(monkeypatch):
    calls = []

    class _Client:
        def __init__(self, configuration=None):
            pass

        async def make_request(self, **kw):
            calls.append(kw)
            return {"api_key": "k", "headers": {}}

    monkeypatch.setattr(mcp_oauth, "APIClient", _Client)
    task = _task()
    task.configuration = None
    await mcp_oauth.get_ext_credentials(_server(), task)
    (call,) = calls
    assert call["path"] == "/mcp_auth/agent1/u1/ext_credentials" and call["query"] == {"execution_id": "exec-1"}
    assert call["headers"] == {"x-xpander-sso-fetch": "fk"}
    # only which server; the controller reads the stored credential itself
    assert set(call["payload"]) == {"id", "url", "name"}


def test_probe_cache_keeps_people_apart_when_a_non_auth_header_differs():
    from xpander_sdk.modules.backend.utils import mcp_connect

    a = mcp_connect._probe_cache_key("a1", "https://mcp.example", {"X-API-Key": "alice-value"})
    b = mcp_connect._probe_cache_key("a1", "https://mcp.example", {"X-API-Key": "bob-value"})
    assert a != b
    assert "alice-value" not in a
