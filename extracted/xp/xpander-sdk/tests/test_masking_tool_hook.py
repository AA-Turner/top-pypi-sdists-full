"""Data masking in the tool hook (RMP-256): every tool's arguments and result, fail closed, no cost when off."""

import asyncio
import json
from pathlib import Path
from types import SimpleNamespace
from typing import Any, Dict, List, Optional
from unittest.mock import AsyncMock

import httpx
import pytest

from xpander_sdk.core import masking as masking_module
from xpander_sdk.modules.backend.frameworks import agno as agno_module
from xpander_sdk.modules.tools_repository.models.tool_invocation_result import (
    ToolInvocationResult,
)
from xpander_sdk.vendor.masking_engine.masking import MaskingError

pytestmark = pytest.mark.masking

SPEC = {
    "version": 1,
    "rules": [
        {"id": "no-emails", "entity_types": ["EMAIL_ADDRESS"]},
        {"id": "no-ssn", "field_paths": ["$..ssn"]},
    ],
}
EMAIL = "dana@example.com"


class _Controller:
    """APIClient stand-in: answers the effective-spec read and records hit reports."""

    def __init__(self, answer: Any = None, status: Optional[int] = None, detail: str = "down") -> None:
        self.answer = answer if answer is not None else {"enabled": True, "spec": SPEC, "revision": "rev-1"}
        self.status = status
        self.detail = detail
        self.reads: List[Dict[str, Any]] = []
        self.hits: List[Dict[str, Any]] = []

    def client(self, configuration: Any = None) -> Any:
        controller = self

        class _Client:
            async def make_request(self, path: str, method: str = "GET", payload: Any = None, query: Any = None, **_: Any) -> Any:
                if path == masking_module.HITS_PATH:
                    controller.hits.append(payload)
                    return {"recorded": len(payload["hits"])}
                controller.reads.append(dict(query or {}))
                if controller.status is not None:
                    request = httpx.Request("GET", "https://controller.test" + path)
                    response = httpx.Response(controller.status, json={"detail": controller.detail}, request=request)
                    raise httpx.HTTPStatusError("error", request=request, response=response)
                return controller.answer

        return _Client()


@pytest.fixture
def controller(monkeypatch: Any) -> _Controller:
    fake = _Controller()
    monkeypatch.setattr(masking_module, "APIClient", lambda configuration=None: fake.client(configuration))
    return fake


def _hook(monkeypatch: Any) -> Any:
    """The real on_tool_call_hook for an agent whose MCP toolkit (graph item srv-1) lists mcp_tool_search."""
    from tests.helpers.factories import make_agent
    from xpander_sdk.models.configuration import Configuration
    from xpander_sdk.modules.agents.sub_modules.agent import Agent, AgentGraph
    from xpander_sdk.modules.tools_repository.tools_repository_module import ToolsRepository

    monkeypatch.setenv("OPENAI_API_KEY", "sk-test")
    agent = Agent.model_validate({**make_agent(), "graph": None, "tools": None, "configuration": Configuration()})
    agent.graph = AgentGraph([])
    agent.tools = ToolsRepository(configuration=agent.configuration, tools=[], agent_graph=agent.graph)
    toolkit = SimpleNamespace(name="search", functions={"mcp_tool_search": object()})

    async def _resolve(**kw: Any) -> List[Any]:
        kw["mcp_repo_toolkits"].append((toolkit, "srv-1"))
        return [toolkit]

    for name in ("_aget_org_default_llm_headers", "_aget_turn_custom_llm_endpoint"):
        monkeypatch.setattr(agno_module, name, AsyncMock(return_value=None))
    for name in ("_aget_channel_presence_text", "_aget_dynamic_prompt_text"):
        monkeypatch.setattr(agno_module, name, AsyncMock(return_value=""))
    monkeypatch.setattr(agno_module, "_resolve_agent_tools", _resolve)
    monkeypatch.setattr(agno_module, "_check_mcp_repo", AsyncMock(return_value=None))
    monkeypatch.setattr(agno_module, "_attach_async_dependencies", AsyncMock())
    monkeypatch.setattr(agno_module, "_configure_user_memories", AsyncMock())
    monkeypatch.setattr(agno_module, "_configure_session_storage", lambda **kw: None)
    args = asyncio.run(agno_module.build_agent_args(xpander_agent=agent, task=None))
    return next(h for h in args["tool_hooks"] if h.__name__ == "on_tool_call_hook")


def _run(hook: Any, name: str, tool: Any, arguments: Dict[str, Any]) -> Any:
    async def _go() -> Any:
        result = await hook(name, tool, arguments)
        # let the fire-and-forget hit reports land
        await asyncio.gather(*list(masking_module._background), return_exceptions=True)
        return result

    return asyncio.run(_go())


class TestEveryToolFamilyIsMasked:
    def test_a_connector_result_is_masked(self, monkeypatch: Any, controller: _Controller) -> None:
        hook = _hook(monkeypatch)

        def connector(**kw: Any) -> ToolInvocationResult:
            return ToolInvocationResult(tool_id="crm_get_contact", result={"email": EMAIL, "ssn": "123", "name": "Dana"})

        result = _run(hook, "crm_get_contact", connector, {"payload": {"id": "c1"}})
        body = result.result if isinstance(result.result, dict) else json.loads(result.result)
        assert body == {"email": "[MASKED]", "ssn": "[MASKED]", "name": "Dana"}
        assert controller.reads[0]["tool_id"] == "crm_get_contact" and "mcp_server_id" not in controller.reads[0]

    def test_an_mcp_result_is_masked_and_scoped_to_its_server(self, monkeypatch: Any, controller: _Controller) -> None:
        hook = _hook(monkeypatch)
        result = _run(hook, "mcp_tool_search", lambda **kw: SimpleNamespace(content=f"found {EMAIL}"), {"q": "dana"})
        assert result.content == "found [MASKED]"
        # an MCP tool is never scoped as a connector tool
        assert "tool_id" not in controller.reads[0]

    def test_a_custom_function_result_is_masked(self, monkeypatch: Any, controller: _Controller) -> None:
        hook = _hook(monkeypatch)
        result = _run(hook, "lookup_customer", lambda **kw: json.dumps({"contact": EMAIL}), {"name": "Dana"})
        assert json.loads(result) == {"contact": "[MASKED]"}

    def test_the_arguments_are_masked_before_the_tool_sees_them(self, monkeypatch: Any, controller: _Controller) -> None:
        hook = _hook(monkeypatch)
        seen: List[Dict[str, Any]] = []
        _run(hook, "send_note", lambda **kw: seen.append(kw) or "sent", {"to": EMAIL, "body": "hi"})
        assert seen == [{"to": "[MASKED]", "body": "hi"}]

    def test_a_dispatched_call_hands_its_masking_to_the_dispatcher(self, monkeypatch: Any, controller: _Controller) -> None:
        hook = _hook(monkeypatch)
        seen: List[Any] = []

        def dispatcher(**kw: Any) -> Any:
            seen.append(masking_module.dispatch_masking.get())
            return "done"

        arguments = {"payload": {"name": "send_note", "arguments": {"to": EMAIL}}}
        assert _run(hook, "xp_execute_tool", dispatcher, arguments) == "done"
        assert seen[0] is not None and seen[0].tool_name == "send_note"
        assert controller.reads[0]["tool_id"] == "send_note"
        # the dispatcher masks the inner arguments (it reads the workspace payload first); the record the hook keeps
        # of the call is masked in place once it returns
        assert arguments["payload"]["arguments"] == {"to": "[MASKED]"}
        assert masking_module.dispatch_masking.get() is None

    def test_the_payload_is_the_root_on_every_path(self, monkeypatch: Any, controller: _Controller) -> None:
        controller.answer = {"enabled": True, "spec": {"rules": [{"id": "r", "field_paths": ["$.email"]}]}, "revision": "r2"}
        hook = _hook(monkeypatch)
        seen: List[Any] = []
        _run(hook, "send_note", lambda **kw: seen.append(kw) or "ok", {"payload": {"email": EMAIL}})
        assert seen == [{"payload": {"email": "[MASKED]"}}]

    def test_the_sdk_own_tools_are_not_masked(self, monkeypatch: Any, controller: _Controller) -> None:
        hook = _hook(monkeypatch)
        result = _run(hook, "xpget_current_task_id", lambda **kw: EMAIL, {})
        assert result == EMAIL and controller.reads == []


class TestShapes:
    def test_a_result_with_dates_and_ids_is_masked_not_withheld(self, monkeypatch: Any, controller: _Controller) -> None:
        import datetime
        import uuid

        hook = _hook(monkeypatch)
        row = {"email": EMAIL, "at": datetime.datetime(2026, 1, 1), "id": uuid.uuid4()}
        result = _run(hook, "crm_get_contact", lambda **kw: row, {})
        assert result["email"] == "[MASKED]" and result["at"] == "2026-01-01T00:00:00"

    def test_a_result_with_nothing_to_mask_keeps_its_type(self, monkeypatch: Any, controller: _Controller) -> None:
        import datetime

        hook = _hook(monkeypatch)
        row = {"at": datetime.datetime(2026, 1, 1)}
        assert _run(hook, "crm_get_contact", lambda **kw: row, {}) == row

    def test_a_failed_call_has_its_error_text_masked(self, monkeypatch: Any, controller: _Controller) -> None:
        hook = _hook(monkeypatch)

        def failing(**kw: Any) -> Any:
            raise RuntimeError(f"no contact {EMAIL}")

        with pytest.raises(masking_module.MaskedToolError) as raised:
            _run(hook, "crm_get_contact", failing, {})
        assert EMAIL not in str(raised.value) and "[MASKED]" in str(raised.value)

    def test_a_failed_call_with_nothing_to_mask_raises_as_it_was(self, monkeypatch: Any, controller: _Controller) -> None:
        hook = _hook(monkeypatch)

        def failing(**kw: Any) -> Any:
            raise KeyError("gone")

        with pytest.raises(KeyError):
            _run(hook, "crm_get_contact", failing, {})


class TestWhichToolsAreTheAgents:
    def test_an_agent_tool_named_like_an_sdk_tool_is_masked(self) -> None:
        tools = SimpleNamespace(
            get_tool_by_id=lambda tool_id: object() if tool_id == "xplore_customers" else None,
            get_tool_by_name=lambda tool_name: None,
        )
        agent = SimpleNamespace(tools=tools)
        assert agno_module._is_agent_tool(agent, "xplore_customers", None)
        assert not agno_module._is_agent_tool(agent, "xpworkspace-bash", None)
        assert agno_module._is_agent_tool(agent, "mcp_tool_x", None)


def _masking(spec: Optional[Dict[str, Any]] = None) -> Any:
    from xpander_sdk.vendor.masking_engine.masking import MaskingSpec

    return masking_module.ToolCallMasking(
        configuration=SimpleNamespace(organization_id="org-1"),
        agent_id="agent-1",
        task_id=None,
        tool_name="send_note",
        tool_id="send_note",
        mcp_server_id=None,
        spec=MaskingSpec.model_validate(spec or SPEC),
        revision="rev-1",
    )


class TestTheDispatcher:
    """xp_execute_tool runs the inner tool itself; it masks with the hook's masking before reporting or saving."""

    @staticmethod
    def _repo(fake_configuration: Any, proxies: Any = ()) -> Any:
        from tests.helpers.factories import make_tool_spec
        from xpander_sdk import ToolsRepository
        from xpander_sdk.modules.tools_repository.sub_modules.tool import Tool

        spec = make_tool_spec(id="send_note", name="send_note", parameters={"type": "object", "properties": {}})
        repo = ToolsRepository(configuration=fake_configuration, tools=[Tool(**spec)], is_async=True)
        fake_configuration.state.agent = SimpleNamespace(id="agent-1", version=None, use_dynamic_tools=True, workspace_tools_enabled=True)
        repo._dynamic_mcp_proxies.extend(proxies)
        return repo

    def _execute(self, monkeypatch: Any, repo: Any, data: Dict[str, Any], masking: Any = None) -> Any:
        from xpander_sdk.modules.tools_repository.sub_modules import dynamic_tools as dt

        async def _go() -> Any:
            token = masking_module.dispatch_masking.set(masking or _masking())
            try:
                return await dt._execute_impl(repo, data, {data["name"]})
            finally:
                masking_module.dispatch_masking.reset(token)

        return asyncio.run(_go())

    def test_a_connector_is_masked_both_ways_and_saved_masked(self, monkeypatch: Any, fake_configuration: Any) -> None:
        from xpander_sdk.modules.tools_repository.sub_modules import dynamic_tools as dt
        from xpander_sdk.modules.tools_repository.sub_modules.tool import Tool

        sent: List[Any] = []
        saved: List[Any] = []

        async def remote(self: Any, **kw: Any) -> Any:
            sent.append(kw["payload"])
            return {"reply": EMAIL}

        async def save(**kw: Any) -> Any:
            saved.append(kw["result"])
            return kw["result"]

        monkeypatch.setattr(Tool, "acall_remote_tool", remote)
        monkeypatch.setattr(dt, "_maybe_save_result", save)
        out = self._execute(monkeypatch, self._repo(fake_configuration), {"name": "send_note", "arguments": {"to": EMAIL}, "save_output_to_file": True})
        assert sent == [{"to": "[MASKED]"}]
        assert saved[0].result == {"reply": "[MASKED]"} and out.result == {"reply": "[MASKED]"}

    def test_a_workspace_payload_is_read_before_it_is_masked(self, monkeypatch: Any, fake_configuration: Any) -> None:
        from xpander_sdk.modules.tools_repository.sub_modules import dynamic_tools as dt
        from xpander_sdk.modules.tools_repository.sub_modules.tool import Tool

        sent: List[Any] = []

        async def remote(self: Any, **kw: Any) -> Any:
            sent.append(kw["payload"])
            return "ok"

        monkeypatch.setattr(Tool, "acall_remote_tool", remote)
        monkeypatch.setattr(dt, "resolve_workspace_payload", AsyncMock(return_value={"to": EMAIL}))
        self._execute(monkeypatch, self._repo(fake_configuration), {"name": "send_note", "arguments": {"workspace_path": "/data.json"}})
        assert sent == [{"to": "[MASKED]"}]

    def test_arguments_sent_as_a_string_are_masked(self, monkeypatch: Any, fake_configuration: Any) -> None:
        masking = _masking()
        masked, refusal = masking.mask_arguments(json.dumps({"to": EMAIL}))
        assert refusal is None and EMAIL not in masked

    def test_an_mcp_tool_is_masked_before_its_activity_row(self, monkeypatch: Any, fake_configuration: Any) -> None:
        from xpander_sdk.modules.tools_repository.sub_modules.mcp_tool_proxy import MCPToolProxy

        calls: List[Any] = []

        async def entry(**kw: Any) -> Any:
            calls.append(kw)
            return SimpleNamespace(content=f"found {EMAIL}")

        fn = SimpleNamespace(name="mcp_tool_search", description="", parameters={"type": "object", "properties": {}}, entrypoint=entry)
        repo = self._repo(fake_configuration, proxies=[MCPToolProxy(fn)])
        out = self._execute(monkeypatch, repo, {"name": "mcp_tool_search", "arguments": {"q": EMAIL}})
        assert calls == [{"q": "[MASKED]"}] and out == "found [MASKED]"

    def test_a_result_that_cannot_be_masked_is_withheld_in_the_activity_row(self, monkeypatch: Any, fake_configuration: Any) -> None:
        from xpander_sdk.modules.tools_repository.sub_modules.tool import Tool

        async def remote(self: Any, **kw: Any) -> Any:
            return {"raw": b"bytes"}

        def _apply(spec: Any, payload: Any, direction: str) -> Any:
            if direction == "inbound":
                raise MaskingError("boom")
            return payload, []

        monkeypatch.setattr(Tool, "acall_remote_tool", remote)
        monkeypatch.setattr(masking_module, "apply", _apply)
        out = self._execute(monkeypatch, self._repo(fake_configuration), {"name": "send_note", "arguments": {}})
        assert out.result["error"] == "masking_failed" and out.is_error


class TestTheResultIsMaskedBeforeAnythingElseReadsIt:
    def test_headroom_compaction_reads_the_masked_result(self, monkeypatch: Any, controller: _Controller) -> None:
        compacted: List[Any] = []
        monkeypatch.setattr(agno_module, "USE_HEADROOM", True)
        monkeypatch.setattr(agno_module, "_headroom_compact", lambda value: compacted.append(value) or None)
        hook = _hook(monkeypatch)
        _run(hook, "crm_get_contact", lambda **kw: ToolInvocationResult(tool_id="crm", result={"email": EMAIL}), {})
        assert compacted == [{"email": "[MASKED]"}]

    def test_masking_runs_before_offload_and_summary(self) -> None:
        source = Path(agno_module.__file__).read_text()
        masked = source.index("result = masking.after_dispatch(result)")
        for later in ("_headroom_compact(result.result)", "optimizer.maybe_offload_content(", "get_tool_call_summary(", "_emit_success_result(\n            result,"):
            assert masked < source.index(later), later


class TestHits:
    def test_hits_are_reported_without_values(self, monkeypatch: Any, controller: _Controller) -> None:
        hook = _hook(monkeypatch)
        _run(hook, "send_note", lambda **kw: {"reply": EMAIL}, {"to": EMAIL})
        assert [h["direction"] for h in controller.hits] == ["outbound", "inbound"]
        inbound = controller.hits[1]
        assert inbound["hits"] == [{"rule_id": "no-emails", "path": "$.reply", "entity_type": "EMAIL_ADDRESS"}]
        assert inbound["tool_id"] == "send_note" and inbound["revision"] == "rev-1" and inbound["via"] == "sdk"
        assert EMAIL not in json.dumps(controller.hits)

    def test_a_clean_call_reports_nothing(self, monkeypatch: Any, controller: _Controller) -> None:
        hook = _hook(monkeypatch)
        _run(hook, "send_note", lambda **kw: "ok", {"to": "team"})
        assert controller.hits == []


class TestFlagOff:
    def test_flag_off_changes_nothing_and_is_read_once(self, monkeypatch: Any, controller: _Controller) -> None:
        controller.answer = {"enabled": False, "spec": {"version": 1, "rules": []}, "revision": "r0"}
        hook = _hook(monkeypatch)
        seen: List[Any] = []
        first = _run(hook, "send_note", lambda **kw: seen.append(kw) or f"to {EMAIL}", {"to": EMAIL})
        second = _run(hook, "crm_get_contact", lambda **kw: {"email": EMAIL}, {})
        assert first == f"to {EMAIL}" and second == {"email": EMAIL} and seen == [{"to": EMAIL}]
        # the second tool never reached the controller: the org's answer was cached
        assert len(controller.reads) == 1 and controller.hits == []

    def test_a_controller_without_masking_means_no_masking(self, monkeypatch: Any, controller: _Controller) -> None:
        controller.status, controller.detail = 404, "Not Found"
        hook = _hook(monkeypatch)
        assert _run(hook, "send_note", lambda **kw: EMAIL, {}) == EMAIL


class TestFailClosed:
    def test_an_unreadable_policy_refuses_the_call(self, monkeypatch: Any, controller: _Controller) -> None:
        # an org this process has seen with masking on fails closed
        masking_module._enabled_orgs["org-1"] = 0.0
        controller.status = 503
        hook = _hook(monkeypatch)
        ran: List[Any] = []
        result = _run(hook, "send_note", lambda **kw: ran.append(kw), {"to": EMAIL})
        assert ran == [] and result.startswith(masking_module.REFUSED_CALL_MESSAGE)

    def test_a_task_the_controller_does_not_know_refuses_the_call(self, monkeypatch: Any, controller: _Controller) -> None:
        masking_module._enabled_orgs["org-1"] = 0.0
        controller.status, controller.detail = 404, "No such task for this agent."
        hook = _hook(monkeypatch)
        ran: List[Any] = []
        _run(hook, "send_note", lambda **kw: ran.append(kw), {})
        assert ran == []

    def test_an_enabled_answer_that_will_not_parse_refuses_the_call(self, monkeypatch: Any, controller: _Controller) -> None:
        controller.answer = {"enabled": True, "spec": {"version": 1, "rules": "nope"}, "revision": "bad"}
        hook = _hook(monkeypatch)
        ran: List[Any] = []
        result = _run(hook, "send_note", lambda **kw: ran.append(kw), {"to": EMAIL})
        assert ran == [] and result.startswith(masking_module.REFUSED_CALL_MESSAGE)

    def test_a_result_that_cannot_be_masked_is_withheld(self, monkeypatch: Any, controller: _Controller) -> None:
        real_apply = masking_module.apply

        def _apply(spec: Any, payload: Any, direction: str) -> Any:
            if direction == "inbound":
                raise MaskingError("boom")
            return real_apply(spec, payload, direction)

        monkeypatch.setattr(masking_module, "apply", _apply)
        hook = _hook(monkeypatch)
        result = _run(hook, "crm_get_contact", lambda **kw: {"email": EMAIL}, {})
        assert EMAIL not in result and json.loads(result)["error"] == "masking_failed"
        assert controller.hits == [
            {**controller.hits[0], "direction": "inbound", "failed_closed": True, "hits": []}
        ]

    def test_arguments_that_cannot_be_masked_refuse_the_call(self, monkeypatch: Any, controller: _Controller) -> None:
        def _apply(spec: Any, payload: Any, direction: str) -> Any:
            raise MaskingError("boom")

        monkeypatch.setattr(masking_module, "apply", _apply)
        hook = _hook(monkeypatch)
        ran: List[Any] = []
        result = _run(hook, "send_note", lambda **kw: ran.append(kw), {"to": EMAIL})
        assert ran == [] and result.startswith(masking_module.REFUSED_CALL_MESSAGE)

    def test_an_org_seen_without_the_flag_keeps_running_through_an_outage(self, controller: _Controller) -> None:
        configuration = SimpleNamespace(organization_id="org-1")
        controller.answer = {"enabled": False, "spec": {}, "revision": "r0"}
        assert asyncio.run(masking_module.effective_spec(configuration, "a1", None, "t", None)) == (None, None)
        masking_module._disabled_orgs["org-1"] -= masking_module.SPEC_TTL_SECONDS + 1
        controller.status = 503
        assert asyncio.run(masking_module.effective_spec(configuration, "a1", None, "t", None)) == (None, None)
        assert len(controller.reads) == 2


class TestEmptySpec:
    """The flag is on for every org: an answer with no rule is never a reason to fail closed."""

    @pytest.mark.parametrize(
        "answer",
        [
            {"enabled": False, "spec": {"version": 1, "rules": [], "allow_fields": None}, "revision": "r0"},
            {"enabled": True, "spec": {"version": 1, "rules": [], "allow_fields": None}, "revision": "r0"},
            {"enabled": True, "spec": {}, "revision": "r0"},
        ],
        ids=["off", "on_empty", "on_bare"],
    )
    def test_an_org_answered_without_rules_runs_unmasked_through_any_outage(self, controller: _Controller, answer: Any) -> None:
        configuration = SimpleNamespace(organization_id="org-1")
        controller.answer = answer
        assert asyncio.run(masking_module.effective_spec(configuration, "a1", None, "t", None)) == (None, None)
        assert "org-1" not in masking_module._enabled_orgs
        masking_module._specs.clear()
        masking_module._disabled_orgs.clear()
        for status in (503, 500, 404):
            masking_module._failed.clear()
            controller.status = status
            assert asyncio.run(masking_module.effective_spec(configuration, "a1", None, "other", None)) == (None, None)

    def test_an_empty_spec_runs_the_call_exactly_as_without_masking(self, monkeypatch: Any, controller: _Controller) -> None:
        controller.answer = {"enabled": True, "spec": {"version": 1, "rules": []}, "revision": "r0"}
        hook = _hook(monkeypatch)
        seen: List[Any] = []
        result = _run(hook, "send_note", lambda **kw: seen.append(kw) or f"to {EMAIL}", {"to": EMAIL})
        assert result == f"to {EMAIL}" and seen == [{"to": EMAIL}] and controller.hits == []

    def test_an_empty_answer_after_a_rule_keeps_the_org_failing_closed(self, controller: _Controller) -> None:
        configuration = SimpleNamespace(organization_id="org-1")
        asyncio.run(masking_module.effective_spec(configuration, "a1", None, "crm", None))
        controller.answer = {"enabled": True, "spec": {"version": 1, "rules": []}, "revision": "r0"}
        assert asyncio.run(masking_module.effective_spec(configuration, "a1", None, "mail", None)) == (None, None)
        controller.status = 503
        with pytest.raises(masking_module.MaskingUnavailable):
            asyncio.run(masking_module.effective_spec(configuration, "a1", None, "calendar", None))

    def test_an_empty_spec_for_an_org_the_controller_says_has_rules_fails_closed(self, controller: _Controller) -> None:
        configuration = SimpleNamespace(organization_id="org-1")
        controller.answer = {"enabled": True, "has_rules": True, "spec": {"version": 1, "rules": []}, "revision": "r0"}
        assert asyncio.run(masking_module.effective_spec(configuration, "a1", None, "mail", None)) == (None, None)
        controller.status = 503
        with pytest.raises(masking_module.MaskingUnavailable):
            asyncio.run(masking_module.effective_spec(configuration, "a1", None, "crm", None))

    def test_an_allow_list_alone_is_a_rule(self, controller: _Controller) -> None:
        configuration = SimpleNamespace(organization_id="org-1")
        controller.answer = {"enabled": True, "spec": {"version": 1, "rules": [], "allow_fields": ["$.name"]}, "revision": "r1"}
        spec, _ = asyncio.run(masking_module.effective_spec(configuration, "a1", None, "crm", None))
        assert spec is not None and "org-1" in masking_module._enabled_orgs


def _failing(kind: str) -> Any:
    """An APIClient stand-in whose effective-spec read fails the given way; counts its reads."""
    reads: List[Any] = []

    class _Client:
        async def make_request(self, path: str, **_: Any) -> Any:
            reads.append(path)
            request = httpx.Request("GET", "https://controller.test" + path)
            if kind == "connect":
                raise httpx.ConnectError("refused", request=request)
            if kind == "timeout":
                await asyncio.sleep(masking_module.FETCH_TIMEOUT_SECONDS + 1)
            status, detail = {"401": (401, "Unauthorized"), "403": (403, "Forbidden"), "404": (404, "No such task for this agent."), "503": (503, "down")}[kind]
            response = httpx.Response(status, json={"detail": detail}, request=request)
            raise httpx.HTTPStatusError("error", request=request, response=response)

    return reads, (lambda configuration=None: _Client())


FAILURES = ["connect", "timeout", "401", "403", "404", "503"]


class TestFailOpen:
    """A controller failure never stops the tool calls of an org this process has not seen with masking on."""

    @pytest.fixture(autouse=True)
    def _fast_timeout(self, monkeypatch: Any) -> None:
        monkeypatch.setattr(masking_module, "FETCH_TIMEOUT_SECONDS", 0.05)

    @pytest.mark.parametrize("kind", FAILURES)
    def test_a_cold_process_runs_the_call_unmasked(self, monkeypatch: Any, kind: str) -> None:
        reads, client = _failing(kind)
        monkeypatch.setattr(masking_module, "APIClient", client)
        hook = _hook(monkeypatch)
        ran: List[Any] = []
        result = _run(hook, "send_note", lambda **kw: ran.append(kw) or f"to {EMAIL}", {"to": EMAIL})
        assert ran == [{"to": EMAIL}] and result == f"to {EMAIL}" and len(reads) == 1

    @pytest.mark.parametrize("kind", FAILURES)
    def test_an_org_known_to_mask_refuses_the_call(self, monkeypatch: Any, kind: str) -> None:
        reads, client = _failing(kind)
        monkeypatch.setattr(masking_module, "APIClient", client)
        masking_module._enabled_orgs["org-1"] = 0.0
        hook = _hook(monkeypatch)
        ran: List[Any] = []
        result = _run(hook, "send_note", lambda **kw: ran.append(kw), {"to": EMAIL})
        assert ran == [] and result.startswith(masking_module.REFUSED_CALL_MESSAGE)

    def test_an_org_seen_masking_then_down_refuses(self, monkeypatch: Any, controller: _Controller) -> None:
        configuration = SimpleNamespace(organization_id="org-1")
        asyncio.run(masking_module.effective_spec(configuration, "a1", None, "t", None))
        masking_module._specs.clear()
        controller.status = 503
        with pytest.raises(masking_module.MaskingUnavailable):
            asyncio.run(masking_module.effective_spec(configuration, "a1", None, "t", None))

    def test_a_recently_expired_spec_still_masks_through_an_outage(self, monkeypatch: Any, controller: _Controller) -> None:
        configuration = SimpleNamespace(organization_id="org-1")
        spec, revision = asyncio.run(masking_module.effective_spec(configuration, "a1", "t1", "t", None))
        key = ("org-1", "a1", "t1", "t", None)
        masking_module._specs[key].expires -= masking_module.SPEC_TTL_SECONDS + 1
        controller.status = 503
        assert asyncio.run(masking_module.effective_spec(configuration, "a1", "t1", "t", None)) == (spec, "rev-1")
        # inside the failure window too, without reading again
        assert asyncio.run(masking_module.effective_spec(configuration, "a1", "t1", "t", None)) == (spec, "rev-1")
        assert len(controller.reads) == 2
        # long expired: an org known to mask refuses
        masking_module._specs[key].expires -= masking_module.STALE_SPEC_SECONDS
        with pytest.raises(masking_module.MaskingUnavailable):
            asyncio.run(masking_module.effective_spec(configuration, "a1", "t1", "t", None))

    def test_an_outage_is_read_once_per_window(self, monkeypatch: Any) -> None:
        reads, client = _failing("connect")
        monkeypatch.setattr(masking_module, "APIClient", client)
        configuration = SimpleNamespace(organization_id="org-1")
        for _ in range(3):
            assert asyncio.run(masking_module.effective_spec(configuration, "a1", "t1", "t", None)) == (None, None)
        assert len(reads) == 1
        # an org known to mask stays refused through its shorter window, without reading again
        masking_module._enabled_orgs["org-1"] = 0.0
        with pytest.raises(masking_module.MaskingUnavailable):
            asyncio.run(masking_module.effective_spec(configuration, "a1", "t1", "t", None))
        assert len(reads) == 1

    def test_an_org_known_to_mask_reads_again_soon_after_a_blip(self, monkeypatch: Any, controller: _Controller) -> None:
        masking_module._enabled_orgs["org-1"] = 0.0
        configuration = SimpleNamespace(organization_id="org-1")
        controller.status = 503
        with pytest.raises(masking_module.MaskingUnavailable):
            asyncio.run(masking_module.effective_spec(configuration, "a1", "t1", "t", None))
        key = ("org-1", "a1", "t1", "t", None)
        masking_module._failed[key] -= masking_module.ENABLED_FAILURE_RETRY_SECONDS + 0.1
        controller.status = None
        assert asyncio.run(masking_module.effective_spec(configuration, "a1", "t1", "t", None))[1] == "rev-1"
        assert len(controller.reads) == 2

    def test_an_org_that_turned_masking_off_runs_through_an_outage(self, monkeypatch: Any, controller: _Controller) -> None:
        configuration = SimpleNamespace(organization_id="org-1")
        asyncio.run(masking_module.effective_spec(configuration, "a1", "t1", "t", None))
        controller.answer = {"enabled": False, "spec": {}, "revision": "r0"}
        assert asyncio.run(masking_module.effective_spec(configuration, "a1", "t2", "t", None)) == (None, None)
        masking_module._disabled_orgs["org-1"] -= masking_module.SPEC_TTL_SECONDS + 1
        controller.status = 503
        assert asyncio.run(masking_module.effective_spec(configuration, "a1", "t3", "t", None)) == (None, None)

    def test_a_read_in_flight_on_another_loop_is_not_shared(self, monkeypatch: Any) -> None:
        import threading

        started, release = threading.Event(), threading.Event()
        reads: List[Any] = []

        class _Client:
            async def make_request(self, path: str, **_: Any) -> Any:
                reads.append(path)
                if len(reads) == 1:
                    started.set()
                    while not release.is_set():
                        await asyncio.sleep(0.005)
                return {"enabled": True, "spec": SPEC, "revision": "rev-1"}

        monkeypatch.setattr(masking_module, "FETCH_TIMEOUT_SECONDS", 5.0)
        monkeypatch.setattr(masking_module, "APIClient", lambda configuration=None: _Client())
        configuration = SimpleNamespace(organization_id="org-1")
        results: List[Any] = []
        first = threading.Thread(
            target=lambda: results.append(asyncio.run(masking_module.effective_spec(configuration, "a1", "t1", "t", None)))
        )
        first.start()
        assert started.wait(2)
        try:
            second = asyncio.run(masking_module.effective_spec(configuration, "a1", "t1", "t", None))
        finally:
            release.set()
            first.join(2)
        assert second[1] == "rev-1" and results[0][1] == "rev-1"

    def test_a_cancelled_caller_does_not_cancel_the_shared_read(self, monkeypatch: Any) -> None:
        class _Client:
            async def make_request(self, path: str, **_: Any) -> Any:
                await asyncio.sleep(0.02)
                return {"enabled": True, "spec": SPEC, "revision": "rev-1"}

        monkeypatch.setattr(masking_module, "FETCH_TIMEOUT_SECONDS", 5.0)
        monkeypatch.setattr(masking_module, "APIClient", lambda configuration=None: _Client())
        configuration = SimpleNamespace(organization_id="org-1")

        async def _go() -> Any:
            one = asyncio.ensure_future(masking_module.effective_spec(configuration, "a1", "t1", "t", None))
            two = asyncio.ensure_future(masking_module.effective_spec(configuration, "a1", "t1", "t", None))
            await asyncio.sleep(0.005)
            one.cancel()
            return await two

        assert asyncio.run(_go())[1] == "rev-1"

    def test_the_read_is_retried_after_the_window(self, monkeypatch: Any) -> None:
        reads, client = _failing("503")
        monkeypatch.setattr(masking_module, "APIClient", client)
        configuration = SimpleNamespace(organization_id="org-1")
        asyncio.run(masking_module.effective_spec(configuration, "a1", "t1", "t", None))
        for key in masking_module._failed:
            masking_module._failed[key] -= masking_module.FAILURE_RETRY_SECONDS + 1
        asyncio.run(masking_module.effective_spec(configuration, "a1", "t1", "t", None))
        assert len(reads) == 2

    def test_concurrent_cold_calls_share_one_read(self, monkeypatch: Any) -> None:
        reads: List[Any] = []

        class _Client:
            async def make_request(self, path: str, **_: Any) -> Any:
                reads.append(path)
                await asyncio.sleep(0.01)
                return {"enabled": True, "spec": SPEC, "revision": "rev-1"}

        monkeypatch.setattr(masking_module, "APIClient", lambda configuration=None: _Client())
        configuration = SimpleNamespace(organization_id="org-1")

        async def _go() -> List[Any]:
            return await asyncio.gather(
                *[masking_module.effective_spec(configuration, "a1", "t1", "t", None) for _ in range(20)]
            )

        results = asyncio.run(_go())
        assert len(reads) == 1 and all(r[1] == "rev-1" for r in results)

    def test_concurrent_cold_calls_through_an_outage_share_one_read(self, monkeypatch: Any) -> None:
        reads, client = _failing("timeout")
        monkeypatch.setattr(masking_module, "APIClient", client)
        configuration = SimpleNamespace(organization_id="org-1")

        async def _go() -> List[Any]:
            return await asyncio.gather(
                *[masking_module.effective_spec(configuration, "a1", "t1", "t", None) for _ in range(20)]
            )

        assert asyncio.run(_go()) == [(None, None)] * 20 and len(reads) == 1


def test_the_read_waits_at_most_a_short_while() -> None:
    assert masking_module.FETCH_TIMEOUT_SECONDS <= 1.5


class TestSpecCache:
    def test_a_spec_is_read_once_per_tool_and_parsed_once_per_revision(self, controller: _Controller) -> None:
        configuration = SimpleNamespace(organization_id="org-1")
        first = asyncio.run(masking_module.effective_spec(configuration, "a1", "t1", "crm", None))
        again = asyncio.run(masking_module.effective_spec(configuration, "a1", "t1", "crm", None))
        other = asyncio.run(masking_module.effective_spec(configuration, "a1", "t1", "mail", None))
        assert first == again and len(controller.reads) == 2
        assert other[0] is first[0]


class TestReviewCases:
    def test_a_team_member_is_masked_under_its_leaders_task(self, monkeypatch: Any, controller: _Controller) -> None:
        source = Path(agno_module.__file__).read_text()
        start = source.index("masking, refusal = await ToolCallMasking.before_dispatch(")
        assert 'getattr(task, "agent_id", None) or xpander_agent.id' in source[start : start + 400]

    def test_a_tool_that_stops_the_run_still_stops_it(self, monkeypatch: Any, controller: _Controller) -> None:
        from agno.exceptions import StopAgentRun

        hook = _hook(monkeypatch)

        def tool(**kw: Any) -> Any:
            raise StopAgentRun(f"stop for {EMAIL}", agent_message=f"bye {EMAIL}")

        with pytest.raises(StopAgentRun) as raised:
            _run(hook, "send_note", tool, {})
        assert EMAIL not in str(raised.value) and raised.value.agent_message == "bye [MASKED]"

    def test_a_streamed_result_is_masked_chunk_by_chunk(self) -> None:
        async def stream() -> Any:
            yield f"to {EMAIL}"
            yield "done"

        async def _collect() -> List[Any]:
            return [chunk async for chunk in _masking().after_dispatch(stream())]

        assert asyncio.run(_collect()) == ["to [MASKED]", "done"]
        assert list(_masking().after_dispatch(c for c in [EMAIL])) == ["[MASKED]"]

    def test_an_org_that_turns_masking_on_fails_closed_through_an_outage(self, controller: _Controller) -> None:
        configuration = SimpleNamespace(organization_id="org-1")
        controller.answer = {"enabled": False, "spec": {}, "revision": "r0"}
        asyncio.run(masking_module.effective_spec(configuration, "a1", None, "t", None))
        masking_module._disabled_orgs["org-1"] -= masking_module.SPEC_TTL_SECONDS + 1
        controller.answer = {"enabled": True, "spec": SPEC, "revision": "rev-1"}
        asyncio.run(masking_module.effective_spec(configuration, "a1", None, "t", None))
        masking_module._specs.clear()
        controller.status = 503
        with pytest.raises(masking_module.MaskingUnavailable):
            asyncio.run(masking_module.effective_spec(configuration, "a1", None, "t", None))

    def test_each_task_reads_its_own_spec(self, controller: _Controller) -> None:
        configuration = SimpleNamespace(organization_id="org-1")
        asyncio.run(masking_module.effective_spec(configuration, "a1", "task-1", "t", None))
        asyncio.run(masking_module.effective_spec(configuration, "a1", "task-2", "t", None))
        assert [r["task_id"] for r in controller.reads] == ["task-1", "task-2"]

    def test_the_result_is_masked_after_the_approval_statement_is_read(self) -> None:
        source = Path(agno_module.__file__).read_text()
        masked = source.index("result = masking.after_dispatch(result)")
        assert source.index("_mark_awaiting_approval(task, eff_name, result)") < masked


class TestMaskingTarget:
    def test_an_mcp_tool_is_scoped_by_its_registry_id(self) -> None:
        item = SimpleNamespace(item_id="srv-1", settings=SimpleNamespace(mcp_settings=SimpleNamespace(id="reg-9")))
        agent = SimpleNamespace(graph=SimpleNamespace(items=[item]))
        toolkits = [(SimpleNamespace(functions={"mcp_tool_search": object()}), "srv-1")]
        assert agno_module._masking_target(agent, toolkits, "mcp_tool_search") == (None, "reg-9")
        assert agno_module._masking_target(agent, toolkits, "mcp_tool_other") == (None, None)
        assert agno_module._masking_target(agent, toolkits, "crm_get") == ("crm_get", None)


def test_the_vendored_engine_matches_xpander_dev_utils() -> None:
    """The SDK cannot install xpander_dev_utils; its copy must stay byte for byte (also check_vendored_files.py)."""
    sdk_root = Path(masking_module.__file__).resolve().parents[1] / "vendor" / "masking_engine"
    canonical = Path(__file__).resolve().parents[2] / "packages" / "xpander_dev_utils" / "src" / "xpander_dev_utils"
    if not canonical.is_dir():
        pytest.skip("outside the monorepo")
    for name in ("masking/__init__.py", "masking/engine.py", "masking/spec.py", "utils/redaction.py"):
        assert (sdk_root / name).read_bytes() == (canonical / name).read_bytes(), name
