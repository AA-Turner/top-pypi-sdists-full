"""A reload, save or stop never drops the run credentials the controller delivered: the public api returns the task without them."""

from __future__ import annotations

from datetime import datetime, timezone
from unittest.mock import AsyncMock, patch

import pytest

from xpander_sdk.models.configuration import Configuration
from xpander_sdk.modules.tasks.sub_modules.task import Task, restore_run_credentials, run_credentials_snapshot

TOKENS = {"graph-item": "ya29.DELIVERED", "oidc_tokens": {"aud": "exchanged"}}
STAMPS = {"sso_fetch_key": "fetch-stamp", "llm_gateway": {"base_url": "http://gw", "token": "run-token"}}
SERVER = {"id": "mcp-1", "name": "crm", "url": "https://mcp.example/crm", "api_key": "mcp-key", "client_secret": "mcp-secret",
          "headers": {"Authorization": "Bearer h"}, "env_vars": {"T": "v"}}


def _config() -> Configuration:
    return Configuration(api_key="k", organization_id="org-1", base_url="http://controller:9016")


def _row(**over) -> dict:
    row = {
        "id": "task-1", "agent_id": "agent-1", "organization_id": "org-1", "status": "executing",
        "created_at": datetime(2026, 11, 15, tzinfo=timezone.utc).isoformat(),
        "input": {"text": "hi", "user": {"id": "user-1", "email": "u@example.com"}},
        "result": "fresh",
    }
    row.update(over)
    return row


def _delivered() -> Task:
    return Task(**_row(result=None, user_tokens=TOKENS, user_oidc_token="eyJ.OIDC",
                       payload_extension={**STAMPS, "channel": "slack"}, mcp_servers=[SERVER]), configuration=_config())


def _stripped_server() -> dict:
    return {"id": "mcp-1", "name": "crm", "url": "https://mcp.example/crm"}


def _assert_credentials_kept(task: Task) -> None:
    assert task.user_tokens == TOKENS and task.user_oidc_token == "eyJ.OIDC"
    assert task.payload_extension["sso_fetch_key"] == "fetch-stamp"
    assert task.payload_extension["llm_gateway"]["token"] == "run-token"
    server = task.mcp_servers[0]
    assert server.api_key == "mcp-key" and server.client_secret == "mcp-secret"
    assert server.headers == {"Authorization": "Bearer h"} and server.env_vars == {"T": "v"}


@pytest.mark.asyncio
async def test_areload_keeps_credentials_the_stripped_read_lacks():
    task = _delivered()
    reloaded = Task(**_row(payload_extension={"channel": "slack", "plan": 1}, mcp_servers=[_stripped_server()]), configuration=task.configuration)
    with patch.object(Task, "aload", AsyncMock(return_value=reloaded)):
        await task.areload()
    assert task.result == "fresh" and task.payload_extension["plan"] == 1
    _assert_credentials_kept(task)


@pytest.mark.asyncio
async def test_areload_keeps_the_task_list_of_servers_when_the_read_has_none():
    task = _delivered()
    with patch.object(Task, "aload", AsyncMock(return_value=Task(**_row(mcp_servers=[]), configuration=task.configuration))):
        await task.areload()
    _assert_credentials_kept(task)


@pytest.mark.asyncio
async def test_a_value_the_reload_carries_wins():
    task = _delivered()
    newer = {"graph-item": "ya29.REFRESHED"}
    reloaded = Task(**_row(user_tokens=newer, payload_extension={"sso_fetch_key": "new-stamp"}), configuration=task.configuration)
    with patch.object(Task, "aload", AsyncMock(return_value=reloaded)):
        await task.areload()
    assert task.user_tokens == newer and task.payload_extension["sso_fetch_key"] == "new-stamp"
    assert task.payload_extension["llm_gateway"]["token"] == "run-token"


class _Client:
    def __init__(self, response):
        self.response = response

    async def make_request(self, **kwargs):
        return self.response


@pytest.mark.asyncio
@pytest.mark.parametrize("method", ["asave", "astop"])
async def test_save_and_stop_keep_credentials(method):
    task = _delivered()
    client = _Client(_row(status="stopped", mcp_servers=[_stripped_server()]))
    with patch("xpander_sdk.modules.tasks.sub_modules.task.APIClient", return_value=client):
        await getattr(task, method)()
    _assert_credentials_kept(task)


def test_restore_is_a_no_op_without_local_credentials():
    task = Task(**_row(), configuration=_config())
    restore_run_credentials(task, run_credentials_snapshot(task))
    assert task.user_tokens is None and task.user_oidc_token is None and not task.mcp_servers


def test_the_snapshot_is_a_copy():
    task = _delivered()
    snapshot = run_credentials_snapshot(task)
    task.user_tokens["graph-item"] = "mutated"
    assert snapshot["user_tokens"]["graph-item"] == "ya29.DELIVERED"
