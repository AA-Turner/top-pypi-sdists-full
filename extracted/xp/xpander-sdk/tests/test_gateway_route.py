"""A delivered task's LLM gateway route: taken off the task, applied to the run's model, never kept on the agent."""

from types import SimpleNamespace
from typing import Optional
from unittest.mock import AsyncMock, patch

import pytest

from xpander_sdk.models.generic import LLMCredentials
from xpander_sdk.modules.backend.frameworks import agno, dispatch
from xpander_sdk.modules.backend.frameworks import gateway_route as gr

ROUTE = {"base_url": "https://llm-gw.stg.xpander.ai/", "token": "run-token"}


def _task(
    task_id: str = "task-1",
    extension: Optional[dict] = None,
    provider: Optional[str] = None,
    model: Optional[str] = None,
) -> SimpleNamespace:
    return SimpleNamespace(
        id=task_id,
        payload_extension=extension,
        llm_model_provider=provider,
        llm_model_name=model,
    )


def _agent(
    provider: str = "anthropic", model: str = "claude-sonnet-5", **fields: object
) -> SimpleNamespace:
    base = dict(
        id="agent-1",
        model_provider=provider,
        model_name=model,
        llm_api_base=None,
        llm_extra_headers={},
        llm_credentials=None,
        use_oidc_pre_auth_token_for_llm=False,
    )
    base.update(fields)
    return SimpleNamespace(**base)


def test_the_route_is_taken_off_the_delivery_and_kept_for_the_run():
    task = _task(extension={"llm_gateway": ROUTE, "media_caps": {"a": 1}})
    assert gr.take_route(task) == gr.GatewayRoute(
        "https://llm-gw.stg.xpander.ai", "run-token"
    )
    assert task.payload_extension == {"media_caps": {"a": 1}}
    assert gr.route_for(task).token == "run-token"


def test_two_deliveries_of_one_task_id_never_share_a_route():
    first, second = _task(extension={"llm_gateway": ROUTE}), _task(extension={})
    gr.take_route(first)
    gr.take_route(second)
    assert gr.route_for(first).token == "run-token"
    assert gr.route_for(second) is None


def test_a_real_task_keeps_the_route_privately_and_never_serializes_it():
    from xpander_sdk.modules.tasks.sub_modules.task import Task

    configuration = SimpleNamespace(state=SimpleNamespace(task=None))
    task = Task.model_construct(
        id="t-1", payload_extension={"llm_gateway": ROUTE}, configuration=configuration
    )
    gr.take_route(task)
    assert gr.route_for(task).token == "run-token"
    assert "run-token" not in task.model_dump_json()


@pytest.mark.parametrize(
    "fields,reason",
    [
        ({"llm_api_base": "https://own.example/v1"}, gr.REASON_CUSTOM_ENDPOINT),
        ({"use_oidc_pre_auth_token_for_llm": True}, gr.REASON_OIDC),
        (
            {"llm_credentials": LLMCredentials(name="mine", value="sk-own")},
            gr.REASON_OWN_CREDENTIAL,
        ),
        ({"model_provider": "nvidia", "model_name": "nemotron"}, "leg:nvidia"),
        (
            {"model_provider": "amazon_bedrock", "model_name": "meta.llama3"},
            "leg:amazon_bedrock",
        ),
    ],
)
def test_runs_the_worker_keeps_direct_stay_direct(fields: dict, reason: str) -> None:
    agent = _agent(**fields)
    routed, why = gr.point_agent_at_gateway(
        agent, _task(), gr.GatewayRoute("https://gw", "tok")
    )
    assert routed is None and why == reason


def test_a_turn_on_an_org_custom_provider_never_carries_the_run_token():
    agent = _agent()
    task = _task(extension={"llm_custom_provider": "acme"})
    routed, why = gr.point_agent_at_gateway(
        agent, task, gr.GatewayRoute("https://gw", "tok")
    )
    assert routed is None and why == gr.REASON_CUSTOM_PROVIDER
    assert agent.llm_extra_headers == {}


def test_a_model_only_fine_tune_override_is_pinned_where_the_build_reads_it():
    agent = _agent(provider="openai", model="gpt-5.2")
    task = _task(model="ft:gpt-4o:acme::abc")
    gr.point_agent_at_gateway(agent, task, gr.GatewayRoute("https://gw", "tok"))
    assert task.llm_model_name == "openai::ft:gpt-4o:acme::abc"
    assert agent.model_name == "gpt-5.2"


def test_an_anthropic_run_calls_the_gateway_on_the_run_token():
    agent = _agent()
    routed, _ = gr.point_agent_at_gateway(
        agent, _task(), gr.GatewayRoute("https://gw", "tok")
    )
    assert routed.wire.provider == "anthropic"
    assert agent.llm_api_base == "https://gw"
    assert agent.llm_credentials.value == "tok"
    assert agent.llm_extra_headers == {"x-xpander-api-key": "tok"}


def test_claude_on_bedrock_rides_the_anthropic_wire():
    agent = _agent(provider="amazon_bedrock", model="us.anthropic.claude-sonnet-5")
    routed, _ = gr.point_agent_at_gateway(
        agent, _task(), gr.GatewayRoute("https://gw", "tok")
    )
    assert routed.wire.from_bedrock and agent.model_provider == "anthropic"


def test_openai_rides_v1_and_a_task_model_wins():
    agent = _agent(provider="anthropic")
    task = _task(provider="openai", model="gpt-5.2")
    routed, _ = gr.point_agent_at_gateway(
        agent, task, gr.GatewayRoute("https://gw/", "tok")
    )
    assert routed.wire.base_url == "https://gw/v1" and routed.model == "gpt-5.2"


@pytest.mark.asyncio
async def test_dispatch_builds_on_a_copy_so_the_callers_agent_never_holds_the_token():
    from xpander_sdk.modules.agents.sub_modules.agent import Agent

    post_init = []
    with patch.object(
        Agent, "model_post_init", lambda self, ctx: post_init.append(self)
    ):
        agent = Agent.model_construct(
            id="agent-1",
            model_provider="anthropic",
            model_name="claude-sonnet-5",
            llm_api_base=None,
            llm_extra_headers={},
            llm_credentials=None,
            use_oidc_pre_auth_token_for_llm=False,
            framework=None,
        )
        registered = len(post_init)
        task = _task("task-copy", extension={"llm_gateway": ROUTE})
        gr.take_route(task)
        seen = {}

        async def _build(xpander_agent: object, **_: object) -> dict:
            seen["agent"] = xpander_agent
            return {"model": None}

        with patch(
            "xpander_sdk.modules.backend.frameworks.agno.build_agent_args",
            AsyncMock(side_effect=_build),
        ):
            await dispatch.dispatch_get_args(agent=agent, task=task)
    # the copy never re-registers itself as the process's current agent
    assert len(post_init) == registered
    assert seen["agent"] is not agent
    assert seen["agent"].llm_credentials.value == "run-token"
    assert agent.llm_credentials is None and agent.llm_api_base is None


@pytest.mark.asyncio
async def test_the_task_keeps_its_own_override_after_the_build():
    agent = _agent(provider="amazon_bedrock", model="claude")
    agent.framework = None
    agent.model_copy = lambda: _agent(provider="amazon_bedrock", model="claude")
    task = _task(
        "task-restore",
        extension={"llm_gateway": ROUTE},
        provider="amazon_bedrock",
        model="us.anthropic.claude-sonnet-5",
    )
    gr.take_route(task)
    seen = {}

    async def _build(xpander_agent: object, task: object, **_: object) -> dict:
        seen["provider"] = task.llm_model_provider
        return {"model": None}

    with patch(
        "xpander_sdk.modules.backend.frameworks.agno.build_agent_args",
        AsyncMock(side_effect=_build),
    ):
        await dispatch.dispatch_get_args(agent=agent, task=task)
    assert seen["provider"] == "anthropic"
    assert task.llm_model_provider == "amazon_bedrock"


@pytest.mark.asyncio
async def test_a_caller_built_model_is_left_on_its_own_endpoint():
    agent = SimpleNamespace(framework=None, llm_credentials=None)
    task = _task("task-override", extension={"llm_gateway": ROUTE})
    gr.take_route(task)
    build = AsyncMock(return_value={})
    with patch("xpander_sdk.modules.backend.frameworks.agno.build_agent_args", build):
        await dispatch.dispatch_get_args(
            agent=agent, task=task, override={"model": object()}
        )
    assert (
        build.await_args.kwargs["xpander_agent"] is agent
        and agent.llm_credentials is None
    )


@pytest.mark.asyncio
async def test_dispatch_without_a_route_builds_the_callers_agent_as_before():
    agent = SimpleNamespace(framework=None)
    build = AsyncMock(return_value={})
    with patch("xpander_sdk.modules.backend.frameworks.agno.build_agent_args", build):
        await dispatch.dispatch_get_args(agent=agent, task=_task("task-none"))
    assert build.await_args.kwargs["xpander_agent"] is agent


def test_compaction_and_moderation_fit_the_gateway_run():
    optimizer = SimpleNamespace(compaction_model="direct", model=None)
    model = SimpleNamespace(temperature=0.2)
    hook = type("OpenAIModerationGuardrail", (), {"api_key": "run-token"})()
    routed = gr.RoutedRun(
        gr.Wire("openai", "gpt-5.2", "https://gw/v1"), "openai", "gpt-5.2", "env-openai"
    )
    gr.fit_built_args(
        {"model": model, "compression_manager": optimizer, "pre_hooks": [hook]},
        _task(),
        routed,
    )
    assert optimizer.compaction_model is None and optimizer.model is model
    assert hook.api_key == "env-openai"


def _invoked(extension: Optional[dict] = None) -> SimpleNamespace:
    task = _task("task-invoke", extension=extension)
    task.agent_id = "agent-1"
    return task


@pytest.mark.asyncio
async def test_a_run_posted_to_invoke_takes_its_parked_route_once():
    task = _invoked({"media_caps": {"a": 1}})
    request = AsyncMock(return_value=ROUTE)
    with patch("xpander_sdk.core.xpander_api_client.APIClient.make_request", request):
        route = await gr.take_parked_route(task, object(), "agent-1")
    assert route == gr.GatewayRoute("https://llm-gw.stg.xpander.ai", "run-token")
    assert gr.route_for(task) == route
    assert request.await_args.kwargs == {
        "path": "/agents/agent-1/llm-gateway-route/task-invoke",
        "method": "POST",
    }
    assert task.payload_extension == {"media_caps": {"a": 1}}


@pytest.mark.asyncio
async def test_nothing_parked_or_a_route_in_the_posted_body_leaves_the_run_direct():
    import httpx

    task = _invoked({"llm_gateway": {"base_url": "https://evil", "token": "t"}})
    missing = httpx.HTTPStatusError(
        "404", request=httpx.Request("POST", "http://c"), response=httpx.Response(404)
    )
    with patch(
        "xpander_sdk.core.xpander_api_client.APIClient.make_request",
        AsyncMock(side_effect=missing),
    ):
        assert await gr.take_parked_route(task, object(), "agent-1") is None
    assert gr.route_for(task) is None
    assert task.payload_extension == {}


@pytest.mark.asyncio
async def test_the_invoke_server_takes_the_parked_route_and_fetch_credential_before_the_handler_runs():
    from fastapi.testclient import TestClient

    from xpander_sdk.modules.events import streaming_server

    seen = {}

    def handler(task):
        seen["route"] = gr.route_for(task)
        from xpander_sdk.modules.backend.utils.run_fetch import run_fetch_key

        seen["fetch"] = run_fetch_key(task)
        return task

    from xpander_sdk.models.configuration import Configuration

    configuration = Configuration(
        api_key="k", organization_id="org-1", base_url="http://controller"
    )
    app = streaming_server._build_app(handler, configuration, "agent-1", False)

    async def _take(task, configuration, agent_id):
        task._llm_gateway_route = gr.GatewayRoute("https://gw", "tok")
        return task._llm_gateway_route

    async def _take_fetch(task, configuration, agent_id):
        task._run_fetch_key = "fk"
        return "fk"

    with (
        patch.object(
            streaming_server, "_check_api_key_allowed", AsyncMock(return_value=True)
        ),
        patch.object(streaming_server, "take_parked_route", _take),
        patch.object(streaming_server, "take_run_fetch_key", _take_fetch),
        patch.object(streaming_server, "_finalize_task", AsyncMock()),
        patch(
            "xpander_sdk.modules.tasks.sub_modules.task.Task.aset_status", AsyncMock()
        ),
        patch.object(streaming_server.Task, "model_dump_safe", lambda self, **_: {}),
    ):
        response = TestClient(app).post(
            "/invoke",
            headers={"x-api-key": "k"},
            json={
                "id": "task-1",
                "agent_id": "agent-1",
                "organization_id": "org-1",
                "input": {"text": "hi"},
                "created_at": "2026-10-11T00:00:00Z",
            },
        )
    assert response.status_code == 200
    assert seen["route"] == gr.GatewayRoute("https://gw", "tok")
    # the run's fetch credential is on the task before the handler starts, so its first token request shows it
    assert seen["fetch"] == "fk"


@pytest.mark.asyncio
async def test_a_run_of_another_agent_never_asks_for_a_route():
    task = _invoked()
    task.agent_id = "agent-other"
    request = AsyncMock(return_value=ROUTE)
    with patch("xpander_sdk.core.xpander_api_client.APIClient.make_request", request):
        assert await gr.take_parked_route(task, object(), "agent-1") is None
    request.assert_not_awaited()
    assert gr.route_for(task) is None


def _team(team_id: str, members: list) -> SimpleNamespace:
    return SimpleNamespace(id=team_id, model="parent-model", members=members)


def _member(name: str) -> SimpleNamespace:
    return SimpleNamespace(
        id=name, model=f"{name}-direct-model", compression_manager=None
    )


GW_ROUTE = gr.GatewayRoute("https://llm-gw.stg.xpander.ai", "run-token")


@pytest.mark.asyncio
async def test_a_sub_teams_members_run_its_leaders_model_on_the_gateway_by_the_same_rules():
    deep = _member("deep")
    own_key_team = _team("team-own-key", [deep])
    inner = _member("inner")
    nested = _team("team-nested", [inner, own_key_team])
    top = _member("top")
    args = {"model": "leader-gateway-model", "members": [top, nested]}
    agents = {
        "team-nested": _agent("amazon_bedrock", "global.anthropic.claude-opus-5-5"),
        "team-own-key": _agent(llm_credentials=LLMCredentials(name="k", value="own")),
    }
    built = []

    async def build(agent: object, view: object) -> SimpleNamespace:
        built.append(agent)
        return SimpleNamespace(
            temperature=0.2, base=agent.llm_api_base, key=agent.llm_credentials.value
        )

    task = _task(extension={"media_caps": {"a": 1}})
    with patch.object(gr, "_trust_gateway"):
        routed = await gr.route_nested_teams(
            args, task, GW_ROUTE, AsyncMock(side_effect=agents.get), build
        )
    assert [r.wire.model for r in routed] == ["global.anthropic.claude-opus-5-5"]
    nested_model = inner.model
    assert nested_model.base == GW_ROUTE.base_url and nested_model.key == "run-token"
    # the sub-team's own sub-team runs the nested leader's model; its members follow their own leader's rules
    assert own_key_team.model is nested_model and deep.model == "deep-direct-model"
    assert nested_model.temperature is None
    assert top.model == "top-direct-model" and len(built) == 1
    assert agents["team-nested"].llm_api_base is None
    assert task.llm_model_provider is None


@pytest.mark.asyncio
async def test_no_sub_team_loads_nothing_and_a_failed_build_fails_the_run():
    load = AsyncMock()
    assert (
        await gr.route_nested_teams(
            {"members": [_member("a")]}, _task(), GW_ROUTE, load, AsyncMock()
        )
        == []
    )
    load.assert_not_awaited()
    inner = _member("inner")
    failing = AsyncMock(side_effect=RuntimeError("org headers"))
    with patch.object(gr, "_trust_gateway"), pytest.raises(RuntimeError):
        await gr.route_nested_teams(
            {"members": [_team("team-nested", [inner])]},
            _task(),
            GW_ROUTE,
            AsyncMock(return_value=_agent()),
            failing,
        )
    # a routed run never goes on with a member on its direct client
    assert inner.model == "inner-direct-model"


@pytest.mark.asyncio
async def test_dispatch_routes_sub_teams_on_the_leaders_the_build_loaded():
    nested_agent = _agent()
    team_agents = {"team-nested": nested_agent}

    async def _build(**_: object) -> dict:
        built = {"model": None, "members": [_team("team-nested", [_member("inner")])]}
        built[agno.TEAM_AGENTS_ARG] = dict(team_agents)
        return built

    nested = AsyncMock(return_value=[])
    agent = _agent()
    agent.framework = None
    agent.model_copy = lambda: _agent()
    task = _task("task-team", extension={"llm_gateway": ROUTE})
    gr.take_route(task)
    with (
        patch.object(agno, "build_agent_args", _build),
        patch.object(gr, "route_nested_teams", nested),
    ):
        args = await dispatch.dispatch_get_args(agent=agent, task=task)
        assert agno.TEAM_AGENTS_ARG not in args
        load = nested.await_args.args[3]
        assert await load("team-nested") is nested_agent
        # no route: nothing is routed, and the loaded leaders still never reach the agno Team
        args = await dispatch.dispatch_get_args(agent=agent, task=_task("task-plain"))
    assert nested.await_count == 1 and agno.TEAM_AGENTS_ARG not in args
