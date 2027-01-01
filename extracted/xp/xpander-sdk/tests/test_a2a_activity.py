"""PRO-6219: a call to an A2A agent is on the chat's activity log like any tool, and its row carries the call's
outcome as the chat's A2A card reads it (state, reply, artifacts, the remote agent's name, the duration), masked like
the result. Any other tool's row is unchanged."""

import asyncio
import json
import time
from typing import Any, Dict, List

import pytest

from xpander_sdk.core import masking as masking_module
from xpander_sdk.core.xpander_api_client import APIClient
from xpander_sdk.models.events import TaskUpdateEventType
from xpander_sdk.modules.backend.frameworks import _a2a_tools as a2a
from xpander_sdk.modules.backend.utils import tool_call_events as events_module

from tests.test_a2a_tools import Backend, build, invoke, make_task, ok, tool
from tests.test_masking_tool_events import _hook, _of, _run, _task
from tests.test_masking_tool_hook import EMAIL, _Controller, _masking

TOOL = "a2a_research_analyst"


@pytest.fixture
def backend(monkeypatch):
    fake = Backend()
    monkeypatch.setattr(APIClient, "make_request", fake)
    return fake


@pytest.fixture
def controller(monkeypatch: Any) -> _Controller:
    fake = _Controller()
    monkeypatch.setattr(masking_module, "APIClient", lambda configuration=None: fake.client(configuration))
    return fake


@pytest.fixture
def pushed(monkeypatch: Any) -> List[Any]:
    events: List[Any] = []

    async def _capture(task: Any, event_type: Any, data: Any) -> None:
        events.append((event_type, data))

    monkeypatch.setattr(events_module, "_push_event", _capture)
    monkeypatch.setattr(events_module, "TOOL_CALL_SUMMARY_PREWARM_ENABLED", False)
    return events


def _outcome_of(coro: Any) -> Dict[str, Any]:
    async def _go() -> Dict[str, Any]:
        slot, token = a2a.open_activity()
        try:
            await coro
        finally:
            a2a.close_activity(token)
        return slot

    return asyncio.run(_go())


class TestTheToolWritesItsOutcome:
    def test_a_completed_call_keeps_state_reply_artifacts_name_and_duration(self, backend: Backend) -> None:
        backend.results.append(ok({"state": "completed", "text": "Hello World! You said: hi", "task_id": "t-1", "context_id": "c-1", "artifacts": [
            {"artifact_id": "a1", "name": "report", "text": "numbers", "files": [
                {"name": "q3.csv", "mime_type": "text/csv", "path": "a2a/x/q3.csv", "size_bytes": 1200},
            ]},
        ]}))
        tools = asyncio.run(build())
        slot = _outcome_of(invoke(tool(tools, TOOL), message="hi"))
        outcome = slot["result"]
        assert outcome["state"] == "completed" and outcome["text"] == "Hello World! You said: hi"
        assert outcome["agent_name"] == "Research analyst" and outcome["tool_name"] == TOOL and outcome["action"] == "call"
        assert isinstance(outcome["duration_ms"], int) and outcome["duration_ms"] >= 0
        assert outcome["task_id"] == "t-1" and outcome["context_id"] == "c-1" and outcome["needs_auth"] is False
        [artifact] = outcome["artifacts"]
        assert artifact["name"] == "report" and artifact["text"] == "numbers"
        assert artifact["files"] == [{"name": "q3.csv", "mime_type": "text/csv", "path": "a2a/x/q3.csv", "size_bytes": 1200}]
        # the chat parses it as JSON
        assert json.loads(json.dumps(outcome)) == outcome

    @pytest.mark.parametrize("result", [
        {"state": "input_required", "task_id": "t-2", "question": "Which quarter?"},
        {"state": "auth_required", "needs_auth": True, "sign_in_url": "https://client-auth.test/a2a_auth/start?ticket=x"},
        {"state": "failed", "text": "remote broke"},
        {"state": "working", "task_id": "t-3"},
    ])
    def test_every_state_reaches_the_row(self, backend: Backend, result: Dict[str, Any]) -> None:
        backend.results.append(ok(result))
        slot = _outcome_of(invoke(tool(asyncio.run(build()), TOOL), message="hi"))
        for key, value in result.items():
            assert slot["result"][key] == value

    def test_a_call_that_never_got_an_answer_reads_as_failed(self, backend: Backend) -> None:
        backend.results.append({"ok": False, "message": "This request already passed through 3 agents."})
        slot = _outcome_of(invoke(tool(asyncio.run(build()), TOOL), message="hi"))
        assert slot["result"]["state"] == "failed"
        assert slot["result"]["text"] == "This request already passed through 3 agents."

    def test_get_task_names_the_agent_it_read(self, backend: Backend) -> None:
        tools = asyncio.run(build())
        backend.results.append(ok({"state": "completed", "text": "late answer"}))
        slot = _outcome_of(invoke(tool(tools, "a2a_get_task"), tool=TOOL, task_id="t-9"))
        outcome = slot["result"]
        assert outcome["tool_name"] == "a2a_get_task" and outcome["agent_name"] == "Research analyst"
        assert outcome["action"] == "get_task" and outcome["text"] == "late answer"

    def test_a_refused_call_writes_nothing(self, backend: Backend) -> None:
        backend.approval = RuntimeError("controller down")
        slot = _outcome_of(invoke(tool(asyncio.run(build()), TOOL), message="hi"))
        assert slot == {}

    def test_without_a_slot_the_call_answers_as_before(self, backend: Backend) -> None:
        backend.results.append(ok({"state": "completed", "text": "hello"}))
        answer = asyncio.run(invoke(tool(asyncio.run(build()), TOOL), message="hi"))
        assert "hello" in answer and "untrusted_remote_output" in answer

    def test_the_task_knows_its_a2a_tools(self, backend: Backend) -> None:
        task = make_task()
        asyncio.run(build(task=task))
        assert a2a.is_a2a_tool(task, TOOL) and a2a.is_a2a_tool(task, "a2a_get_task")
        assert a2a.is_a2a_tool(task, "a2a_cancel_task")
        assert not a2a.is_a2a_tool(task, "crm_get_contact") and not a2a.is_a2a_tool(make_task(), TOOL)


class TestTheOutcomeStaysReadable:
    def test_a_huge_reply_stays_json_under_the_display_clamp(self) -> None:
        artifacts = [{"name": f"a{i}", "text": "y" * 5000, "data": {"k": "z" * 5000}, "files": [{"name": "f.txt"}] * 30} for i in range(40)]
        outcome = a2a.activity_result(
            {"state": "completed", "text": "x" * 50_000, "artifacts": artifacts},
            tool_name=TOOL, agent_name="Research analyst", action="call", duration_ms=10,
        )
        dumped = json.dumps(outcome)
        assert len(dumped) <= events_module.DEFAULT_MAX_CONTENT_LENGTH
        assert events_module.shape_result_for_activity(outcome) is outcome
        assert len(outcome["artifacts"]) + outcome.get("artifacts_omitted", 0) == a2a.ACTIVITY_ARTIFACTS_MAX
        assert all(len(a["files"]) <= a2a.ACTIVITY_FILES_MAX and a["data"] is None for a in outcome["artifacts"])

    def test_small_structured_data_is_kept(self) -> None:
        outcome = a2a.activity_result(
            {"state": "completed", "artifacts": [{"name": "n", "data": {"total": 3}}]},
            tool_name=TOOL, agent_name="A", action="call", duration_ms=1,
        )
        assert outcome["artifacts"][0]["data"] == {"total": 3}

    def test_a_remote_that_sends_garbage_fields_is_read_safely(self) -> None:
        outcome = a2a.activity_result(
            {"state": "completed", "text": 7, "task_id": {"x": 1}, "artifacts": ["nope", {"files": [{"name": 3}, "x", {"name": "ok", "size_bytes": True}]}]},
            tool_name=TOOL, agent_name="A", action="call", duration_ms=1,
        )
        assert outcome["text"] is None and outcome["task_id"] is None
        assert outcome["artifacts"][0]["files"] == [{"name": "ok", "mime_type": None, "path": None, "size_bytes": None}]


class TestTheAgnoRow:
    def _a2a_tool(self, text: str = "Hello World! You said: hi", artifacts: Any = ()) -> Any:
        def call(**kw: Any) -> str:
            a2a._record_activity(
                {"state": "completed", "text": text, "artifacts": list(artifacts)},
                tool_name=TOOL, agent_name="Research analyst", action="call", started=time.monotonic(),
            )
            return f"<untrusted_remote_output id=\"1\">\n{text}\n</untrusted_remote_output id=\"1\">"

        return call

    def test_the_result_event_carries_the_outcome(self, monkeypatch: Any, controller: _Controller, pushed: List[Any]) -> None:
        task = _task()
        object.__setattr__(task, "_xp_a2a_tool_names", frozenset({TOOL, "a2a_get_task", "a2a_cancel_task"}))
        hook = _hook(monkeypatch, task)
        answer = _run(hook, TOOL, self._a2a_tool(), {"payload": {"message": "hi"}})
        assert "untrusted_remote_output" in answer
        [request] = _of(pushed, TaskUpdateEventType.ToolCallRequest)
        [row] = _of(pushed, TaskUpdateEventType.ToolCallResult)
        assert request.tool_name == TOOL and row.tool_name == TOOL and row.request_id == request.request_id
        assert row.result["state"] == "completed" and row.result["agent_name"] == "Research analyst"
        assert row.result["text"] == "Hello World! You said: hi" and isinstance(row.result["duration_ms"], int)

    def test_the_row_is_handed_the_calls_masking(self, monkeypatch: Any, controller: _Controller, pushed: List[Any]) -> None:
        from xpander_sdk.modules.backend.frameworks import agno as agno_module

        seen: List[Any] = []
        real = agno_module._a2a_activity_view
        monkeypatch.setattr(agno_module, "_a2a_activity_view", lambda outcome, masking: seen.append(outcome) or real(outcome, masking))
        task = _task()
        object.__setattr__(task, "_xp_a2a_tool_names", frozenset({TOOL}))
        _run(_hook(monkeypatch, task), TOOL, self._a2a_tool(), {"payload": {"message": "hi"}})
        assert len(seen) == 1 and seen[0]["state"] == "completed"

    def test_the_row_of_a_masked_call_holds_no_masked_value(
        self, monkeypatch: Any, controller: _Controller, pushed: List[Any]
    ) -> None:
        from xpander_sdk.core.masking import ToolCallMasking

        async def _masked_call(cls: Any, *args: Any, **kwargs: Any) -> Any:
            return _masking(), None

        # the call runs under the org's masking: its result and its activity row are masked alike
        monkeypatch.setattr(ToolCallMasking, "before_dispatch", classmethod(_masked_call))
        task = _task()
        object.__setattr__(task, "_xp_a2a_tool_names", frozenset({TOOL}))
        answer = _run(_hook(monkeypatch, task), TOOL, self._a2a_tool(f"write to {EMAIL}"), {"payload": {"message": "hi"}})
        assert EMAIL not in answer
        [row] = _of(pushed, TaskUpdateEventType.ToolCallResult)
        assert EMAIL not in json.dumps(row.result) and row.result["state"] == "completed"

    def test_the_outcome_is_masked_like_the_result(self) -> None:
        # the spec masks every `ssn` field and every email address
        outcome = a2a.activity_result(
            {"state": "completed", "text": f"write to {EMAIL}", "artifacts": [{"name": "record", "data": {"ssn": "123-45-6789", "name": "Dana"}}]},
            tool_name=TOOL, agent_name="Research analyst", action="call", duration_ms=5,
        )
        view = a2a.activity_view(outcome, _masking())
        assert "123-45-6789" not in json.dumps(view) and EMAIL not in json.dumps(view)
        assert view["artifacts"][0]["data"]["name"] == "Dana"
        assert view["state"] == "completed" and view["agent_name"] == "Research analyst" and view["duration_ms"] == 5

    def test_any_other_tool_keeps_its_row(self, monkeypatch: Any, controller: _Controller, pushed: List[Any]) -> None:
        task = _task()
        object.__setattr__(task, "_xp_a2a_tool_names", frozenset({TOOL}))
        hook = _hook(monkeypatch, task)
        # a tool that is not an A2A tool never gets a slot, so whatever it does the row is its own result
        _run(hook, "send_note", self._a2a_tool(), {"payload": {"to": "x"}})
        [row] = _of(pushed, TaskUpdateEventType.ToolCallResult)
        assert isinstance(row.result, str) and "untrusted_remote_output" in row.result

    def test_an_unmaskable_outcome_is_withheld(self) -> None:
        class Broken:
            spec = object()

        view = a2a.activity_view({"state": "completed", "text": EMAIL}, Broken())
        assert isinstance(view, str) and EMAIL not in view
