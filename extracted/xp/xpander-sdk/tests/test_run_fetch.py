"""A run posted to a container's /invoke takes its fetch credential from the controller and shows it on token requests."""

from types import SimpleNamespace
from typing import Optional
from unittest.mock import AsyncMock, patch

import httpx
import pytest

from xpander_sdk.modules.backend.utils import run_fetch

MAKE_REQUEST = "xpander_sdk.core.xpander_api_client.APIClient.make_request"


def _task(extension: Optional[dict] = None, agent_id: str = "agent-1") -> SimpleNamespace:
    return SimpleNamespace(id="task-invoke", agent_id=agent_id, payload_extension=extension)


@pytest.mark.asyncio
async def test_the_pod_shows_its_key_and_the_run_carries_the_credential(monkeypatch):
    monkeypatch.setenv(run_fetch.AGENT_POD_KEY_ENV, "pod-key")
    task = _task({"media_caps": {"a": 1}})
    request = AsyncMock(return_value={"sso_fetch_key": "fk"})
    with patch(MAKE_REQUEST, request):
        assert await run_fetch.take_run_fetch_key(task, object(), "agent-1") == "fk"
    assert request.await_args.kwargs == {
        "path": "/agents/agent-1/sso-fetch/task-invoke",
        "method": "POST",
        "headers": {"x-xpander-agent-pod-key": "pod-key"},
    }
    assert task.payload_extension == {"media_caps": {"a": 1}}
    assert run_fetch.run_fetch_key(task) == "fk"


@pytest.mark.asyncio
async def test_a_posted_credential_is_dropped_and_a_refusal_leaves_none(monkeypatch):
    monkeypatch.setenv(run_fetch.AGENT_POD_KEY_ENV, "pod-key")
    task = _task({"sso_fetch_key": "forged"})
    refused = httpx.HTTPStatusError("404", request=httpx.Request("POST", "http://c"), response=httpx.Response(404))
    request = AsyncMock(side_effect=refused)
    with patch(MAKE_REQUEST, request):
        assert await run_fetch.take_run_fetch_key(task, object(), "agent-1") is None
    assert task.payload_extension == {}


@pytest.mark.asyncio
async def test_a_pod_without_a_pod_key_never_asks(monkeypatch):
    monkeypatch.delenv(run_fetch.AGENT_POD_KEY_ENV, raising=False)
    task = _task({"sso_fetch_key": "forged"})
    request = AsyncMock(return_value={"sso_fetch_key": "fk"})
    with patch(MAKE_REQUEST, request):
        assert await run_fetch.take_run_fetch_key(task, object(), "agent-1") is None
    request.assert_not_awaited()
    assert task.payload_extension == {}
    assert run_fetch.run_fetch_key(task) is None


@pytest.mark.asyncio
async def test_a_hung_controller_costs_the_run_its_timeout_only(monkeypatch):
    monkeypatch.setenv(run_fetch.AGENT_POD_KEY_ENV, "pod-key")
    monkeypatch.setattr(run_fetch, "RUN_FETCH_TIMEOUT_SECONDS", 0.01)

    async def _hang(**_):
        import asyncio

        await asyncio.sleep(1)

    task = _task()
    with patch(MAKE_REQUEST, _hang):
        assert await run_fetch.take_run_fetch_key(task, object(), "agent-1") is None
    assert task.payload_extension is None


@pytest.mark.asyncio
async def test_a_run_of_another_agent_never_asks():
    task = _task({"sso_fetch_key": "forged"}, agent_id="agent-other")
    request = AsyncMock(return_value={"sso_fetch_key": "fk"})
    with patch(MAKE_REQUEST, request):
        assert await run_fetch.take_run_fetch_key(task, object(), "agent-1") is None
    request.assert_not_awaited()
    assert task.payload_extension == {}


@pytest.mark.asyncio
async def test_the_taken_credential_rides_the_mcp_token_request(monkeypatch):
    monkeypatch.setenv(run_fetch.AGENT_POD_KEY_ENV, "pod-key")
    from xpander_sdk.modules.backend.utils.mcp_oauth import _run_fetch_headers

    task = _task()
    with patch(MAKE_REQUEST, AsyncMock(return_value={"sso_fetch_key": "fk"})):
        await run_fetch.take_run_fetch_key(task, object(), "agent-1")
    assert _run_fetch_headers(task) == {"x-xpander-sso-fetch": "fk"}


@pytest.mark.asyncio
async def test_the_invoke_caller_never_gets_the_credential_back_in_the_task(monkeypatch):
    monkeypatch.setenv(run_fetch.AGENT_POD_KEY_ENV, "pod-key")
    from xpander_sdk.models.configuration import Configuration
    from xpander_sdk.modules.backend.utils.mcp_oauth import _run_fetch_headers
    from xpander_sdk.modules.tasks.sub_modules.task import Task

    task = Task(
        id="task-invoke",
        agent_id="agent-1",
        organization_id="org-1",
        input={"text": "hi"},
        created_at="2026-12-20T00:00:00Z",
        payload_extension={"media_caps": {"a": 1}},
        configuration=Configuration(api_key="k", organization_id="org-1", base_url="http://controller"),
    )
    with patch(MAKE_REQUEST, AsyncMock(return_value={"sso_fetch_key": "fk"})):
        await run_fetch.take_run_fetch_key(task, object(), "agent-1")
    assert _run_fetch_headers(task) == {"x-xpander-sso-fetch": "fk"}
    # the final /invoke event and the JSON answer are this dump
    assert "fk" not in str(task.model_dump_safe(exclude={"configuration"}))
    assert "fk" not in task.model_dump_json(exclude={"configuration"})
