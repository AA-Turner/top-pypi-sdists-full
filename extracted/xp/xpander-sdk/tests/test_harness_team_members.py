"""A harness sub-agent of an agno team runs as a platform task, never as an in-process agno member."""

from __future__ import annotations

import asyncio
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest
from agno.agent import Agent as AgnoAgent

from xpander_sdk.models.frameworks import Framework
from xpander_sdk.modules.backend.frameworks.harness_members import (
    HARNESS_MEMBER_TOOL_NAME,
    build_harness_member_args,
    is_harness_member,
)
from xpander_sdk.modules.tasks.models.task import AgentExecutionStatus


class _Child:
    """A created task whose status advances one step per reload."""

    def __init__(self, statuses, result="done", task_id="child-1"):
        self.id = task_id
        self._statuses = list(statuses)
        self.status = self._statuses.pop(0)
        self.result = result
        self.astop = AsyncMock()

    async def areload(self):
        if self._statuses:
            self.status = self._statuses.pop(0)


def _sub_agent(child=None, framework=Framework.ExternalHarness):
    return SimpleNamespace(
        id="sub-1",
        name="HubSpot Agent",
        description="Reads and updates HubSpot deals",
        instructions=SimpleNamespace(description=""),
        framework=framework,
        acreate_task=AsyncMock(return_value=child),
    )


def _run_task():
    return SimpleNamespace(input=SimpleNamespace(user=SimpleNamespace(id="u1"), principal=None))


def _config():
    from xpander_sdk.models.configuration import Configuration

    return Configuration(api_key="k", organization_id="o", base_url="http://x")


def _tool(args):
    return args["tools"][0].entrypoint


@pytest.mark.parametrize(
    "framework,expected",
    [
        (Framework.ExternalHarness, True),
        (Framework.ClaudeCode, True),
        (Framework.Codex, True),
        ("external-harness", True),
        (Framework.Agno, False),
        (None, False),
    ],
)
def test_is_harness_member(framework, expected):
    assert is_harness_member(SimpleNamespace(framework=framework)) is expected


def test_member_args_build_a_plain_agno_agent():
    args = build_harness_member_args(_sub_agent(), _run_task(), leader_name="Intake")
    member = AgnoAgent(**args)

    assert member.id == "sub-1"
    assert member.name == "HubSpot Agent"
    assert member.description == "Reads and updates HubSpot deals"
    assert args["tools"][0].name == HARNESS_MEMBER_TOOL_NAME
    assert "db" not in args


def test_completed_request_returns_the_agent_answer():
    child = _Child(
        [AgentExecutionStatus.Executing, AgentExecutionStatus.Completed], result="deal updated"
    )
    sub = _sub_agent(child)
    send = _tool(build_harness_member_args(sub, _run_task(), leader_name="Intake", poll_seconds=0))

    answer = asyncio.run(send(request="update the deal"))

    assert answer == "deal updated"
    kwargs = sub.acreate_task.await_args.kwargs
    assert kwargs["prompt"] == "update the deal"
    assert kwargs["existing_task_id"] is None
    assert kwargs["user_details"].id == "u1"
    assert kwargs["title"] == "Request from Intake"


def test_follow_up_request_continues_the_same_conversation():
    child = _Child([AgentExecutionStatus.Completed], task_id="conv-7")
    sub = _sub_agent(child)
    send = _tool(build_harness_member_args(sub, _run_task(), poll_seconds=0))

    async def two_requests():
        await send(request="first")
        child.status = AgentExecutionStatus.Completed
        await send(request="second")

    asyncio.run(two_requests())

    calls = sub.acreate_task.await_args_list
    assert calls[0].kwargs["existing_task_id"] is None
    assert calls[1].kwargs["existing_task_id"] == "conv-7"


def test_failed_request_says_so_and_offers_a_next_step():
    child = _Child([AgentExecutionStatus.Error], result="CLI crashed")
    send = _tool(build_harness_member_args(_sub_agent(child), _run_task(), poll_seconds=0))

    answer = asyncio.run(send(request="x"))

    assert "CLI crashed" in answer
    assert "Answer with this outcome" in answer


def test_request_past_the_wait_points_at_the_running_task():
    child = _Child([AgentExecutionStatus.Executing], task_id="slow-1")
    send = _tool(
        build_harness_member_args(_sub_agent(child), _run_task(), wait_seconds=0, poll_seconds=0)
    )

    answer = asyncio.run(send(request="x"))

    assert "slow-1" in answer
    child.astop.assert_not_awaited()


def test_request_after_a_timeout_opens_a_new_conversation():
    child = _Child([AgentExecutionStatus.Executing], task_id="slow-1")
    sub = _sub_agent(child)
    send = _tool(build_harness_member_args(sub, _run_task(), wait_seconds=0, poll_seconds=0))

    async def two_requests():
        await send(request="first")
        await send(request="second")

    asyncio.run(two_requests())

    assert sub.acreate_task.await_args_list[1].kwargs["existing_task_id"] is None


def test_cancelled_run_stops_the_child_task():
    child = _Child([AgentExecutionStatus.Executing] * 1000, task_id="c-1")
    send = _tool(build_harness_member_args(_sub_agent(child), _run_task(), poll_seconds=0.01))

    async def cancel_mid_wait():
        call = asyncio.ensure_future(send(request="x"))
        await asyncio.sleep(0.05)
        call.cancel()
        with pytest.raises(asyncio.CancelledError):
            await call

    asyncio.run(cancel_mid_wait())

    child.astop.assert_awaited_once()


def test_no_run_task_still_builds():
    child = _Child([AgentExecutionStatus.Completed])
    sub = _sub_agent(child)
    send = _tool(build_harness_member_args(sub, None, poll_seconds=0))

    asyncio.run(send(request="x"))

    assert sub.acreate_task.await_args.kwargs["user_details"] is None


def test_team_build_forwards_a_harness_sub_agent_and_builds_an_agno_one(monkeypatch):
    from xpander_sdk.modules.backend.frameworks import agno as agno_backend

    built = AsyncMock(return_value={"name": "agno member"})
    monkeypatch.setattr(agno_backend, "build_agent_args", built)
    leader = SimpleNamespace(name="Intake")
    kwargs = dict(leader=leader, override=None, task=_run_task(), is_async=True, auth_events_callback=None)

    harness = asyncio.run(agno_backend._team_member_args(_sub_agent(), **kwargs))
    agno_member = asyncio.run(
        agno_backend._team_member_args(_sub_agent(framework=Framework.Agno), **kwargs)
    )

    assert harness["tools"][0].name == HARNESS_MEMBER_TOOL_NAME
    assert agno_member == {"name": "agno member"}
    built.assert_awaited_once()
    assert built.await_args.kwargs["is_member"] is True


def test_create_failure_is_answered_with_a_next_step():
    sub = _sub_agent()
    sub.acreate_task = AsyncMock(side_effect=RuntimeError("agent is inactive"))
    send = _tool(build_harness_member_args(sub, _run_task(), poll_seconds=0))

    answer = asyncio.run(send(request="x"))

    assert "agent is inactive" in answer
    assert "Answer with what you have" in answer


def test_unreadable_task_stops_polling_and_points_at_it():
    child = _Child([AgentExecutionStatus.Executing], task_id="gone-1")
    child.areload = AsyncMock(side_effect=RuntimeError("404"))
    send = _tool(build_harness_member_args(_sub_agent(child), _run_task(), wait_seconds=1, poll_seconds=0))

    answer = asyncio.run(send(request="x"))

    assert "gone-1" in answer
    assert child.areload.await_count == 5


def test_paused_task_returns_early_and_points_at_it():
    child = _Child([AgentExecutionStatus.Executing, AgentExecutionStatus.Paused], task_id="hold-1")
    send = _tool(build_harness_member_args(_sub_agent(child), _run_task(), wait_seconds=1, poll_seconds=0))

    answer = asyncio.run(send(request="x"))

    assert "hold-1" in answer
    assert "waiting for a person" in answer


def test_plain_string_status_is_read():
    child = _Child(["executing", "completed"], result="ok")
    send = _tool(build_harness_member_args(_sub_agent(child), _run_task(), poll_seconds=0))

    assert asyncio.run(send(request="x")) == "ok"


def test_overlapping_requests_run_one_after_the_other():
    in_flight = {"now": 0, "max": 0}

    def make_child(**kwargs):
        child = _Child([AgentExecutionStatus.Executing, AgentExecutionStatus.Completed], result=kwargs["prompt"])
        in_flight["now"] += 1
        in_flight["max"] = max(in_flight["max"], in_flight["now"])
        reload = child.areload

        async def areload():
            await reload()
            if child.status == AgentExecutionStatus.Completed:
                in_flight["now"] -= 1

        child.areload = areload
        return child

    sub = _sub_agent()
    sub.acreate_task = AsyncMock(side_effect=make_child)
    send = _tool(build_harness_member_args(sub, _run_task(), poll_seconds=0))

    async def overlap():
        return await asyncio.gather(send(request="a"), send(request="b"))

    assert asyncio.run(overlap()) == ["a", "b"]
    assert in_flight["max"] == 1


def test_sync_build_runs_through_agno_sync_tool_call():
    from agno.tools.function import FunctionCall

    child = _Child([AgentExecutionStatus.Completed], result="sync answer")
    function = build_harness_member_args(_sub_agent(child), _run_task(), is_async=False, poll_seconds=0)["tools"][0]
    function.process_entrypoint()

    call = FunctionCall(function=function, arguments={"request": "x"})
    result = call.execute()

    assert result.status == "success"
    assert call.result == "sync answer"


def test_team_build_without_async_gives_a_sync_tool():
    import inspect

    from xpander_sdk.modules.backend.frameworks import agno as agno_backend

    args = asyncio.run(
        agno_backend._team_member_args(
            _sub_agent(), leader=SimpleNamespace(name="Intake"), override=None,
            task=_run_task(), is_async=False, auth_events_callback=None,
        )
    )

    assert not inspect.iscoroutinefunction(_tool(args))


def test_turn_waiting_on_a_person_returns_without_the_full_wait():
    child = _Child([AgentExecutionStatus.Executing] * 1000, task_id="ask-1")
    child.internal_status = "awaiting_input"
    send = _tool(build_harness_member_args(_sub_agent(child), _run_task(), wait_seconds=1, poll_seconds=0))

    answer = asyncio.run(send(request="x"))

    assert "ask-1" in answer
    assert "waiting for a person" in answer


def test_ended_leader_run_stops_the_child(monkeypatch):
    from xpander_sdk.modules.tasks import tasks_module

    monkeypatch.setattr(
        tasks_module.Tasks,
        "aget",
        AsyncMock(return_value=SimpleNamespace(status=AgentExecutionStatus.Stopped)),
    )
    child = _Child([AgentExecutionStatus.Executing] * 1000, task_id="c-9")
    leader_task = SimpleNamespace(id="leader-1", configuration=_config(), input=None)
    send = _tool(build_harness_member_args(_sub_agent(child), leader_task, wait_seconds=5, poll_seconds=0))

    answer = asyncio.run(send(request="x"))

    assert "stopped task c-9" in answer
    child.astop.assert_awaited_once()


def test_running_leader_keeps_the_child_going(monkeypatch):
    from xpander_sdk.modules.tasks import tasks_module

    monkeypatch.setattr(
        tasks_module.Tasks,
        "aget",
        AsyncMock(return_value=SimpleNamespace(status=AgentExecutionStatus.Executing)),
    )
    child = _Child([AgentExecutionStatus.Executing] * 12 + [AgentExecutionStatus.Completed], result="ok")
    leader_task = SimpleNamespace(id="leader-1", configuration=_config(), input=None)
    send = _tool(build_harness_member_args(_sub_agent(child), leader_task, poll_seconds=0))

    assert asyncio.run(send(request="x")) == "ok"
    child.astop.assert_not_awaited()


def test_leader_oidc_token_reaches_the_child():
    child = _Child([AgentExecutionStatus.Completed])
    sub = _sub_agent(child)
    run = _run_task()
    run.user_oidc_token = "oidc-abc"
    send = _tool(build_harness_member_args(sub, run, poll_seconds=0))

    asyncio.run(send(request="x"))

    assert sub.acreate_task.await_args.kwargs["user_oidc_token"] == "oidc-abc"


def test_leader_check_leaves_the_run_state_task_in_place(monkeypatch):
    from xpander_sdk.models.configuration import Configuration
    from xpander_sdk.modules.backend.frameworks.harness_members import _leader_has_ended
    from xpander_sdk.modules.tasks import tasks_module

    cfg = Configuration(api_key="k", organization_id="o", base_url="http://x")
    run_task = SimpleNamespace(id="leader-1", configuration=cfg)
    cfg.state.task = run_task
    seen = {}

    async def fake_aget(self, task_id):
        seen["cfg"] = self.configuration
        self.configuration.state.task = SimpleNamespace(id=task_id, status=AgentExecutionStatus.Executing)
        return self.configuration.state.task

    monkeypatch.setattr(tasks_module.Tasks, "aget", fake_aget)

    assert asyncio.run(_leader_has_ended(run_task)) is False
    assert cfg.state.task is run_task
    assert seen["cfg"] is not cfg
