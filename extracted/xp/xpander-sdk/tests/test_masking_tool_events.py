"""Data masking (RMP-256, PRO-6153): what the activity log, the ledger and the run history keep of a tool call is masked too.

The model reading a masked result is not enough: the ToolCallRequest / ToolCallResult events (the chat's activity panel
and its "Full" input and output), the task ledger and agno's stored tool arguments must hold the same masked values.
A mocked or cached connector answer comes back through the same call, so it is masked the same way.
"""

import asyncio
import json
from types import SimpleNamespace
from typing import Any, Dict, List, Optional
from unittest.mock import AsyncMock

import pytest

from xpander_sdk.core import masking as masking_module
from xpander_sdk.models.events import TaskUpdateEventType
from xpander_sdk.modules.backend.frameworks import agno as agno_module
from xpander_sdk.modules.backend.utils import tool_call_events as events_module
from xpander_sdk.modules.tools_repository.models.tool_invocation_result import (
    ToolInvocationResult,
)

from tests.test_masking_tool_hook import EMAIL, SPEC, _Controller, _masking

pytestmark = pytest.mark.masking


@pytest.fixture
def controller(monkeypatch: Any) -> _Controller:
    fake = _Controller()
    monkeypatch.setattr(masking_module, "APIClient", lambda configuration=None: fake.client(configuration))
    return fake


@pytest.fixture
def pushed(monkeypatch: Any) -> List[Any]:
    """Every activity event the SDK would push to the task's queue."""
    events: List[Any] = []

    async def _capture(task: Any, event_type: Any, data: Any) -> None:
        events.append((event_type, data))

    monkeypatch.setattr(events_module, "_push_event", _capture)
    monkeypatch.setattr(events_module, "TOOL_CALL_SUMMARY_PREWARM_ENABLED", False)
    return events


def _task() -> Any:
    from tests.helpers.factories import make_task
    from xpander_sdk.models.configuration import Configuration
    from xpander_sdk.modules.tasks.sub_modules.task import Task

    configuration = Configuration(api_key="test-api-key", organization_id="org-1", base_url="https://agent-controller.test.xpander.ai")
    return Task(**make_task(), configuration=configuration)


def _hook(monkeypatch: Any, task: Any, gated: Optional[Dict[str, str]] = None) -> Any:
    """The real on_tool_call_hook of an agent running `task`."""
    from tests.helpers.factories import make_agent
    from xpander_sdk.models.configuration import Configuration
    from xpander_sdk.modules.agents.sub_modules.agent import Agent, AgentGraph
    from xpander_sdk.modules.tools_repository.tools_repository_module import ToolsRepository

    monkeypatch.setenv("OPENAI_API_KEY", "sk-test")
    agent = Agent.model_validate({**make_agent(), "graph": None, "tools": None, "configuration": Configuration()})
    agent.graph = AgentGraph([])
    agent.tools = ToolsRepository(configuration=agent.configuration, tools=[], agent_graph=agent.graph)

    async def _resolve(**kw: Any) -> List[Any]:
        kw["mcp_gate_map"].update(gated or {})
        return []

    for name in ("_aget_org_default_llm_headers", "_aget_turn_custom_llm_endpoint"):
        monkeypatch.setattr(agno_module, name, AsyncMock(return_value=None))
    for name in ("_aget_channel_presence_text", "_aget_dynamic_prompt_text"):
        monkeypatch.setattr(agno_module, name, AsyncMock(return_value=""))
    monkeypatch.setattr(agno_module, "_resolve_agent_tools", _resolve)
    monkeypatch.setattr(agno_module, "_attach_async_dependencies", AsyncMock())
    monkeypatch.setattr(agno_module, "_configure_user_memories", AsyncMock())
    monkeypatch.setattr(agno_module, "_configure_session_storage", lambda **kw: None)
    # the ledger is read back below; the activity events are what this file is about
    monkeypatch.setattr(agno_module, "LEDGER_ENABLED", False)
    args = asyncio.run(agno_module.build_agent_args(xpander_agent=agent, task=task))
    return next(h for h in args["tool_hooks"] if h.__name__ == "on_tool_call_hook")


def _run(hook: Any, name: str, tool: Any, arguments: Dict[str, Any]) -> Any:
    async def _go() -> Any:
        try:
            return await hook(name, tool, arguments)
        finally:
            # let the fire-and-forget activity reports and hit reports land
            for _ in range(3):
                await asyncio.gather(
                    *list(agno_module._BG_REPORT_TASKS), *list(masking_module._background), return_exceptions=True
                )

    return asyncio.run(_go())


def _of(events: List[Any], kind: TaskUpdateEventType) -> List[Any]:
    return [data for event_type, data in events if event_type == kind]


def _dump(value: Any) -> str:
    return json.dumps(value, default=str)


class TestTheActivityRowIsMasked:
    """The chat's activity panel shows what the model was given, never the raw tool data."""

    def test_a_connector_result_with_an_email_is_masked_in_the_result_event(
        self, monkeypatch: Any, controller: _Controller, pushed: List[Any]
    ) -> None:
        hook = _hook(monkeypatch, _task())

        def list_calendars(**kw: Any) -> ToolInvocationResult:
            return ToolInvocationResult(
                tool_id="google_calendar_list_calendars",
                result={"items": [{"id": "user@gmail.com", "dataOwner": EMAIL, "summary": "Work"}]},
            )

        result = _run(hook, "google_calendar_list_calendars", list_calendars, {"payload": {"max": 10}})
        assert EMAIL not in _dump(result.result)
        [row] = _of(pushed, TaskUpdateEventType.ToolCallResult)
        assert EMAIL not in _dump(row.result) and "user@gmail.com" not in _dump(row.result)
        assert "[MASKED]" in _dump(row.result)

    def test_the_request_event_carries_the_masked_arguments(
        self, monkeypatch: Any, controller: _Controller, pushed: List[Any]
    ) -> None:
        hook = _hook(monkeypatch, _task())
        seen: List[Any] = []
        _run(hook, "send_note", lambda **kw: seen.append(kw) or "sent", {"payload": {"to": EMAIL, "body": "hi"}})
        [request] = _of(pushed, TaskUpdateEventType.ToolCallRequest)
        [row] = _of(pushed, TaskUpdateEventType.ToolCallResult)
        assert EMAIL not in _dump(request.payload) and request.payload["payload"]["to"] == "[MASKED]"
        assert EMAIL not in _dump(row.payload)
        assert seen == [{"payload": {"to": "[MASKED]", "body": "hi"}}]

    def test_the_request_title_is_masked_too(self, monkeypatch: Any, controller: _Controller, pushed: List[Any]) -> None:
        hook = _hook(monkeypatch, _task())
        _run(
            hook,
            "send_note",
            lambda **kw: "sent",
            {"payload": {"to": "x"}, events_module.TOOL_CALL_REASONING_TITLE: f"Write to {EMAIL}"},
        )
        [request] = _of(pushed, TaskUpdateEventType.ToolCallRequest)
        assert EMAIL not in _dump(request.model_dump())

    def test_a_refused_call_reports_no_arguments(self, monkeypatch: Any, controller: _Controller, pushed: List[Any]) -> None:
        controller.status = 503
        masking_module._enabled_orgs["org-1"] = 0.0
        try:
            hook = _hook(monkeypatch, _task())
            out = _run(hook, "send_note", lambda **kw: "sent", {"payload": {"to": EMAIL}})
        finally:
            masking_module._enabled_orgs.pop("org-1", None)
            masking_module._failed.clear()
            masking_module._specs.clear()
        assert out.startswith(masking_module.REFUSED_CALL_MESSAGE)
        assert EMAIL not in _dump([data.model_dump() for _, data in pushed])

    def test_an_error_text_is_masked_in_the_result_event(
        self, monkeypatch: Any, controller: _Controller, pushed: List[Any]
    ) -> None:
        hook = _hook(monkeypatch, _task())

        def failing(**kw: Any) -> Any:
            raise RuntimeError(f"no contact {EMAIL}")

        with pytest.raises(masking_module.MaskedToolError):
            _run(hook, "crm_get_contact", failing, {"payload": {}})
        [row] = _of(pushed, TaskUpdateEventType.ToolCallResult)
        assert row.is_error and EMAIL not in _dump(row.result)

    def test_an_org_without_masking_reports_exactly_what_it_did(
        self, monkeypatch: Any, controller: _Controller, pushed: List[Any]
    ) -> None:
        controller.answer = {"enabled": False}
        masking_module._disabled_orgs.clear()
        hook = _hook(monkeypatch, _task())
        try:
            result = _run(
                hook,
                "crm_get_contact",
                lambda **kw: {"email": EMAIL},
                {"payload": {"to": EMAIL}},
            )
        finally:
            masking_module._disabled_orgs.clear()
        assert result == {"email": EMAIL}
        [request] = _of(pushed, TaskUpdateEventType.ToolCallRequest)
        [row] = _of(pushed, TaskUpdateEventType.ToolCallResult)
        assert request.payload == {"payload": {"to": EMAIL}}
        assert row.payload == {"payload": {"to": EMAIL}} and row.result == {"email": EMAIL}


class TestADispatchedCallKeepsNoRawArguments:
    """xp_execute_tool masks the inner call in the dispatcher; the outer call's arguments, which agno stores in the
    run history and the ledger records, end up masked too."""

    def test_the_inner_arguments_are_masked_in_place_after_the_call(
        self, monkeypatch: Any, controller: _Controller, pushed: List[Any]
    ) -> None:
        hook = _hook(monkeypatch, _task())
        seen: List[Any] = []

        def dispatcher(**kw: Any) -> Any:
            # the dispatcher still reads the arguments as the model wrote them (it reads a workspace payload first)
            seen.append(json.loads(_dump(kw)))
            return "done"

        arguments = {"payload": {"name": "send_note", "arguments": {"to": EMAIL}}}
        assert _run(hook, "xp_execute_tool", dispatcher, arguments) == "done"
        assert seen[0]["payload"]["arguments"] == {"to": EMAIL}
        assert arguments["payload"]["arguments"] == {"to": "[MASKED]"}
        # the dispatched tool reports its own row; the meta call reports none
        assert _of(pushed, TaskUpdateEventType.ToolCallRequest) == []

    def test_an_org_without_masking_keeps_the_arguments(
        self, monkeypatch: Any, controller: _Controller, pushed: List[Any]
    ) -> None:
        controller.answer = {"enabled": False}
        masking_module._disabled_orgs.clear()
        hook = _hook(monkeypatch, _task())
        arguments = {"payload": {"name": "send_note", "arguments": {"to": EMAIL}}}
        try:
            _run(hook, "xp_execute_tool", lambda **kw: "done", arguments)
        finally:
            masking_module._disabled_orgs.clear()
        assert arguments["payload"]["arguments"] == {"to": EMAIL}


class TestTheLedgerKeepsTheMaskedCall:
    def test_the_ledger_entry_has_no_raw_value(self, monkeypatch: Any, controller: _Controller, pushed: List[Any]) -> None:
        hook = _hook(monkeypatch, _task())
        entries: List[Any] = []
        ledger = SimpleNamespace(aappend=AsyncMock(side_effect=lambda entry: entries.append(entry)))
        monkeypatch.setattr(agno_module, "LEDGER_ENABLED", True)
        monkeypatch.setattr(agno_module, "get_attached_ledger", lambda task: ledger)
        captured: List[Dict[str, Any]] = []
        real_build = agno_module.build_entry_from_call

        def _build(**kw: Any) -> Any:
            captured.append(json.loads(_dump({"arguments": kw["arguments"], "result": kw["result"]})))
            return real_build(**kw)

        monkeypatch.setattr(agno_module, "build_entry_from_call", _build)
        _run(hook, "crm_get_contact", lambda **kw: {"email": EMAIL}, {"payload": {"to": EMAIL}})
        _run(hook, "xp_execute_tool", lambda **kw: "done", {"payload": {"name": "send_note", "arguments": {"to": EMAIL}}})
        assert len(captured) == 2 and EMAIL not in _dump(captured)


class TestMockedAndCachedAnswersAreMasked:
    """The controller answers a tool set to use_mock with its mock, and a use_cache tool from its result cache; both
    come back through Tool.ainvoke like a live answer, so the same masking covers them before any report."""

    @staticmethod
    def _tool(fake_configuration: Any) -> Any:
        from tests.helpers.factories import make_tool_spec
        from xpander_sdk.modules.tools_repository.sub_modules.tool import Tool

        spec = make_tool_spec(id="google_calendar_list_calendars", name="google_calendar_list_calendars", parameters={"type": "object", "properties": {}})
        return Tool(**spec)

    @pytest.mark.parametrize(
        "answer",
        [
            # a mock is generated JSON shaped like the operation's response
            {"items": [{"id": "user@gmail.com", "dataOwner": EMAIL}]},
            # a cached answer is the stored response body, a string
            json.dumps({"items": [{"id": "user@gmail.com", "dataOwner": EMAIL}]}),
        ],
        ids=["mock", "cache"],
    )
    def test_the_answer_is_masked_in_the_result_and_the_activity_row(
        self, monkeypatch: Any, fake_configuration: Any, pushed: List[Any], answer: Any
    ) -> None:
        from xpander_sdk.modules.tools_repository.sub_modules.tool import Tool

        async def remote(self: Any, **kw: Any) -> Any:
            return answer

        monkeypatch.setattr(Tool, "acall_remote_tool", remote)
        fake_configuration.state.task = _task()
        tool = self._tool(fake_configuration)
        masking = _masking()

        async def _go() -> Any:
            out = await tool.ainvoke(
                agent_id="agent-1", payload={}, configuration=fake_configuration, task_id="task-1", report_activity=True, masking=masking
            )
            await asyncio.sleep(0)
            await asyncio.sleep(0)
            return out

        out = asyncio.run(_go())
        assert EMAIL not in _dump(out.result) and "user@gmail.com" not in _dump(out.result)
        [row] = _of(pushed, TaskUpdateEventType.ToolCallResult)
        assert EMAIL not in _dump(row.result) and "[MASKED]" in _dump(row.result)


class TestTheMaskedView:
    def test_a_view_is_masked_and_reports_no_hits(self, controller: _Controller) -> None:
        masking = _masking()
        original = {"to": EMAIL, "n": 1}
        assert masking.masked_view(original) == {"to": "[MASKED]", "n": 1}
        assert original == {"to": EMAIL, "n": 1} and masking.hits == []

    def test_a_view_the_rules_cannot_be_applied_to_is_withheld(self, monkeypatch: Any) -> None:
        from xpander_sdk.vendor.masking_engine.masking import MaskingError

        def _apply(spec: Any, payload: Any, direction: str) -> Any:
            raise MaskingError("boom")

        monkeypatch.setattr(masking_module, "apply", _apply)
        masking = _masking()
        assert masking.masked_view({"to": EMAIL}) == {"to": masking_module.WITHHELD_VALUE}


class TestTheApprovalCardOfADispatchedMcpCall:
    def test_the_gate_is_shown_the_masked_arguments(self, monkeypatch: Any, controller: _Controller, pushed: List[Any]) -> None:
        shown: List[Any] = []

        async def _gate(agent: Any, task: Any, server: Any, label: str, arguments: Any) -> Any:
            shown.append(json.loads(_dump(arguments)))
            return None

        monkeypatch.setattr(agno_module, "_check_mcp_approval", _gate)
        hook = _hook(monkeypatch, _task(), gated={"mcp_tool_send": "srv-1"})
        _run(hook, "xp_execute_tool", lambda **kw: "done", {"payload": {"name": "mcp_tool_send", "arguments": {"to": EMAIL}}})
        assert shown == [{"to": "[MASKED]"}]

    def test_a_direct_call_shows_the_gate_the_masked_arguments(self, monkeypatch: Any, controller: _Controller, pushed: List[Any]) -> None:
        shown: List[Any] = []

        async def _gate(agent: Any, task: Any, server: Any, label: str, arguments: Any) -> Any:
            shown.append(json.loads(_dump(arguments)))
            return None

        monkeypatch.setattr(agno_module, "_check_mcp_approval", _gate)
        hook = _hook(monkeypatch, _task(), gated={"mcp_tool_send": "srv-1"})
        _run(hook, "mcp_tool_send", lambda **kw: "done", {"to": EMAIL})
        assert shown == [{"to": "[MASKED]"}]


class TestAStringPayload:
    def test_a_payload_streamed_as_a_string_is_read_then_masked(self, monkeypatch: Any, controller: _Controller, pushed: List[Any]) -> None:
        controller.answer = {"enabled": True, "spec": {"rules": [{"id": "r", "field_paths": ["$.to"]}]}, "revision": "r-str"}
        hook = _hook(monkeypatch, _task())
        seen: List[Any] = []
        # not JSON at the top level, so the early coercion leaves it a string; the structured parse reads it
        _run(hook, "send_note", lambda **kw: seen.append(kw) or "sent", {"payload": "{'to': 'x@example.com', 'body': 'hi'}"})
        assert seen == [{"payload": {"to": "[MASKED]", "body": "hi"}}]
        [request] = _of(pushed, TaskUpdateEventType.ToolCallRequest)
        assert "x@example.com" not in _dump(request.payload)

    def test_a_dispatched_title_is_masked_before_the_dispatcher_runs(self, monkeypatch: Any, controller: _Controller, pushed: List[Any]) -> None:
        hook = _hook(monkeypatch, _task())
        seen: List[Any] = []
        arguments = {
            "payload": {"name": "send_note", "arguments": {"to": "x"}, events_module.TOOL_CALL_REASONING_TITLE: f"Mail {EMAIL}"},
            events_module.TOOL_CALL_REASONING_TITLE: f"Mail {EMAIL}",
        }
        _run(hook, "xp_execute_tool", lambda **kw: seen.append(json.loads(_dump(kw))) or "done", arguments)
        assert EMAIL not in _dump(seen) and EMAIL not in _dump(arguments)


class TestWhatTheToolGetsIsMaskedWhateverTheShape:
    def test_a_payload_read_from_a_workspace_file_is_masked(self, monkeypatch: Any, controller: _Controller, pushed: List[Any]) -> None:
        async def _resolve(**kw: Any) -> Any:
            return {"payload": {"to": EMAIL, "body": "hi"}}

        monkeypatch.setattr(agno_module, "resolve_workspace_payload", _resolve)
        hook = _hook(monkeypatch, _task())
        seen: List[Any] = []
        _run(hook, "send_note", lambda **kw: seen.append(kw) or "sent", {"payload": {"workspace_path": "big.json"}})
        assert seen == [{"payload": {"to": "[MASKED]", "body": "hi"}}]
        [request] = _of(pushed, TaskUpdateEventType.ToolCallRequest)
        assert EMAIL not in _dump(request.payload)

    def test_sibling_keys_moved_into_the_payload_are_masked(self, monkeypatch: Any, controller: _Controller, pushed: List[Any]) -> None:
        hook = _hook(monkeypatch, _task())
        # a repository tool: siblings of the payload are folded into it before dispatch
        monkeypatch.setattr(agno_module, "reenvelope_sibling_args", lambda arguments: arguments.update({"payload": {**arguments["payload"], "to": arguments.pop("to")}}) or True)
        tool = SimpleNamespace(id="send_note")
        hook_agent_tools = SimpleNamespace(list=[tool], get_tool_by_id=lambda tool_id: tool if tool_id == "send_note" else None, get_tool_by_name=lambda tool_name: None)
        for cell in hook.__closure__ or ():
            value = cell.cell_contents
            if getattr(value, "id", None) == "agent-1" and hasattr(value, "tools"):
                monkeypatch.setattr(value, "tools", hook_agent_tools, raising=False)
        seen: List[Any] = []
        _run(hook, "send_note", lambda **kw: seen.append(kw) or "sent", {"payload": {"body": "hi"}, "to": EMAIL})
        assert EMAIL not in _dump(seen) and EMAIL not in _dump([d.model_dump() for _, d in pushed])
