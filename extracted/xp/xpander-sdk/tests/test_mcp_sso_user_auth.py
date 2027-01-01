"""An MCP server set to the signed-in user's SSO token gets that token as its Bearer, and only that token."""

from types import SimpleNamespace

import pytest

from xpander_sdk.modules.agents.models.agent import AgentGraphItemType
from xpander_sdk.modules.backend.frameworks import agno as agno_module
from xpander_sdk.modules.backend.utils import mcp_connect
from xpander_sdk.modules.tools_repository.models.mcp import (
    MCPOAuthGetTokenGenericResponse,
    MCPOAuthGetTokenResponse,
    MCPOAuthGetTokenTokenReadyResponse,
    MCPOAuthResponseType,
    MCPServerAuthType,
    MCPServerDetails,
    MCPServerSSOTokenMode,
)

URL = "https://mcp.internal/mcp"


@pytest.fixture(autouse=True)
def _clean(monkeypatch):
    mcp_connect.clear_probe_cache()
    monkeypatch.setenv("XPANDER_MCP_STRICT_INIT", "true")
    yield
    mcp_connect.clear_probe_cache()


def _sso(**kw):
    kw.setdefault("share_user_token_across_other_agents", True)
    return MCPServerDetails(url=URL, name="internal", auth_type=MCPServerAuthType.SSOUser, **kw)


def _agent(mcp, audience=None):
    node = SimpleNamespace(
        id="node-1",
        type=AgentGraphItemType.MCP,
        settings=SimpleNamespace(mcp_settings=SimpleNamespace(id=None, url=URL)),
    )
    return SimpleNamespace(
        id="agent1",
        mcp_servers=[mcp],
        tools=SimpleNamespace(functions=["base_tool"]),
        graph=SimpleNamespace(items=[node]),
        pre_auth_audiences=["legacy"] if audience else None,
        oidc_pre_auth_token_mcp_audience=audience,
    )


def _task(user_id="u1", tokens=None, background=False):
    user = SimpleNamespace(id=user_id) if user_id else None
    return SimpleNamespace(
        input=SimpleNamespace(user=user),
        mcp_servers=None,
        user_tokens=tokens,
        background_auth_eligible=background,
    )


def _capture_probe(monkeypatch, seen, reject=()):
    async def _probe(url, headers=None, transport="streamable-http"):
        seen.append(dict(headers or {}))
        auth = (headers or {}).get("Authorization", "")
        if auth in reject:
            return mcp_connect.httpx.HTTPStatusError(
                "401",
                request=mcp_connect.httpx.Request("POST", url),
                response=mcp_connect.httpx.Response(401, request=mcp_connect.httpx.Request("POST", url)),
            )
        return None

    monkeypatch.setattr(agno_module, "probe_mcp_server", _probe)


def _ready(token):
    return MCPOAuthGetTokenResponse(
        type=MCPOAuthResponseType.TOKEN_READY,
        data=MCPOAuthGetTokenTokenReadyResponse(access_token=token),
    )


@pytest.mark.asyncio
async def test_token_the_controller_resolved_is_the_bearer(monkeypatch):
    seen = []
    _capture_probe(monkeypatch, seen)

    async def _no_fetch(**kw):
        raise AssertionError("a resolved token needs no round trip")

    monkeypatch.setattr(agno_module, "get_token", _no_fetch)
    notes = []
    tools = await agno_module._resolve_agent_tools(
        agent=_agent(_sso()), task=_task(tokens={"node-1": "alice-token"}), skipped_notes=notes
    )
    assert len(tools) == 2 and not notes
    assert seen[0]["Authorization"] == "Bearer alice-token"


@pytest.mark.asyncio
async def test_legacy_agent_token_never_replaces_the_servers_sso_choice(monkeypatch):
    seen = []
    _capture_probe(monkeypatch, seen)
    tokens = {"node-1": "alice-token", "oidc_tokens": {"legacy": "agent-wide-token"}}
    await agno_module._resolve_agent_tools(
        agent=_agent(_sso(), audience="legacy"), task=_task(tokens=tokens), skipped_notes=[]
    )
    assert seen[0]["Authorization"] == "Bearer alice-token"


@pytest.mark.asyncio
async def test_missing_token_is_fetched_without_starting_a_login(monkeypatch):
    seen, calls = [], []
    _capture_probe(monkeypatch, seen)

    async def _fetch(**kw):
        calls.append(kw)
        return _ready("fetched-token")

    monkeypatch.setattr(agno_module, "get_token", _fetch)
    await agno_module._resolve_agent_tools(agent=_agent(_sso()), task=_task(), skipped_notes=[])
    assert calls[0]["generate_login_url"] is False and calls[0]["user_id"] == "u1"
    assert seen[0]["Authorization"] == "Bearer fetched-token"


@pytest.mark.asyncio
async def test_background_run_fetches_as_the_background_user(monkeypatch):
    _capture_probe(monkeypatch, [])
    calls = []

    async def _fetch(**kw):
        calls.append(kw)
        return _ready("bg-token")

    monkeypatch.setattr(agno_module, "get_token", _fetch)
    await agno_module._resolve_agent_tools(
        agent=_agent(_sso()), task=_task(user_id=None, background=True), skipped_notes=[]
    )
    assert calls[0]["user_id"] == "background"


@pytest.mark.asyncio
async def test_run_without_any_user_skips_the_server_with_a_note(monkeypatch):
    _capture_probe(monkeypatch, [])
    notes = []
    tools = await agno_module._resolve_agent_tools(
        agent=_agent(_sso()), task=_task(user_id=None), skipped_notes=notes
    )
    assert tools == ["base_tool"]
    assert "requires a signed-in user" in notes[0]


@pytest.mark.asyncio
async def test_server_reason_reaches_the_note(monkeypatch):
    _capture_probe(monkeypatch, [])

    async def _fetch(**kw):
        return MCPOAuthGetTokenResponse(
            type=MCPOAuthResponseType.TOKEN_ISSUE,
            data=MCPOAuthGetTokenGenericResponse(message="your SSO sign-in expired; sign in again."),
        )

    monkeypatch.setattr(agno_module, "get_token", _fetch)
    notes = []
    await agno_module._resolve_agent_tools(agent=_agent(_sso()), task=_task(), skipped_notes=notes)
    assert "sign-in expired" in notes[0]


@pytest.mark.asyncio
async def test_rejected_token_is_refreshed_once_then_used(monkeypatch):
    seen, calls = [], []
    _capture_probe(monkeypatch, seen, reject=("Bearer stale",))

    async def _fetch(**kw):
        calls.append(kw)
        return _ready("fresh")

    monkeypatch.setattr(agno_module, "get_token", _fetch)
    notes = []
    tools = await agno_module._resolve_agent_tools(
        agent=_agent(_sso()), task=_task(tokens={"node-1": "stale"}), skipped_notes=notes
    )
    assert len(tools) == 2 and not notes
    assert [c["force_refresh"] for c in calls] == [True]
    assert seen[-1]["Authorization"] == "Bearer fresh"


@pytest.mark.asyncio
async def test_still_rejected_after_refresh_stops_without_an_oauth_login(monkeypatch):
    _capture_probe(monkeypatch, [], reject=("Bearer stale", "Bearer fresh"))

    async def _fetch(**kw):
        return _ready("fresh")

    async def _no_oauth(**kw):
        raise AssertionError("an SSO server is never turned into an OAuth login")

    monkeypatch.setattr(agno_module, "get_token", _fetch)
    monkeypatch.setattr(agno_module, "authenticate_mcp_server", _no_oauth)
    notes = []
    tools = await agno_module._resolve_agent_tools(
        agent=_agent(_sso()), task=_task(tokens={"node-1": "stale"}), skipped_notes=notes
    )
    assert tools == ["base_tool"] and "rejected your SSO sign-in" in notes[0]


def test_new_fields_default_to_forwarding_the_access_token():
    mcp = _sso()
    assert mcp.sso_token == MCPServerSSOTokenMode.Access and mcp.sso_audience is None


@pytest.mark.asyncio
async def test_token_route_is_told_which_run_the_token_is_for(monkeypatch):
    from xpander_sdk.modules.backend.utils import mcp_oauth

    sent = {}

    class _Client:
        def __init__(self, configuration=None):
            pass

        async def make_request(self, path, method, query=None, payload=None, model=None, headers=None):
            sent.update(query or {})
            sent["headers"] = headers
            return _ready("t")

    monkeypatch.setattr(mcp_oauth, "APIClient", _Client)
    task = SimpleNamespace(
        id="exec-1", agent_id="agent1", configuration=None, is_app=False, background_auth_eligible=False,
        payload_extension={"sso_fetch_key": "run-key"},
    )
    await mcp_oauth.get_token(mcp_server=_sso(), task=task, user_id="u1", return_result=True)
    assert sent["execution_id"] == "exec-1"
    assert sent["headers"] == {"x-xpander-sso-fetch": "run-key"}
    sent.clear()
    # every token request shows the run's credential, so an org key cannot spend a run it only started
    oauth = MCPServerDetails(url=URL, auth_type=MCPServerAuthType.OAuth2)
    await mcp_oauth.get_token(mcp_server=oauth, task=task, user_id="u1", return_result=True)
    assert sent["execution_id"] == "exec-1" and sent["headers"] == {"x-xpander-sso-fetch": "run-key"}
    sent.clear()
    # a run delivered without the stamp (an older controller) sends no header, as before
    task.payload_extension = None
    await mcp_oauth.get_token(mcp_server=oauth, task=task, user_id="u1", return_result=True)
    assert sent["headers"] is None


@pytest.mark.asyncio
async def test_a_key_left_on_the_server_never_becomes_this_users_bearer(monkeypatch):
    seen, calls = [], []
    _capture_probe(monkeypatch, seen)

    async def _fetch(**kw):
        calls.append(kw)
        return _ready("bob-token")

    monkeypatch.setattr(agno_module, "get_token", _fetch)
    leftover = _sso(api_key="alice-token", headers={"Authorization": "Bearer alice-token"})
    await agno_module._resolve_agent_tools(
        agent=_agent(leftover), task=_task(user_id="bob"), skipped_notes=[]
    )
    assert len(calls) == 1 and seen[0]["Authorization"] == "Bearer bob-token"


@pytest.mark.asyncio
async def test_agent_scoped_server_fetches_under_the_agent_scoped_identity(monkeypatch):
    _capture_probe(monkeypatch, [])
    calls = []

    async def _fetch(**kw):
        calls.append(kw)
        return _ready("t")

    monkeypatch.setattr(agno_module, "get_token", _fetch)
    task = _task()
    task.agent_id = "agent1"
    await agno_module._resolve_agent_tools(
        agent=_agent(_sso(share_user_token_across_other_agents=False)), task=task, skipped_notes=[]
    )
    assert calls[0]["user_id"] == "agent1_u1"


@pytest.mark.asyncio
async def test_outage_after_refresh_is_reported_as_an_outage(monkeypatch):
    state = {"n": 0}

    async def _probe(url, headers=None, transport="streamable-http"):
        state["n"] += 1
        if state["n"] == 1:
            req = mcp_connect.httpx.Request("POST", url)
            return mcp_connect.httpx.HTTPStatusError(
                "401", request=req, response=mcp_connect.httpx.Response(401, request=req)
            )
        return mcp_connect.httpx.ConnectError("down")

    async def _fetch(**kw):
        return _ready("fresh")

    async def _no_oauth(**kw):
        raise AssertionError("never an OAuth heal for an SSO server")

    monkeypatch.setattr(agno_module, "probe_mcp_server", _probe)
    monkeypatch.setattr(agno_module, "get_token", _fetch)
    monkeypatch.setattr(agno_module, "authenticate_mcp_server", _no_oauth)
    notes = []
    await agno_module._resolve_agent_tools(
        agent=_agent(_sso()), task=_task(tokens={"node-1": "stale"}), skipped_notes=notes
    )
    assert "rejected your SSO" not in notes[0]


def test_token_mode_is_importable_from_the_package_root():
    from xpander_sdk import MCPServerSSOTokenMode as root

    assert root is MCPServerSSOTokenMode


def _plain_agent(use_pre_auth_token):
    server = MCPServerDetails(url=URL, name="plain", use_pre_auth_token=use_pre_auth_token)
    return _agent(server, audience="legacy")


@pytest.mark.asyncio
@pytest.mark.parametrize("flag,expected", [(None, "Bearer agent-wide-token"), (True, "Bearer agent-wide-token"), (False, None)])
async def test_agent_wide_token_reaches_only_servers_that_take_it(monkeypatch, flag, expected):
    """A server set to refuse the agent-wide pre-auth token never gets it; unset keeps the legacy behavior."""
    seen = []
    _capture_probe(monkeypatch, seen)
    tokens = {"oidc_tokens": {"legacy": "agent-wide-token"}}
    await agno_module._resolve_agent_tools(agent=_plain_agent(flag), task=_task(tokens=tokens), skipped_notes=[])
    assert seen[0].get("Authorization") == expected


@pytest.mark.asyncio
@pytest.mark.parametrize("item_flag,expected", [(False, None), (True, "Bearer agent-wide-token")])
async def test_graph_item_setting_decides_over_the_servers_own(monkeypatch, item_flag, expected):
    """The agent's graph item carries the per-agent choice, and it wins over the registry row's value."""
    seen = []
    _capture_probe(monkeypatch, seen)
    agent = _plain_agent(None if item_flag is False else False)
    agent.graph.items[0].settings.mcp_settings.use_pre_auth_token = item_flag
    tokens = {"oidc_tokens": {"legacy": "agent-wide-token"}}
    await agno_module._resolve_agent_tools(agent=agent, task=_task(tokens=tokens), skipped_notes=[])
    assert seen[0].get("Authorization") == expected
