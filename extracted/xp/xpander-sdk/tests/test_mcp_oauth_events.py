"""PRO-1986: MCP OAuth AuthEvents must carry server identity so the app can
correlate a token_ready/token_issue back to the right server when several MCP
servers authenticate concurrently."""

from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest

from xpander_sdk.modules.backend.utils import mcp_oauth
from xpander_sdk.modules.tools_repository.models.mcp import (
    MCPOAuthGetTokenGenericResponse,
    MCPOAuthGetTokenLoginRequiredResponse,
    MCPOAuthGetTokenResponse,
    MCPOAuthGetTokenTokenReadyResponse,
    MCPOAuthResponseType,
    MCPServerAuthType,
    MCPServerDetails,
)

# Run every async test in this module even when asyncio_mode is STRICT.
pytestmark = pytest.mark.asyncio

SERVER_URL = "https://mcp.example.com/sse"
SERVER_NAME = "Example MCP"


def _mcp(name=SERVER_NAME) -> MCPServerDetails:
    return MCPServerDetails(
        url=SERVER_URL, name=name, auth_type=MCPServerAuthType.OAuth2
    )


def _task() -> SimpleNamespace:
    return SimpleNamespace(agent_id="agent1")


@pytest.fixture
def captured(monkeypatch):
    """Capture every event handed to push_event (network stubbed out)."""
    events = []

    async def _fake_push_event(task, event, event_type, auth_events_callback=None):
        events.append(event)

    monkeypatch.setattr(mcp_oauth, "push_event", _fake_push_event)
    return events


async def test_token_ready_event_carries_server_identity(captured, monkeypatch):
    """Already-ready path emits token_ready with server_url/server_name populated."""

    async def _fake_get_token(mcp_server, task, user_id, **kwargs):
        return MCPOAuthGetTokenResponse(
            type=MCPOAuthResponseType.TOKEN_READY,
            data=MCPOAuthGetTokenTokenReadyResponse(access_token="secret-token"),
        )

    monkeypatch.setattr(mcp_oauth, "get_token", _fake_get_token)

    await mcp_oauth.authenticate_mcp_server(
        mcp_server=_mcp(), task=_task(), user_id="u1"
    )

    assert len(captured) == 1
    emitted = captured[0]
    assert emitted.type == MCPOAuthResponseType.TOKEN_READY
    assert emitted.data.server_url == SERVER_URL
    assert emitted.data.server_name == SERVER_NAME
    assert emitted.data.access_token == "REDACTED"  # never leak the token


async def test_login_then_token_ready_event_carries_server_identity(
    captured, monkeypatch
):
    """login_required → poll → token_ready: the token_ready event is keyed by server."""
    calls = {"n": 0}

    async def _fake_get_token(mcp_server, task, user_id, **kwargs):
        calls["n"] += 1
        if calls["n"] == 1:
            return MCPOAuthGetTokenResponse(
                type=MCPOAuthResponseType.LOGIN_REQUIRED,
                data=MCPOAuthGetTokenLoginRequiredResponse(
                    url="https://login.example.com",
                    server_url=SERVER_URL,
                    server_name=SERVER_NAME,
                ),
            )
        return MCPOAuthGetTokenResponse(
            type=MCPOAuthResponseType.TOKEN_READY,
            data=MCPOAuthGetTokenTokenReadyResponse(access_token="secret-token"),
        )

    monkeypatch.setattr(mcp_oauth, "get_token", _fake_get_token)
    monkeypatch.setattr(mcp_oauth, "POLLING_INTERVAL", 0)  # don't sleep in tests

    await mcp_oauth.authenticate_mcp_server(
        mcp_server=_mcp(), task=_task(), user_id="u1"
    )

    # first event = login_required (already keyed), second = token_ready (now keyed)
    assert [e.type for e in captured] == [
        MCPOAuthResponseType.LOGIN_REQUIRED,
        MCPOAuthResponseType.TOKEN_READY,
    ]
    ready = captured[1]
    assert ready.data.server_url == SERVER_URL
    assert ready.data.server_name == SERVER_NAME
    assert ready.data.access_token == "REDACTED"


async def test_token_issue_response_carries_server_identity(monkeypatch):
    """On failure the returned token_issue also carries server identity."""

    async def _boom(mcp_server, task, user_id, **kwargs):
        raise RuntimeError("discovery failed")

    monkeypatch.setattr(mcp_oauth, "get_token", _boom)

    result = await mcp_oauth.authenticate_mcp_server(
        mcp_server=_mcp(), task=_task(), user_id="u1"
    )

    assert result.type == MCPOAuthResponseType.TOKEN_ISSUE
    assert isinstance(result.data, MCPOAuthGetTokenGenericResponse)
    assert result.data.server_url == SERVER_URL
    assert result.data.server_name == SERVER_NAME


async def test_server_name_falls_back_to_url_when_unnamed(captured, monkeypatch):
    """server_name defaults to the url when the MCP server has no name."""

    async def _fake_get_token(mcp_server, task, user_id, **kwargs):
        return MCPOAuthGetTokenResponse(
            type=MCPOAuthResponseType.TOKEN_READY,
            data=MCPOAuthGetTokenTokenReadyResponse(access_token="secret-token"),
        )

    monkeypatch.setattr(mcp_oauth, "get_token", _fake_get_token)

    await mcp_oauth.authenticate_mcp_server(
        mcp_server=_mcp(name=None), task=_task(), user_id="u1"
    )

    assert captured[0].data.server_name == SERVER_URL


async def test_token_request_identifies_execution_without_changing_user(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Every token request names its run, background or not; a task without an id names none."""

    result = MCPOAuthGetTokenResponse(
        type=MCPOAuthResponseType.TOKEN_READY,
        data=MCPOAuthGetTokenTokenReadyResponse(access_token="test-token"),
    )
    client = SimpleNamespace(make_request=AsyncMock(return_value=result))
    monkeypatch.setattr(mcp_oauth, "APIClient", lambda **kwargs: client)
    task = SimpleNamespace(
        id="execution-1",
        agent_id="agent-1",
        configuration=None,
        is_app=False,
        background_auth_eligible=True,
    )
    await mcp_oauth.get_token(_mcp(), task, "user-1", force_refresh=True)
    call = client.make_request.call_args.kwargs
    assert call["query"]["execution_id"] == "execution-1"
    assert call["query"]["force_refresh"] is True
    assert call["path"].endswith("/agent-1/user-1/get_token")
    assert "access_token" not in call["payload"]
    task.background_auth_eligible = False
    await mcp_oauth.get_token(_mcp(), task, "user-1")
    assert client.make_request.call_args.kwargs["query"]["execution_id"] == "execution-1"
    task.id = None
    await mcp_oauth.get_token(_mcp(), task, "user-1")
    assert "execution_id" not in client.make_request.call_args.kwargs["query"]


async def test_no_wait_puts_the_card_up_and_returns_the_prompt_at_once(captured, monkeypatch):
    """wait_for_login=0: one read, one card, no polling for the person."""
    reads = []

    async def _fake_get_token(mcp_server, task, user_id, **kwargs):
        reads.append(kwargs)
        return MCPOAuthGetTokenResponse(
            type=MCPOAuthResponseType.LOGIN_REQUIRED,
            data=MCPOAuthGetTokenLoginRequiredResponse(
                url="https://login.example.com", server_url=SERVER_URL, server_name=SERVER_NAME
            ),
        )

    monkeypatch.setattr(mcp_oauth, "get_token", _fake_get_token)

    result = await mcp_oauth.authenticate_mcp_server(mcp_server=_mcp(), task=_task(), user_id="u1", wait_for_login=0)

    assert result.type == MCPOAuthResponseType.LOGIN_REQUIRED
    assert len(reads) == 1
    assert [e.type for e in captured] == [MCPOAuthResponseType.LOGIN_REQUIRED]


@pytest.mark.parametrize("kind", ["AguiStateSnapshot", "AguiStateDelta", "AguiRunError"])
async def test_agui_task_data_never_reaches_process_wide_auth_callbacks(kind, monkeypatch):
    from xpander_sdk.models.events import TaskUpdateEventType

    send = AsyncMock()
    monkeypatch.setattr(mcp_oauth, "APIClient", lambda **kw: SimpleNamespace(make_request=send))
    monkeypatch.setattr(mcp_oauth, "EventsRegistry", lambda: pytest.fail("global callback registry reached"))
    task = SimpleNamespace(id="task-1", organization_id="org-1", configuration=object())
    callback = AsyncMock()
    await mcp_oauth.push_event(task, {"state": {"n": 1}}, getattr(TaskUpdateEventType, kind), callback)
    callback.assert_not_awaited()
    envelope, = send.await_args.kwargs["payload"]
    assert envelope["type"] == getattr(TaskUpdateEventType, kind).value
    assert envelope["organization_id"] == "org-1" and envelope["task_id"] == "task-1"


@pytest.mark.parametrize("kind", ["agui_state_snapshot", "agui_state_delta", "agui_run_error"])
def test_task_update_event_reads_the_agui_types(kind):
    from datetime import datetime, timezone

    from xpander_sdk.modules.tasks.sub_modules.task import TaskUpdateEvent

    sent = TaskUpdateEvent(type=kind, task_id="task", organization_id="org", data={}, time=datetime.now(timezone.utc))
    assert TaskUpdateEvent.model_validate_json(sent.model_dump_json()).type.value == kind
