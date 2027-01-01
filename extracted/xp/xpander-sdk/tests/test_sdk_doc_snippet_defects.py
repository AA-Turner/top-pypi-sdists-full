"""Defects the docs snippets hit: KB delete body, OpenAI Agents tools, Task repr, unknown tool id, early stream exit."""

from __future__ import annotations

import json
from contextlib import asynccontextmanager
from types import SimpleNamespace
from unittest.mock import patch

import httpx
import pytest

from tests.helpers.factories import make_task
from tests.helpers.sse_mocks import FakeSSE


@pytest.mark.asyncio
async def test_delete_sends_its_json_body(fake_configuration):
    from xpander_sdk.core.xpander_api_client import APIClient

    seen = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        return httpx.Response(200, json={"ok": True})

    real = httpx.AsyncClient
    with patch("xpander_sdk.core.xpander_api_client.httpx.AsyncClient", lambda *a, **kw: real(transport=httpx.MockTransport(handler))):
        await APIClient(configuration=fake_configuration).make_request(path="/kb/1/documents", method="DELETE", payload=["d1", "d2"])

    assert seen[0].method == "DELETE"
    assert json.loads(seen[0].content) == ["d1", "d2"]


def _xp_tool(tool_id: str, configuration):
    from xpander_sdk.modules.tools_repository.sub_modules.tool import Tool

    return Tool(
        configuration=configuration, id=tool_id, name=tool_id, method="POST", path="/x", description="d",
        parameters={"type": "object", "properties": {"body_params": {"type": "object", "additionalProperties": True}}, "additionalProperties": False},
    )


def test_openai_agents_tools_accept_xpander_schemas(fake_configuration):
    from xpander_sdk.utils.tools import get_openai_agents_sdk_tools

    agent = SimpleNamespace(
        tools=SimpleNamespace(list=[_xp_tool("t1", fake_configuration), _xp_tool("t2", fake_configuration)]),
        configuration=SimpleNamespace(state=SimpleNamespace(task=None)), id="a1", version=1,
    )
    tools = get_openai_agents_sdk_tools(agent)

    assert [t.name for t in tools] == ["t1", "t2"]
    assert all(t.strict_json_schema is False for t in tools)


def test_task_repr_with_its_running_state_does_not_recurse(fake_configuration):
    from xpander_sdk.modules.tasks.sub_modules.task import Task

    task = Task(**make_task(), configuration=fake_configuration)
    fake_configuration.state.task = task

    text = repr(task)

    assert "task-1" in text
    assert "test-api-key" not in text


@pytest.mark.asyncio
async def test_unknown_tool_id_is_a_not_found(mock_api_client, fake_configuration):
    from xpander_sdk.exceptions.module_exception import ModuleException
    from xpander_sdk.modules.tools_repository.tools_repository_module import ToolsRepository

    response = httpx.Response(404, json={"detail": "not found"}, request=httpx.Request("GET", "https://x/tools/c_op"))
    mock_api_client(
        "xpander_sdk.modules.tools_repository.tools_repository_module.APIClient",
        side_effect=httpx.HTTPStatusError("404", request=response.request, response=response),
    )
    repo = ToolsRepository(configuration=fake_configuration)

    with pytest.raises(ModuleException) as err:
        await repo.aload_tool_by_id("c_op")
    assert err.value.status_code == 404


@pytest.mark.asyncio
async def test_tool_id_without_operation_is_a_clear_error(fake_configuration):
    from xpander_sdk.exceptions.module_exception import ModuleException
    from xpander_sdk.modules.tools_repository.tools_repository_module import ToolsRepository

    with pytest.raises(ModuleException) as err:
        await ToolsRepository(configuration=fake_configuration).aload_tool_by_id("does-not-exist")
    assert err.value.status_code == 400


@pytest.mark.asyncio
async def test_body_without_a_tool_is_a_not_found(mock_api_client, fake_configuration):
    from xpander_sdk.exceptions.module_exception import ModuleException
    from xpander_sdk.modules.tools_repository.tools_repository_module import ToolsRepository

    mock_api_client("xpander_sdk.modules.tools_repository.tools_repository_module.APIClient", return_value={"detail": "no tool"})

    with pytest.raises(ModuleException) as err:
        await ToolsRepository(configuration=fake_configuration).aload_tool_by_id("c_op")
    assert err.value.status_code == 404


@pytest.mark.asyncio
async def test_breaking_out_of_events_closes_the_stream_once(fake_configuration):
    from xpander_sdk.modules.tasks.sub_modules import task as task_mod
    from xpander_sdk.modules.tasks.sub_modules.task import Task

    closed = []

    class Source:
        async def aiter_sse(self):
            try:
                for i in range(5):
                    yield FakeSSE.from_payload({"type": "chunk", "task_id": "task-1", "organization_id": "org-1", "time": "2026-01-01T00:00:00Z", "data": str(i)})
            finally:
                closed.append(True)

    @asynccontextmanager
    async def fake_connect(*_a, **_kw):
        yield Source()

    task = Task(**make_task(events_streaming=True), configuration=fake_configuration)
    with patch.object(task_mod, "aconnect_sse", fake_connect):
        events = task.aevents()
        async for _ in events:
            break
        await events.aclose()

    assert closed == [True]
