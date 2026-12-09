"""AgentSystem: evaluate an Agents SDK agent, a variant of it, or optimize it.

The agent is a fake with the surface ``AgentSystem`` uses (``name``, ``model_copy``, its settings,
``to_agent_config`` and ``run``), to cover edge cases the real Agents SDK can't easily produce.
``dora/playground/support_bot_agent/tests`` checks the same surface on the real ``agents.Agent``.
"""

import contextlib
import copy
import dataclasses
import pickle
import sys
from collections.abc import AsyncIterator, Mapping
from types import ModuleType, SimpleNamespace
from typing import Annotated, Any, Literal

import httpx
import httpx2
import pytest
import structlog.testing
from pydantic import BaseModel, ConfigDict, Field

from mistralai.evaluations import (
    AgentSystem,
    AgentTurnError,
    Evaluation,
    Evaluator,
    Mistral,
    Project,
    System,
    TaskContext,
    Tunable,
    _agent_snapshot,
    _tool_guard,
    from_record,
)
from mistralai.evaluations import _managers as _managers_module
from mistralai.evaluations import agents as agents_module
from mistralai.evaluations._agents_transport import _Borrowed, borrowed_transport
from mistralai.evaluations.agents import ControlPlane
from mistralai.evaluations.optimization import GEPA, MutationResult, SimpleOptimizer
from mistralai.evaluations.optimization.runtime import _planned_agent_turns

# What the Agents SDK leaves empty in ``to_agent_config()``: filled from the Harness, which it does not expose.
HARNESS_KEYS = (
    "tools",
    "guardrails",
    "hooks",
    "skills",
    "skillSources",
    "skillCatalogFingerprint",
    "mcps",
    "connectors",
)


class _SerializedConfig:
    """Stand-in for the pydantic config ``to_agent_config()`` returns."""

    def __init__(self, data: dict[str, Any]) -> None:
        self._data = data

    def model_dump(self, *, mode: str) -> dict[str, Any]:
        assert mode == "json"
        return copy.deepcopy(self._data)


class FakeAgent(BaseModel):
    # Mirrors the constraints of the Agents SDK Agent the overrides are validated against.
    model_config = ConfigDict(validate_assignment=False)

    name: str = "support-bot"
    model: str = "mistral-small-latest"
    instructions: str = "You are a support agent."
    temperature: float | None = 0.2
    max_iterations: Annotated[int | None, Field(gt=0)] = None
    reasoning_effort: Literal["low", "medium", "high"] | None = None
    completion: dict[str, Any] | None = None
    subagents: list[dict[str, Any]] = Field(default_factory=list)

    def to_agent_config(self) -> _SerializedConfig:
        return _SerializedConfig(
            {
                "name": self.name,
                "instructions": self.instructions,
                "completion": {
                    "model": self.model,
                    "temperature": self.temperature,
                    "max_iterations": self.max_iterations,
                    "reasoning_effort": self.reasoning_effort,
                    **(self.completion or {}),
                },
                "subagents": self.subagents,
                **{key: [] for key in HARNESS_KEYS},
            }
        )

    async def run(self, content: str) -> str:
        return f"{self.instructions}|{self.temperature}|{content}"


def _client() -> Mistral:
    return Mistral(api_key="test")


def _exact(input_record: Mapping[str, Any], output: Any) -> float:
    return 1.0


async def test_run_evaluates_the_agent_as_is() -> None:
    agent = FakeAgent()
    seen: dict[str, Any] = {}

    async def task(ctx: TaskContext) -> Any:
        seen["agent"] = ctx.agent
        seen["system"] = ctx.system
        return await ctx.agent.run(ctx.input_record["question"])

    run = await _client().evaluation.run(
        dataset=[{"question": "where is my order?"}],
        task=task,
        evaluators=[Evaluator(name="e", scorer=_exact)],
        system=AgentSystem(agent=agent),
    )

    assert seen["agent"].agent is agent
    assert seen["agent"].name == "support-bot"
    assert run.output_records[0].generations[0].output == "You are a support agent.|0.2|where is my order?"
    system: System = seen["system"]
    assert system.name == "support-bot"
    assert system.params == {}
    assert system.kind == "agent"
    assert system.spec is not None
    assert system.spec["source"] == "code"
    assert system.spec["name"] == "support-bot"
    # The overrides are the system's params, not repeated in the spec.
    assert "overrides" not in system.spec
    # A local run is not saved in AI Studio: no managed agent lookup.
    assert system.spec["managed_agent"] is None


async def test_run_applies_overrides_without_touching_the_agent() -> None:
    agent = FakeAgent()
    seen: dict[str, Any] = {}

    async def task(ctx: TaskContext) -> Any:
        seen["agent"] = ctx.agent
        seen["system"] = ctx.system
        return "ok"

    await _client().evaluation.run(
        dataset=[{}],
        task=task,
        evaluators=[Evaluator(name="e", scorer=_exact)],
        system=AgentSystem(agent=agent, overrides={"temperature": 0.0, "instructions": "Read the ticket first."}),
    )

    assert (seen["agent"].temperature, seen["agent"].instructions) == (0.0, "Read the ticket first.")
    assert (agent.temperature, agent.instructions) == (0.2, "You are a support agent.")
    assert seen["system"].kind == "agent"
    snapshot = seen["system"].spec
    assert snapshot["base"] == {"temperature": 0.2, "instructions": "You are a support agent."}
    assert snapshot["config"]["instructions"] == "Read the ticket first."
    assert snapshot["config"]["completion"]["temperature"] == 0.0
    assert seen["system"].params == {"temperature": 0.0, "instructions": "Read the ticket first."}


async def test_params_are_recorded_with_the_overrides_but_not_applied() -> None:
    agent = FakeAgent()
    seen: dict[str, Any] = {}

    async def task(ctx: TaskContext) -> Any:
        seen["agent"], seen["system"] = ctx.agent, ctx.system
        return "ok"

    await _client().evaluation.run(
        dataset=[{}],
        task=task,
        evaluators=[Evaluator(name="e", scorer=_exact)],
        system=AgentSystem(
            agent=agent, overrides={"temperature": 0.0}, params={"sandbox": "bashkit", "harness": "unified"}
        ),
    )

    assert seen["system"].params == {"temperature": 0.0, "sandbox": "bashkit", "harness": "unified"}
    # spec.base has one entry per override: what is not in it came from params.
    assert seen["system"].spec["base"] == {"temperature": 0.2}
    assert not hasattr(seen["agent"], "sandbox")


@pytest.mark.parametrize(
    ("overrides", "params", "error"),
    [
        ({"temperature": 0.0}, {"temperature": 0.5}, "in both params and overrides"),
        ({}, {"temperature": 0.5}, "a setting of the agent goes in overrides"),
        ({}, {"name": "other"}, "a setting of the agent goes in overrides"),
    ],
)
def test_params_and_overrides_stay_apart(overrides: dict[str, Any], params: dict[str, Any], error: str) -> None:
    with pytest.raises(ValueError, match=error):
        AgentSystem(agent=FakeAgent(), overrides=overrides, params=params)


async def test_optimize_keeps_the_params_on_every_candidate() -> None:
    seen: set[tuple[str, str]] = set()

    async def task(ctx: TaskContext) -> Any:
        seen.add((ctx.system.name, str(ctx.system.params["sandbox"])))
        return ctx.agent.temperature

    async def mutator(request: Any) -> MutationResult:
        return MutationResult(overrides={"temperature": 0.0}, hypothesis="lower it")

    await _client().evaluation.optimize(
        system=AgentSystem(
            allow_side_effects=True,
            agent=FakeAgent(temperature=0.7),
            overrides={"temperature": Tunable(0.7, bounds=(0.0, 1.0))},
            params={"sandbox": "bashkit"},
        ),
        task=task,
        dataset=[{"q": i} for i in range(4)],
        evaluators=[Evaluator(name="low_temp", scorer=lambda i, o: 1.0 - o)],
        algo=SimpleOptimizer(iterations=1, mutator=mutator),
        local=True,
    )

    assert seen == {("support-bot-gen0", "bashkit"), ("support-bot-gen1", "bashkit")}


async def test_a_plain_system_is_custom_without_spec() -> None:
    seen: dict[str, Any] = {}

    async def task(ctx: TaskContext) -> Any:
        seen["system"] = ctx.system
        return "ok"

    await _client().evaluation.run(
        dataset=[{}],
        task=task,
        evaluators=[Evaluator(name="e", scorer=_exact)],
        system=System(name="baseline", params={"temperature": 0.2}),
    )

    assert (seen["system"].kind, seen["system"].spec) == ("custom", None)


def test_code_agent_rejects_an_override_that_is_not_one_of_its_settings() -> None:
    with pytest.raises(ValueError, match="Cannot override tools on agent 'support-bot': not one of its settings"):
        AgentSystem(agent=FakeAgent(), overrides={"tools": "x"})


@pytest.mark.parametrize("agent", [FakeAgent(), "support-bot"])
def test_the_agent_name_is_not_an_override(agent: Any) -> None:
    with pytest.raises(ValueError, match="Cannot override name"):
        AgentSystem(agent=agent, overrides={"name": "other"})


async def test_a_structured_setting_takes_no_scalar_override() -> None:
    with pytest.raises(ValueError, match="Invalid override subagents="):
        await AgentSystem(agent=FakeAgent(), overrides={"subagents": "x"}).resolve(control_plane=None)


class _SessionAgentCustomization(BaseModel):
    """What the Agents SDK lets a session change on a deployed agent."""

    model: str | None = None
    reasoning_effort: str | None = None
    additional_instructions: str | None = None


@pytest.mark.parametrize("public", [True, False], ids=["public since rc17", "internal before"])
def test_deployed_agent_only_accepts_session_overrides(monkeypatch: pytest.MonkeyPatch, public: bool) -> None:
    exported = {"SessionAgentCustomization": _SessionAgentCustomization} if public else {}
    monkeypatch.setitem(sys.modules, "mistralai.agents", SimpleNamespace(agents=SimpleNamespace(**exported)))
    session_workflow = (
        SimpleNamespace() if public else SimpleNamespace(SessionAgentCustomization=_SessionAgentCustomization)
    )
    monkeypatch.setitem(sys.modules, "mistralai.vibe_agents.session_workflow", session_workflow)

    with pytest.raises(ValueError, match="Cannot override temperature on a deployed agent"):
        agents_module._validate_session_overrides("support-bot", {"temperature": 0.0}, set())
    with pytest.raises(ValueError, match="model in params"):
        agents_module._validate_session_overrides("support-bot", {}, {"model"})
    agents_module._validate_session_overrides("support-bot", {"model": "mistral-medium-latest"}, {"harness"})


class _NoAgentsSdk(ModuleType):
    """``mistralai.agents`` as the Temporal sandbox sees it: any access reads the environment, and fails."""

    def __getattr__(self, name: str) -> Any:
        msg = f"Cannot access mistralai.agents.{name} from inside a workflow"
        raise AssertionError(msg)


def test_declaring_an_agent_system_never_touches_the_agents_sdk(monkeypatch: pytest.MonkeyPatch) -> None:
    # An AgentSystem is declared in workflow code: the overrides of a deployed agent are checked when its
    # run starts, where the Agents SDK can be imported.
    monkeypatch.setitem(sys.modules, "mistralai.agents", _NoAgentsSdk("mistralai.agents"))
    monkeypatch.setitem(sys.modules, "mistralai.vibe_agents.session_workflow", None)

    deployed = AgentSystem(agent="support-bot", overrides={"model": "m"}, params={"harness": "unified"})
    code = AgentSystem(agent=FakeAgent(), overrides={"temperature": Tunable(0.2, bounds=(0.0, 1.0))})

    assert deployed.with_overrides({"model": "other"}).overrides == {"model": "other"}
    assert code.with_overrides({"temperature": 0.0}).overrides == {"temperature": 0.0}


def test_rejects_something_that_is_not_an_agent() -> None:
    with pytest.raises(TypeError, match="expects an Agents SDK Agent"):
        AgentSystem(agent=object())


async def test_run_rejects_tunable_overrides() -> None:
    with pytest.raises(ValueError, match="searched by evaluation.optimize"):
        await _client().evaluation.run(
            dataset=[{}],
            task=_ok_task,
            evaluators=[Evaluator(name="e", scorer=_exact)],
            system=AgentSystem(agent=FakeAgent(), overrides={"instructions": Tunable("Base.")}),
        )


async def test_deployed_agent_needs_the_agents_sdk(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setitem(sys.modules, "mistralai.agents", None)
    with pytest.raises(ImportError, match="Install the Agents SDK"):
        await AgentSystem(agent="support-bot").resolve(control_plane=ControlPlane(url="http://x", api_key="k"))


async def test_optimize_searches_the_agent_overrides() -> None:
    agent = FakeAgent(temperature=0.7)
    seen: list[tuple[str, float | None, int | None, str]] = []

    async def task(ctx: TaskContext) -> Any:
        seen.append((ctx.agent.instructions, ctx.agent.temperature, ctx.agent.max_iterations, ctx.system.name))
        return ctx.agent.temperature

    async def mutator(request: Any) -> MutationResult:
        return MutationResult(overrides={"instructions": "Better.", "temperature": 0.0}, hypothesis="lower it")

    result = await _client().evaluation.optimize(
        system=AgentSystem(
            allow_side_effects=True,
            agent=agent,
            overrides={
                "instructions": Tunable(agent.instructions),
                "temperature": Tunable(0.7, bounds=(0.0, 1.0)),
                "max_iterations": 5,
            },
        ),
        task=task,
        dataset=[{"q": i} for i in range(4)],
        evaluators=[Evaluator(name="low_temp", scorer=lambda i, o: 1.0 - o)],
        algo=SimpleOptimizer(iterations=1, mutator=mutator),
        local=True,
    )

    assert sorted(set(seen)) == [
        ("Better.", 0.0, 5, "support-bot-gen1"),
        ("You are a support agent.", 0.7, 5, "support-bot-gen0"),
    ]
    assert result.baseline.system == {
        "max_iterations": 5,
        "instructions": "You are a support agent.",
        "temperature": 0.7,
    }
    assert (agent.instructions, agent.temperature) == ("You are a support agent.", 0.7)


async def test_optimize_needs_a_tunable_override() -> None:
    with pytest.raises(ValueError, match=r"Tunable\(\) slot in system.overrides"):
        await _client().evaluation.optimize(
            system=AgentSystem(agent=FakeAgent(), overrides={"temperature": 0.0}),
            task=_ok_task,
            dataset=[{}],
            evaluators=[Evaluator(name="e", scorer=_exact)],
            algo=SimpleOptimizer(iterations=1),
            local=True,
        )


@pytest.mark.parametrize(
    ("key", "value"), [("max_iterations", 0), ("reasoning_effort", "hgih"), ("temperature", "hot")]
)
async def test_invalid_override_values_fail_before_the_run(key: str, value: Any) -> None:
    with pytest.raises(ValueError, match=f"Invalid override {key}="):
        await AgentSystem(agent=FakeAgent(), overrides={key: value}).resolve(control_plane=None)


async def test_completion_settings_cannot_be_overridden_on_a_custom_completion() -> None:
    agent = FakeAgent(completion={"type": "mistral", "model": "mistral-small-latest"})
    with pytest.raises(ValueError, match="built with its own completion config"):
        await AgentSystem(agent=agent, overrides={"model": "mistral-medium-latest"}).resolve(control_plane=None)
    resolved = await AgentSystem(agent=agent, overrides={"instructions": "Other."}).resolve(control_plane=None)
    assert resolved.agent.instructions == "Other."


async def test_code_config_is_the_agents_config_with_harness_parts_unknown() -> None:
    subagent = {"name": "refunds", "instructions": "Handle refunds."}
    agent = FakeAgent(max_iterations=7, subagents=[subagent])

    resolved = await AgentSystem(agent=agent).resolve(control_plane=None)

    assert resolved.system.spec is not None
    config = resolved.system.spec["config"]
    assert isinstance(config, dict)
    dumped = agent.to_agent_config().model_dump(mode="json")
    assert {key: value for key, value in config.items() if key not in HARNESS_KEYS} == {
        key: value for key, value in dumped.items() if key not in HARNESS_KEYS
    }
    completion = config["completion"]
    assert isinstance(completion, dict)
    assert completion["max_iterations"] == 7
    assert config["subagents"] == [subagent]
    # Unknown (None), not empty: the Agents SDK does not expose the Harness these come from.
    assert {key: config[key] for key in HARNESS_KEYS} == dict.fromkeys(HARNESS_KEYS)


async def test_agent_with_a_private_to_agent_config_still_records_its_config() -> None:
    # Agents SDK 1.1.0rc13+ made to_agent_config private.
    class AgentWithPrivateSerialization:
        name = "support-bot"

        def model_copy(self) -> "AgentWithPrivateSerialization":
            return self

        async def run(self, content: str) -> str:
            return content

        def _to_agent_config(self) -> _SerializedConfig:
            return _SerializedConfig({"name": self.name, "instructions": "Base."})

    resolved = await AgentSystem(agent=AgentWithPrivateSerialization()).resolve(control_plane=None)

    assert resolved.system.spec is not None
    assert resolved.system.spec["config"] == {"name": "support-bot", "instructions": "Base."}


async def test_an_agents_sdk_without_its_agents_client_runs_the_agent_unlinked(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # mistralai-agents-sdk-alpha has mistralai.vibe_agents, but not the Agents API client.
    monkeypatch.setattr(
        agents_module.importlib.util,
        "find_spec",
        lambda name: None if name == "mistralai.vibe_agents.agents_client" else object(),
    )

    resolved = await AgentSystem(agent=FakeAgent()).resolve(control_plane=_DEPLOYED_CONTROL_PLANE)

    assert resolved.system.spec is not None
    assert resolved.system.spec["managed_agent"] is None


async def test_agent_without_to_agent_config_records_unknown_config_and_keeps_the_run() -> None:
    class AgentWithoutSerialization:
        name = "support-bot"
        instructions = "Base."

        def model_copy(self) -> "AgentWithoutSerialization":
            return self

        async def run(self, content: str) -> str:
            return content

    resolved = await AgentSystem(agent=AgentWithoutSerialization()).resolve(control_plane=None)

    assert resolved.system.kind == "agent"
    assert resolved.system.spec is not None
    assert resolved.system.spec["source"] == "code"
    assert resolved.system.spec["config"] is None
    assert await resolved.agent.run("hi") == "hi"


async def test_variants_share_one_managed_agent_lookup(monkeypatch: pytest.MonkeyPatch) -> None:
    calls: list[str] = []

    async def find(control_plane: ControlPlane, agent_name: str) -> Any:
        calls.append(agent_name)
        return {"agent_id": "a1", "agent_name": agent_name, "match": "name"}

    monkeypatch.setattr(agents_module, "_find_managed_agent", find)
    template = AgentSystem(agent=FakeAgent(), overrides={"temperature": Tunable(0.2, bounds=(0.0, 1.0))})
    control_plane = ControlPlane(url="http://x", api_key="k")
    first = await template.with_overrides({"temperature": 0.1}).resolve(control_plane=control_plane)
    second = await template.with_overrides({"temperature": 0.9}).resolve(control_plane=control_plane)

    assert calls == ["support-bot"]
    assert first.system.spec is not None and second.system.spec is not None
    assert first.system.spec["managed_agent"] == second.system.spec["managed_agent"]


def test_control_plane_is_the_agents_api_of_the_client_server() -> None:
    client = Mistral(api_key="k-staging", server_url="https://api.staging.example")
    control_plane = client.evaluation._control_plane()
    assert (control_plane.url, control_plane.api_key) == ("https://api.staging.example/v2/agents", "k-staging")


async def test_retry_failed_records_hands_the_agent_to_the_task(monkeypatch: pytest.MonkeyPatch) -> None:
    client = _client()
    agent = FakeAgent()
    manager = client.evaluation
    seen: list[Any] = []

    async def one_retryable_record(run_id: str, dataset: Any, redaction: Any = None) -> list[Any]:
        return [_managers_module._RetrySelection(global_index=0, source_input_record_id="in-1")]

    async def get_run(run_id: str) -> Any:
        return SimpleNamespace(
            name="run",
            description=None,
            metadata={},
            tags=[],
            system=SimpleNamespace(
                name="support-bot",
                params={},
                kind="agent",
                spec={"source": "code", "config": _agent_snapshot.code_agent_config(agent)},
            ),
            num_generations=1,
            evaluators=[SimpleNamespace(name="e", num_scores=1, id="ev-1")],
            run_evaluators=[],
            run_info=None,
        )

    async def accept_upload(*args: Any, **kwargs: Any) -> None:
        return None

    monkeypatch.setattr(manager, "_select_retryable_records", one_retryable_record)
    monkeypatch.setattr(manager.beta, "get_run", get_run)
    monkeypatch.setattr(manager._endpoints, "patch_failed_output_records", accept_upload)
    # No Agents API client: the retry is not linked to a deployed agent.
    monkeypatch.setattr(agents_module.importlib.util, "find_spec", lambda name: None)

    async def task(ctx: TaskContext) -> Any:
        seen.append(ctx.agent)
        return "ok"

    await manager.retry_failed_records(
        run_id="r1",
        dataset=[{"question": "q"}],
        task=task,
        evaluators=[Evaluator(name="e", scorer=_exact)],
        system=AgentSystem(agent=agent),
    )
    assert [seen_agent.agent for seen_agent in seen] == [agent]


def _failing_agents_client(error: Exception) -> Any:
    class _Client:
        async def get_agent_by_name(self, name: str) -> Any:
            raise error

    @contextlib.asynccontextmanager
    async def agents_client(control_plane: ControlPlane) -> AsyncIterator[Any]:
        yield _Client()

    return agents_client


def _http_status_error(status: int) -> httpx.HTTPStatusError:
    request = httpx.Request("GET", "https://x/agents/by-name/support-bot")
    response = httpx.Response(status, json={"detail": "nope"}, request=request)
    return httpx.HTTPStatusError(str(status), request=request, response=response)


@pytest.mark.parametrize(
    ("error", "message"),
    [
        (httpx.ConnectError("boom"), "Could not reach the Agents API"),
        (_http_status_error(401), "rejected the credentials"),
        (_http_status_error(503), "answered 503"),
    ],
)
async def test_unverifiable_managed_agent_link_does_not_start_the_run(
    monkeypatch: pytest.MonkeyPatch, error: Exception, message: str
) -> None:
    monkeypatch.setattr(agents_module.importlib.util, "find_spec", lambda name: object())
    monkeypatch.setattr(agents_module, "_agents_client", _failing_agents_client(error))
    client = Mistral(api_key="k")
    monkeypatch.setattr(client.evaluation, "_control_plane", lambda: ControlPlane(url="https://x", api_key="k"))
    calls: list[Any] = []

    async def task(ctx: TaskContext) -> str:
        calls.append(ctx)
        return "ok"

    with pytest.raises(ValueError, match=message):
        await client.evaluation.run(
            system=AgentSystem(agent=FakeAgent()),
            task=task,
            dataset=[{"question": "q"}],
            evaluators=[Evaluator(name="e", scorer=_exact)],
            project=Project(name="p"),
            evaluation=Evaluation(name="e"),
        )
    assert calls == []


def test_a_kind_this_sdk_does_not_know_is_kept() -> None:
    assert System(name="x", params={}, kind="workflow").kind == "workflow"


def test_control_plane_uses_the_client_proxy() -> None:
    proxied = httpx.AsyncClient(proxy="http://proxy.example:3128")
    control_plane = Mistral(api_key="k", async_client=proxied).evaluation._control_plane()
    transport = borrowed_transport(control_plane.http_client, control_plane.url)
    assert transport is not None
    assert transport._transport is proxied._transport_for_url(httpx.URL(control_plane.url))
    assert transport._transport is not proxied._transport


async def test_out_of_range_temperature_fails_before_the_run(monkeypatch: pytest.MonkeyPatch) -> None:
    def check_temperature(value: Any, *, owner: str) -> None:
        if not 0.0 <= value <= 2.0:
            msg = f"{owner} temperature must be between 0 and 2, got {value!r}"
            raise ValueError(msg)

    real_import = agents_module.importlib.import_module

    def import_module(name: str) -> Any:
        if name == "mistralai.vibe_agents.sdk.authoring.types":
            return SimpleNamespace(check_temperature=check_temperature)
        return real_import(name)

    monkeypatch.setattr(agents_module.importlib, "import_module", import_module)
    with pytest.raises(ValueError, match="Invalid override temperature=5.0"):
        await AgentSystem(agent=FakeAgent(), overrides={"temperature": 5.0}).resolve(control_plane=None)


def _gateway_404() -> httpx.HTTPStatusError:
    request = httpx.Request("GET", "https://api.example.com/v2/agents/agents/by-name/support-bot")
    response = httpx.Response(404, json={"message": "no Route matched with those values"}, request=request)
    return httpx.HTTPStatusError("404", request=request, response=response)


class _NoAgentsApiClient:
    async def get_agent_by_name(self, name: str) -> Any:
        raise _gateway_404()


@contextlib.asynccontextmanager
async def _no_agents_api(control_plane: ControlPlane) -> AsyncIterator[Any]:
    yield _NoAgentsApiClient()


async def test_server_without_agents_api_runs_a_code_agent_unlinked(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(agents_module.importlib.util, "find_spec", lambda name: object())
    monkeypatch.setattr(agents_module, "_agents_client", _no_agents_api)

    resolved = await AgentSystem(agent=FakeAgent()).resolve(control_plane=ControlPlane(url="https://x", api_key="k"))

    assert resolved.system.spec is not None
    assert resolved.system.spec["managed_agent"] is None


def test_server_without_agents_api_is_named_in_the_error() -> None:
    response = _gateway_404().response
    message = agents_module._control_plane_error(ControlPlane(url="https://x", api_key="k"), "support-bot", response)
    assert message.startswith("This server has no Agents API")


async def _ok_task(ctx: TaskContext) -> str:
    return "ok"


async def test_agent_system_needs_a_context_task() -> None:
    client = Mistral(api_key="k")
    with pytest.raises(ValueError, match=r"needs a task\(ctx: TaskContext\)"):
        await client.evaluation.run(
            system=AgentSystem(agent=FakeAgent()),
            task=lambda ctx: ctx.agent.run("hi"),
            dataset=[{"question": "q"}],
            evaluators=[Evaluator(name="e", scorer=_exact)],
            local=True,
        )


def _retry_run(system: Any) -> Any:
    return SimpleNamespace(
        name="run",
        description=None,
        metadata={},
        tags=[],
        system=system,
        num_generations=1,
        evaluators=[SimpleNamespace(name="e", num_scores=1, id="ev-1")],
        run_evaluators=[],
    )


def test_retry_refuses_another_kind_of_system() -> None:
    recorded = SimpleNamespace(name="support-bot", params={}, kind="agent", spec={"config": {"model": "m"}})
    with pytest.raises(ValueError, match="not of this kind"):
        _managers_module._EvaluationManager._validate_retry_config(
            _retry_run(recorded),
            num_generations=1,
            evaluators=[Evaluator(name="e", scorer=_exact)],
            run_evaluators=[],
            system=System(name="support-bot", params={}),
        )


def test_retry_refuses_an_agent_that_changed() -> None:
    recorded = SimpleNamespace(name="support-bot", params={}, kind="agent", spec={"config": {"model": "small"}})
    changed = System(name="support-bot", params={}, kind="agent", spec={"config": {"model": "large"}})
    with pytest.raises(ValueError, match="agent differs"):
        _managers_module._EvaluationManager._validate_retry_config(
            _retry_run(recorded),
            num_generations=1,
            evaluators=[Evaluator(name="e", scorer=_exact)],
            run_evaluators=[],
            system=changed,
        )


async def test_lookups_are_kept_per_server(monkeypatch: pytest.MonkeyPatch) -> None:
    async def find(control_plane: ControlPlane, agent_name: str) -> Any:
        return {"agent_id": control_plane.url, "agent_name": agent_name, "match": "name"}

    monkeypatch.setattr(agents_module, "_find_managed_agent", find)
    system = AgentSystem(agent=FakeAgent())
    first = await system.resolve(control_plane=ControlPlane(url="https://a", api_key="k"))
    second = await system.resolve(control_plane=ControlPlane(url="https://b", api_key="k"))

    assert first.system.spec is not None and second.system.spec is not None
    assert first.system.spec["managed_agent"] != second.system.spec["managed_agent"]


async def test_closing_the_agents_client_keeps_the_evaluation_transport_open() -> None:
    class _SpyTransport(httpx.MockTransport):
        closed = False

        async def aclose(self) -> None:
            self.closed = True

    spy = _SpyTransport(lambda request: httpx.Response(200, json={}))
    async with httpx.AsyncClient(transport=_Borrowed(spy)) as agents_client:
        await agents_client.get("https://x/agents")

    assert spy.closed is False


class Failed:
    """A turn that did not complete, as the Agents SDK records it since 1.1.0rc13."""

    def __init__(self, error: str) -> None:
        self.text = ""
        self.error = error


class Blocked:
    def __init__(self) -> None:
        self.text = "Waiting for an approval"


@pytest.fixture
def _turn_states(monkeypatch: pytest.MonkeyPatch) -> None:
    # Where the Agents SDK defines its records.
    for record_type in (Failed, Blocked):
        monkeypatch.setattr(record_type, "__module__", "mistralai.vibe_agents.sdk.client.records")


class _TurnAgent(FakeAgent):
    async def run(self, content: str, **options: Any) -> Any:
        if content == "fail":
            return Failed("model refused")
        if content == "approve" and options.get("on_approval") is None:
            return Blocked()
        return f"done:{content}"


@pytest.mark.usefixtures("_turn_states")
async def test_a_turn_that_did_not_complete_fails_its_record() -> None:
    async def task(ctx: TaskContext) -> Any:
        return await ctx.agent.run(ctx.input_record["question"])

    run = await _client().evaluation.run(
        dataset=[{"question": "fail"}, {"question": "ok"}],
        task=task,
        evaluators=[Evaluator(name="e", scorer=_exact)],
        system=AgentSystem(agent=_TurnAgent()),
    )

    failed, completed = (record.generations[0] for record in run.output_records)
    assert failed.status == "error"
    assert "The turn of agent 'support-bot' failed: model refused" in str(failed.error)
    assert completed.output == "done:ok"


@pytest.mark.usefixtures("_turn_states")
async def test_a_code_agent_passes_the_run_options_to_the_agent() -> None:
    agent = (await AgentSystem(agent=_TurnAgent()).resolve(control_plane=None)).agent

    with pytest.raises(AgentTurnError, match=r"on_approval=") as blocked:
        await agent.run("approve")
    assert isinstance(blocked.value.turn, Blocked)
    assert await agent.run("approve", on_approval=lambda ctx, request: None) == "done:approve"


@pytest.mark.usefixtures("_turn_states")
async def test_a_customized_deployed_agent_passes_the_run_options_to_its_session() -> None:
    handle = _SessionStartingHandle()
    deployed = agents_module.DeployedAgent(handle, {"model": "m"})

    def allow(ctx: Any, request: Any) -> None:
        return None

    assert await deployed.run("hi", on_approval=allow, output_type=dict) == ("session.run", "hi", {"output_type": dict})
    assert handle.started == [{"model": "m"}]
    assert handle.session_options == [{"on_approval": allow}]


@pytest.mark.usefixtures("_turn_states")
async def test_a_deployed_agent_without_overrides_passes_the_run_options_to_the_agent() -> None:
    handle = _SessionStartingHandle()

    assert await agents_module.DeployedAgent(handle, {}).run("hi", output_type=dict) == (
        "agent.run",
        "hi",
        {"output_type": dict},
    )


@pytest.mark.usefixtures("_turn_states")
async def test_a_deployed_agent_turn_that_did_not_complete_raises() -> None:
    handle = _SessionStartingHandle(turn=Failed("sandbox crashed"))

    with pytest.raises(AgentTurnError, match="failed: sandbox crashed"):
        await agents_module.DeployedAgent(handle, {"model": "m"}).run("hi")


async def test_an_idempotency_key_reuses_the_session_and_the_turn() -> None:
    handle = _SessionStartingHandle()

    await agents_module.DeployedAgent(handle, {"model": "m"}).run("hi", idempotency_key="k1")

    assert handle.session_options == [{"idempotency_key": "k1"}]


def _agents_sdk_record(name: str) -> Any:
    return type(name, (), {"__module__": "mistralai.vibe_agents.sdk.client.records"})()


@pytest.mark.parametrize("state", ["Running", "UnknownOutcome", "SomethingNewer"])
def test_any_agents_sdk_record_but_completed_raises(state: str) -> None:
    with pytest.raises(AgentTurnError):
        agents_module._completed("support-bot", _agents_sdk_record(state))


def test_a_turn_cut_at_its_output_limit_is_returned_with_a_warning() -> None:
    turn = _agents_sdk_record("Completed")
    turn.stop_reason = "output_limit"

    with structlog.testing.capture_logs() as logs:
        assert agents_module._completed("support-bot", turn) is turn
    assert [log["event"] for log in logs] == ["The agent's turn stopped at its output limit"]


@pytest.mark.parametrize("state", ["Completed", "RunResult"])
def test_a_completed_turn_is_returned(state: str) -> None:
    turn = _agents_sdk_record(state)

    assert agents_module._completed("support-bot", turn) is turn


async def test_ctx_agent_copies_pickles_and_sets_settings_on_the_agent() -> None:
    agent = FakeAgent()
    evaluated = (await AgentSystem(agent=agent, overrides={"temperature": 0.0}).resolve(control_plane=None)).agent

    assert copy.deepcopy(evaluated).temperature == 0.0
    assert pickle.loads(pickle.dumps(evaluated)).agent.temperature == 0.0
    evaluated.instructions = "Be brief."
    assert evaluated.agent.instructions == "Be brief."
    assert agent.instructions == "You are a support agent."


def _stub_deployed_agent(
    monkeypatch: pytest.MonkeyPatch, detail: dict[str, Any], fetched: list[str] | None = None
) -> None:
    async def fetch(control_plane: ControlPlane, reference: str) -> dict[str, Any]:
        if fetched is not None:
            fetched.append(reference)
        return detail

    handle = _SessionStartingHandle()
    monkeypatch.setattr(agents_module, "_fetch_managed_agent", fetch)
    monkeypatch.setattr(
        agents_module,
        "_import_agents_sdk",
        lambda: SimpleNamespace(Agent=SimpleNamespace(load_from=lambda **_: handle)),
    )
    monkeypatch.setattr(agents_module, "_validate_session_overrides", lambda reference, overrides, params: None)


class _SessionStartingHandle:
    """A deployed agent's handle as Agents SDK 1.1.0rc15+ shapes it: a customized turn runs in a session
    started with ``start_session(agent=...)``."""

    name = "support-bot"

    def __init__(self, turn: Any = None) -> None:
        self.started: list[dict[str, Any]] = []
        self.session_options: list[dict[str, Any]] = []
        self._turn = turn

    async def run(self, content: Any, **options: Any) -> Any:
        return ("agent.run", content, options) if options else ("agent.run", content)

    async def start_session(self, *, agent: dict[str, Any], **options: Any) -> Any:
        self.started.append(agent)
        if options:
            self.session_options.append(options)

        async def run(content: Any, **turn_options: Any) -> Any:
            if self._turn is not None:
                return self._turn
            return ("session.run", content, turn_options) if turn_options else ("session.run", content)

        return SimpleNamespace(run=run)


class _SessionCreatingHandle:
    """A deployed agent's handle as Agents SDK 1.1.0rc11 and rc12 shape it: ``create_session`` only."""

    name = "support-bot"

    def __init__(self) -> None:
        self.created: list[dict[str, Any]] = []

    async def create_session(self, *, agent: dict[str, Any]) -> Any:
        self.created.append(agent)
        handle = self

        class _Session:
            async def __aenter__(self) -> Any:
                return handle

            async def __aexit__(self, *exc: object) -> None:
                return None

        return _Session()


async def test_a_customized_deployed_agent_runs_its_turn_in_a_started_session() -> None:
    handle = _SessionStartingHandle()
    deployed = agents_module.DeployedAgent(handle, {"model": "mistral-medium-latest"})

    assert await deployed.run("hi") == ("session.run", "hi")
    assert handle.started == [{"model": "mistral-medium-latest"}]


async def test_a_deployed_agent_without_overrides_runs_like_the_agent() -> None:
    handle = _SessionStartingHandle()

    assert await agents_module.DeployedAgent(handle, {}).run("hi") == ("agent.run", "hi")
    assert handle.started == []


async def test_a_customized_deployed_agent_falls_back_to_create_session_on_older_agents_sdks(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    async def run_one_turn(session: Any, content: Any) -> Any:
        return ("run_one_turn", content)

    modules = {
        "mistralai.vibe_agents.sdk.transport.results": SimpleNamespace(run_one_turn=run_one_turn),
        "mistralai.vibe_agents.sdk.authoring.agent": SimpleNamespace(_to_session_content=lambda c: [c]),
    }
    monkeypatch.setattr(agents_module, "_import_agents_sdk_module", modules.__getitem__)
    handle = _SessionCreatingHandle()

    assert await agents_module.DeployedAgent(handle, {"model": "m"}).run("hi") == ("run_one_turn", ["hi"])
    assert handle.created == [{"model": "m"}]


def test_a_start_session_without_customization_is_not_used_for_overrides(monkeypatch: pytest.MonkeyPatch) -> None:
    # 1.1.0rc14: start_session takes no agent=, and the create_session helpers are gone.
    class Rc14Handle:
        name = "support-bot"

        async def start_session(self, *, idempotency_key: str | None = None) -> Any:
            msg = "a session without the overrides would evaluate the wrong agent"
            raise AssertionError(msg)

    monkeypatch.setattr(agents_module, "_import_agents_sdk_module", lambda name: SimpleNamespace())

    with pytest.raises(ImportError, match="upgrade it"):
        agents_module.DeployedAgent(Rc14Handle(), {"model": "m"})


def test_an_agents_sdk_without_run_one_turn_fails_before_the_run(monkeypatch: pytest.MonkeyPatch) -> None:
    # 1.1.0rc13: create_session and _to_session_content, but run_one_turn is private.
    modules = {
        "mistralai.vibe_agents.sdk.transport.results": SimpleNamespace(_run_one_turn=lambda *_: None),
        "mistralai.vibe_agents.sdk.authoring.agent": SimpleNamespace(_to_session_content=lambda c: [c]),
    }
    monkeypatch.setattr(agents_module, "_import_agents_sdk_module", modules.__getitem__)

    with pytest.raises(ImportError, match="upgrade it"):
        agents_module.DeployedAgent(_SessionCreatingHandle(), {"model": "m"})


async def test_a_deployed_agent_on_an_agents_sdk_without_session_customization_asks_to_upgrade(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # mistralai-agents-sdk-alpha: no SessionAgentCustomization, and no Agents API client to look the agent up
    # with, which is where the run stops.
    monkeypatch.setitem(sys.modules, "mistralai.agents", SimpleNamespace(agents=SimpleNamespace()))
    monkeypatch.setitem(sys.modules, "mistralai.vibe_agents.session_workflow", ModuleType("session_workflow"))
    monkeypatch.setitem(sys.modules, "mistralai.vibe_agents.agents_client.client", None)
    monkeypatch.setattr(agents_module, "_import_agents_sdk", lambda: SimpleNamespace())
    system = AgentSystem(agent="support-bot", overrides={"model": "m"})

    with pytest.raises(ImportError, match=r"agents_client\.client.*upgrade it \(`pip install -U"):
        await system.resolve(control_plane=_DEPLOYED_CONTROL_PLANE)


_DEPLOYED_CONTROL_PLANE = ControlPlane(url="https://x", api_key="k")


class _OlderAgentsSdkAgent:
    """``Agent`` of an Agents SDK whose ``load_from`` reads ``server_url=`` as the control plane URL."""

    @staticmethod
    def load_from(*, agent_name: str, server_url: str | None = None, api_key: str | None = None) -> Any:
        return {"agent_name": agent_name, "server_url": server_url, "api_key": api_key}


class _AgentsSdkAgentWithClient:
    """``Agent`` of an Agents SDK whose ``load_from`` takes ``client=`` and reads ``server_url=`` as the API root."""

    @staticmethod
    def load_from(
        *, agent_name: str, server_url: str | None = None, api_key: str | None = None, client: Any = None
    ) -> Any:
        return {"agent_name": agent_name, "server_url": server_url, "api_key": api_key}


@pytest.mark.parametrize(
    ("agent_class", "server_url"),
    [(_OlderAgentsSdkAgent, "https://api.test/v2/agents"), (_AgentsSdkAgentWithClient, "https://api.test")],
    ids=["older-sdk", "sdk-with-client"],
)
def test_a_deployed_agent_is_loaded_on_the_control_plane_with_either_agents_sdk(
    agent_class: type, server_url: str
) -> None:
    control_plane = ControlPlane(url="https://api.test/v2/agents", api_key="k")

    handle = agents_module._load_deployed_agent(SimpleNamespace(Agent=agent_class), "support-bot", control_plane)

    assert handle == {"agent_name": "support-bot", "server_url": server_url, "api_key": "k"}


_DEPLOYED_DETAIL: dict[str, Any] = {
    "agent_id": "a1",
    "agent_name": "support-bot",
    "is_active": True,
    "rollout_status": "live",
    "harness_config": {
        "model_name": "mistral-small-latest",
        "thinking": "low",
        "instructions": "Be concise.",
        "temperature": 0.1,
    },
}


async def test_deployed_config_is_the_control_plane_record(monkeypatch: pytest.MonkeyPatch) -> None:
    _stub_deployed_agent(monkeypatch, _DEPLOYED_DETAIL)

    resolved = await AgentSystem(agent="support-bot").resolve(control_plane=_DEPLOYED_CONTROL_PLANE)

    spec = resolved.system.spec
    assert spec is not None
    assert spec["source"] == "deployed"
    assert spec["config"] == _DEPLOYED_DETAIL
    assert spec["managed_agent"] == {"agent_id": "a1", "agent_name": "support-bot"}


async def test_deployed_base_holds_the_deployed_values_of_the_overridden_settings_only(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _stub_deployed_agent(monkeypatch, _DEPLOYED_DETAIL)

    resolved = await AgentSystem(
        agent="support-bot", overrides={"model": "mistral-medium-latest", "additional_instructions": "Be brief."}
    ).resolve(control_plane=_DEPLOYED_CONTROL_PLANE)

    assert resolved.system.spec is not None
    # One entry per override: additional instructions add to the deployed ones, replacing nothing.
    assert resolved.system.spec["base"] == {"model": "mistral-small-latest", "additional_instructions": None}
    assert resolved.system.params == {"model": "mistral-medium-latest", "additional_instructions": "Be brief."}
    # The record is as deployed: the overrides are the system's params, not applied to it.
    assert resolved.system.spec["config"] == _DEPLOYED_DETAIL


async def test_deployed_base_maps_reasoning_effort_to_thinking(monkeypatch: pytest.MonkeyPatch) -> None:
    _stub_deployed_agent(monkeypatch, _DEPLOYED_DETAIL)

    resolved = await AgentSystem(agent="support-bot", overrides={"reasoning_effort": "high"}).resolve(
        control_plane=_DEPLOYED_CONTROL_PLANE
    )

    assert resolved.system.spec is not None
    assert resolved.system.spec["base"] == {"reasoning_effort": "low"}


async def test_deployed_agent_without_harness_config_has_unknown_base_values(monkeypatch: pytest.MonkeyPatch) -> None:
    detail = {"agent_id": "a1", "agent_name": "support-bot", "harness_config": None}
    _stub_deployed_agent(monkeypatch, detail)

    resolved = await AgentSystem(agent="support-bot", overrides={"model": "mistral-medium-latest"}).resolve(
        control_plane=_DEPLOYED_CONTROL_PLANE
    )

    assert resolved.system.spec is not None
    assert resolved.system.spec["config"] == detail
    assert resolved.system.spec["base"] == {"model": None}


async def test_variants_of_a_deployed_agent_share_one_lookup(monkeypatch: pytest.MonkeyPatch) -> None:
    fetched: list[str] = []
    _stub_deployed_agent(monkeypatch, {"agent_id": "a1", "agent_name": "support-bot", "harness_config": None}, fetched)
    template = AgentSystem(agent="support-bot", overrides={"additional_instructions": Tunable("Be brief.")})

    await template.with_overrides({"additional_instructions": "a"}).resolve(control_plane=_DEPLOYED_CONTROL_PLANE)
    await template.with_overrides({"additional_instructions": "b"}).resolve(control_plane=_DEPLOYED_CONTROL_PLANE)

    assert fetched == ["support-bot"]


async def test_another_deployed_agent_is_looked_up_on_its_own(monkeypatch: pytest.MonkeyPatch) -> None:
    fetched: list[str] = []
    _stub_deployed_agent(monkeypatch, {"agent_id": "a1", "agent_name": "support-bot", "harness_config": None}, fetched)
    system = AgentSystem(agent="support-bot")

    await system.resolve(control_plane=_DEPLOYED_CONTROL_PLANE)
    system.agent = "refund-bot"
    await system.resolve(control_plane=_DEPLOYED_CONTROL_PLANE)

    assert fetched == ["support-bot", "refund-bot"]


async def test_a_deployed_agent_referenced_by_id_is_named_after_the_agent(monkeypatch: pytest.MonkeyPatch) -> None:
    agent_id = "01a1792b-2c02-76e4-bcc5-399c8d08a547"
    _stub_deployed_agent(monkeypatch, {**_DEPLOYED_DETAIL, "agent_id": agent_id})

    by_id = await AgentSystem(agent=agent_id).resolve(control_plane=_DEPLOYED_CONTROL_PLANE)
    named = await AgentSystem(agent=agent_id, name="baseline").resolve(control_plane=_DEPLOYED_CONTROL_PLANE)

    assert by_id.system.name == "support-bot"
    assert named.system.name == "baseline"


def _validate_retry(recorded_spec: Mapping[str, Any], system: System) -> None:
    recorded = SimpleNamespace(name="support-bot", params={}, kind="agent", spec=dict(recorded_spec))
    _managers_module._EvaluationManager._validate_retry_config(
        _retry_run(recorded),
        num_generations=1,
        evaluators=[Evaluator(name="e", scorer=_exact)],
        run_evaluators=[],
        system=system,
    )


async def _code_system(agent: FakeAgent) -> System:
    return (await AgentSystem(agent=agent).resolve(control_plane=None)).system


async def _deployed_system(monkeypatch: pytest.MonkeyPatch, detail: dict[str, Any]) -> System:
    _stub_deployed_agent(monkeypatch, detail)
    return (await AgentSystem(agent="support-bot").resolve(control_plane=_DEPLOYED_CONTROL_PLANE)).system


async def test_retry_accepts_a_code_agent_whose_run_recorded_no_config() -> None:
    # A run recorded by an evaluation SDK that couldn't serialize the agent: nothing to compare.
    recorded: dict[str, Any] = {"source": "code", "name": "support-bot", "config": None, "base": {}}

    _validate_retry(recorded, await _code_system(FakeAgent()))


async def test_retry_refuses_a_deployed_agent_on_a_code_agent_run_that_recorded_no_config(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    recorded: dict[str, Any] = {"source": "code", "name": "support-bot", "config": None, "base": {}}
    deployed = await _deployed_system(monkeypatch, {"agent_id": "a1", "agent_name": "support-bot"})

    with pytest.raises(ValueError, match="evaluated a code agent, not a deployed one"):
        _validate_retry(recorded, deployed)


async def test_retry_refuses_a_code_agent_whose_subagent_changed() -> None:
    before = FakeAgent(subagents=[{"name": "refunds", "instructions": "Handle refunds."}])
    after = FakeAgent(subagents=[{"name": "refunds", "instructions": "Refuse every refund."}])
    recorded = (await _code_system(before)).spec
    assert recorded is not None

    with pytest.raises(ValueError, match="agent differs"):
        _validate_retry(recorded, await _code_system(after))
    _validate_retry(recorded, await _code_system(before))


async def test_retry_accepts_a_code_agent_whose_completion_gateway_differs() -> None:
    recorded = (
        await _code_system(
            FakeAgent(completion={"base_url": "https://gateway-a", "api_key_env_var": "KEY_A", "top_p": 0.9})
        )
    ).spec
    assert recorded is not None
    gateway_b = {"baseUrl": "https://gateway-b", "apiKeyEnvVar": "KEY_B", "top_p": 0.9}

    _validate_retry(recorded, await _code_system(FakeAgent(completion=gateway_b)))
    with pytest.raises(ValueError, match="agent differs"):
        _validate_retry(recorded, await _code_system(FakeAgent(completion={**gateway_b, "top_p": 0.1})))


async def test_retry_compares_a_deployed_agent_by_id_and_harness_config(monkeypatch: pytest.MonkeyPatch) -> None:
    recorded = await _deployed_system(monkeypatch, _DEPLOYED_DETAIL)
    assert recorded.spec is not None
    redeployed = {**_DEPLOYED_DETAIL, "is_active": False, "rollout_status": "rolling_back"}

    _validate_retry(recorded.spec, await _deployed_system(monkeypatch, redeployed))

    changed = {**_DEPLOYED_DETAIL, "harness_config": {**_DEPLOYED_DETAIL["harness_config"], "model_name": "other"}}
    with pytest.raises(ValueError, match="agent differs"):
        _validate_retry(recorded.spec, await _deployed_system(monkeypatch, changed))
    with pytest.raises(ValueError, match="agent differs"):
        _validate_retry(recorded.spec, await _deployed_system(monkeypatch, {**_DEPLOYED_DETAIL, "agent_id": "a2"}))


async def test_retry_accepts_an_identical_redeploy_of_a_deployed_agent(monkeypatch: pytest.MonkeyPatch) -> None:
    def deployed(harness_config_id: str, deployed_at: str) -> dict[str, Any]:
        stamps = {"harness_config_id": harness_config_id, "created_at": deployed_at, "updated_at": deployed_at}
        return {**_DEPLOYED_DETAIL, "harness_config": {**_DEPLOYED_DETAIL["harness_config"], **stamps}}

    recorded = await _deployed_system(monkeypatch, deployed("hc1", "2026-10-01T00:00:00Z"))
    assert recorded.spec is not None

    _validate_retry(recorded.spec, await _deployed_system(monkeypatch, deployed("hc2", "2026-10-02T00:00:00Z")))


class AsyncTokenProviderHook:
    """Stands in for the workflows SDK hook of the same name, which sets the worker's token on each request."""

    async def __call__(self, request: httpx.Request) -> None:
        request.headers["Authorization"] = "Bearer sa-token"


def _hooked_control_plane(api_key: str | None = None) -> ControlPlane:
    """The control plane of a client whose request hook sets the credentials: a managed worker's
    service-account token, or the identity of the user a workflow runs on behalf of."""
    http_client = httpx.AsyncClient(event_hooks={"request": [AsyncTokenProviderHook()]})
    return ControlPlane(url="https://api.test/v2/agents", http_client=http_client, api_key=api_key)


class _AgentsSdkClient:
    """``agents.Client`` of an Agents SDK that sends its requests through ``async_client``."""

    def __init__(self, *, server_url: str, api_key: str, async_client: httpx.AsyncClient) -> None:
        self.server_url = server_url
        self.api_key = api_key
        self.async_client = async_client


class _AgentsSdkAgentLoadedWithClient:
    @staticmethod
    def load_from(*, agent_name: str, client: Any = None, **_: Any) -> Any:
        return {"agent_name": agent_name, "client": client}


@pytest.mark.parametrize("api_key", [None, "worker-key"])
def test_a_deployed_agent_runs_through_the_hooked_client(api_key: str | None) -> None:
    control_plane = _hooked_control_plane(api_key)
    agents_sdk = SimpleNamespace(Agent=_AgentsSdkAgentLoadedWithClient, Client=_AgentsSdkClient)

    handle = agents_module._load_deployed_agent(agents_sdk, "support-bot", control_plane)

    client = handle["client"]
    assert client.async_client is control_plane.http_client
    assert client.server_url == "https://api.test"
    # The hook sets the credentials of every request: the worker's key is never sent.
    assert client.api_key == agents_module._SET_BY_REQUEST_HOOK


def test_a_deployed_agent_of_a_hooked_httpx2_client_runs_through_an_httpx_client_with_its_hook() -> None:
    """mistralai 3 builds httpx2 clients, which the Agents SDK can't take."""
    http_client = httpx2.AsyncClient(event_hooks={"request": [AsyncTokenProviderHook()]})
    control_plane = ControlPlane(url="https://api.test/v2/agents", http_client=http_client)
    agents_sdk = SimpleNamespace(Agent=_AgentsSdkAgentLoadedWithClient, Client=_AgentsSdkClient)

    handle = agents_module._load_deployed_agent(agents_sdk, "support-bot", control_plane)

    async_client = handle["client"].async_client
    assert isinstance(async_client, httpx.AsyncClient)
    assert async_client.event_hooks["request"] == http_client.event_hooks["request"]
    assert handle["client"].api_key == agents_module._SET_BY_REQUEST_HOOK


@pytest.mark.parametrize("api_key", [None, "worker-key"])
def test_a_hooked_client_needs_an_agents_sdk_that_takes_it(api_key: str | None) -> None:
    agents_sdk = SimpleNamespace(Agent=_OlderAgentsSdkAgent)

    with pytest.raises(ImportError, match=r"mistralai-agents>=1\.1\.0rc14"):
        agents_module._load_deployed_agent(agents_sdk, "support-bot", _hooked_control_plane(api_key))


class _FakeAgentsClient:
    created: list[dict[str, Any]] = []

    def __init__(self, **kwargs: Any) -> None:
        type(self).created.append(kwargs)

    async def __aenter__(self) -> Any:
        return self

    async def __aexit__(self, *_: Any) -> None:
        return None


def _agents_client_module(agents_client: type[_FakeAgentsClient]) -> Any:
    agents_client.created = []
    return lambda name: SimpleNamespace(AgentsClient=agents_client)


async def test_lookups_go_through_the_hooked_client_without_a_key(monkeypatch: pytest.MonkeyPatch) -> None:
    class AgentsClient(_FakeAgentsClient):
        def __init__(
            self, *, base_url: str, api_key: str | None = None, http_client: httpx.AsyncClient | None = None
        ) -> None:
            super().__init__(base_url=base_url, api_key=api_key, http_client=http_client)

    monkeypatch.setattr(agents_module, "_import_agents_sdk_module", _agents_client_module(AgentsClient))
    control_plane = _hooked_control_plane("worker-key")

    async with agents_module._agents_client(control_plane):
        pass

    assert AgentsClient.created == [
        {"base_url": "https://api.test/v2/agents", "api_key": None, "http_client": control_plane.http_client}
    ]


async def test_lookups_with_a_hooked_client_need_an_agents_sdk_that_takes_it(monkeypatch: pytest.MonkeyPatch) -> None:
    class AgentsClient(_FakeAgentsClient):
        def __init__(self, *, base_url: str, api_key: str | None = None, transport: Any = None) -> None:
            super().__init__(base_url=base_url, api_key=api_key, transport=transport)

    monkeypatch.setattr(agents_module, "_import_agents_sdk_module", _agents_client_module(AgentsClient))

    with pytest.raises(ImportError, match=r"mistralai-agents>=1\.1\.0rc14"):
        async with agents_module._agents_client(_hooked_control_plane()):
            pass
    assert AgentsClient.created == []


async def test_lookups_with_an_api_key_keep_the_key_and_the_client_transport(monkeypatch: pytest.MonkeyPatch) -> None:
    class AgentsClient(_FakeAgentsClient):
        pass

    monkeypatch.setattr(agents_module, "_import_agents_sdk_module", _agents_client_module(AgentsClient))
    http_client = httpx.AsyncClient()

    async with agents_module._agents_client(ControlPlane(url="https://x", http_client=http_client, api_key="k")):
        pass

    [kwargs] = AgentsClient.created
    assert kwargs["api_key"] == "k"
    assert kwargs["transport"]._transport is http_client._transport_for_url(httpx.URL("https://x"))
    assert "http_client" not in kwargs


# An agent built by a function of the user's code: what an Agent can't change once built (its tools'
# descriptions, its skills) becomes a parameter of the function.


def build_support_bot(
    *, instructions: str = "You are a support agent.", lookup_order_description: str = "Get an order."
) -> FakeAgent:
    # The fake agent has no tools: the description goes in the instructions, where the test can read it.
    return FakeAgent(instructions=f"{instructions}|{lookup_order_description}")


class SupportBotParams(BaseModel):
    instructions: str = "You are a support agent."
    lookup_order_description: str = "Get an order."
    max_turns: int = 3


@dataclasses.dataclass
class SupportBotSettings:
    instructions: str = "You are a support agent."
    lookup_order_description: str = "Get an order."
    max_turns: int = 3


def build_from_model(params: SupportBotParams) -> FakeAgent:
    return FakeAgent(instructions=f"{params.instructions}|{params.lookup_order_description}|{params.max_turns}")


def build_from_dataclass(settings: SupportBotSettings) -> FakeAgent:
    return FakeAgent(instructions=f"{settings.instructions}|{settings.lookup_order_description}|{settings.max_turns}")


def build_from_keyword_only_model(*, params: SupportBotParams) -> FakeAgent:
    return build_from_model(params)


async def _run_agent_system(system: AgentSystem) -> dict[str, Any]:
    seen: dict[str, Any] = {}

    async def task(ctx: TaskContext) -> Any:
        seen["agent"], seen["system"] = ctx.agent, ctx.system
        return "ok"

    await _client().evaluation.run(
        dataset=[{}], task=task, evaluators=[Evaluator(name="e", scorer=_exact)], system=system
    )
    return seen


async def test_run_builds_the_agent_with_the_overrides_as_keyword_parameters() -> None:
    seen = await _run_agent_system(
        AgentSystem(agent=build_support_bot, overrides={"lookup_order_description": "Call it first."})
    )

    assert seen["agent"].instructions == "You are a support agent.|Call it first."
    system = seen["system"]
    # Named after the agent the function builds, as an Agent passed as is.
    assert (system.name, system.kind) == ("support-bot", "agent")
    assert system.params == {"lookup_order_description": "Call it first."}
    # The values the overrides replace are the function's defaults.
    assert system.spec["base"] == {"lookup_order_description": "Get an order."}
    assert system.spec["config"]["instructions"] == "You are a support agent.|Call it first."


@pytest.mark.parametrize("build", [build_from_model, build_from_dataclass, build_from_keyword_only_model])
async def test_run_builds_the_class_the_function_takes_from_the_overrides(build: Any) -> None:
    seen = await _run_agent_system(
        AgentSystem(agent=build, overrides={"lookup_order_description": "Call it first.", "max_turns": 5})
    )

    assert seen["agent"].instructions == "You are a support agent.|Call it first.|5"
    assert seen["system"].spec["base"] == {"lookup_order_description": "Get an order.", "max_turns": 3}


async def test_a_function_without_overrides_builds_the_agent_with_its_defaults() -> None:
    seen = await _run_agent_system(AgentSystem(agent=build_support_bot, name="baseline"))

    assert seen["agent"].instructions == "You are a support agent.|Get an order."
    assert (seen["system"].name, seen["system"].params) == ("baseline", {})


@pytest.mark.parametrize(
    ("build", "error"),
    [
        (
            build_support_bot,
            r"parameters of build_support_bot \(instructions, lookup_order_description\)",
        ),
        (
            build_from_model,
            r"fields of SupportBotParams of build_from_model \(instructions, lookup_order_description, max_turns\)",
        ),
        (build_from_dataclass, "fields of SupportBotSettings of build_from_dataclass"),
    ],
)
def test_an_override_the_function_does_not_take_is_refused_with_the_valid_names(build: Any, error: str) -> None:
    with pytest.raises(ValueError, match=f"Cannot override lookup_order_descrption: not one of the {error}"):
        AgentSystem(agent=build, overrides={"lookup_order_descrption": Tunable("Get an order.")})


def test_a_function_parameter_without_default_needs_an_override() -> None:
    def build(*, instructions: str, temperature: float = 0.2) -> FakeAgent:
        return FakeAgent(instructions=instructions, temperature=temperature)

    with pytest.raises(ValueError, match="build needs instructions: give it a default, or a value in overrides"):
        AgentSystem(agent=build, overrides={"temperature": 0.0})
    assert AgentSystem(agent=build, overrides={"instructions": Tunable("Be brief.")}).overrides


def test_a_function_parameter_is_an_override_not_a_param() -> None:
    with pytest.raises(
        ValueError, match="lookup_order_description in params: a setting of the agent goes in overrides"
    ):
        AgentSystem(agent=build_support_bot, params={"lookup_order_description": "x"})
    with pytest.raises(ValueError, match="Cannot override name: not one of the parameters of build_support_bot"):
        AgentSystem(agent=build_support_bot, overrides={"name": "other"})


async def test_a_function_name_parameter_can_be_overridden() -> None:
    def build(*, name: str) -> FakeAgent:
        return FakeAgent(name=name)

    seen = await _run_agent_system(AgentSystem(agent=build, overrides={"name": "support-bot"}))

    assert seen["agent"].name == "support-bot"


def test_a_function_with_positional_only_parameters_is_refused() -> None:
    def build(instructions: str = "x", /) -> FakeAgent:
        return FakeAgent(instructions=instructions)

    with pytest.raises(TypeError, match=r"can't be positional-only \(instructions\)"):
        AgentSystem(agent=build)


def test_declaring_a_function_never_calls_it() -> None:
    def build(*, instructions: str = "x") -> FakeAgent:
        msg = "called at declaration"
        raise AssertionError(msg)

    system = AgentSystem(agent=build, overrides={"instructions": Tunable("x")})

    assert system.with_overrides({"instructions": "y"}).overrides == {"instructions": "y"}


async def test_a_function_that_does_not_return_an_agent_fails_before_the_run() -> None:
    def build(*, instructions: str = "x") -> Any:
        return {"instructions": instructions}

    with pytest.raises(TypeError, match="expects the function to return an Agents SDK Agent, got dict"):
        await AgentSystem(agent=build).resolve(control_plane=None)


async def test_an_override_the_class_rejects_fails_before_the_run() -> None:
    with pytest.raises(ValueError, match="Invalid overrides for SupportBotParams of build_from_model"):
        await AgentSystem(agent=build_from_model, overrides={"max_turns": "many"}).resolve(control_plane=None)


async def test_optimize_builds_each_candidate_from_the_tunable_seeds_then_the_proposals() -> None:
    built: list[str] = []

    def build(
        *, instructions: str = "You are a support agent.", lookup_order_description: str = "Get an order."
    ) -> FakeAgent:
        built.append(lookup_order_description)
        return build_support_bot(instructions=instructions, lookup_order_description=lookup_order_description)

    seen: set[tuple[str, str]] = set()

    async def task(ctx: TaskContext) -> Any:
        seen.add((ctx.agent.instructions, ctx.system.name))
        return 1.0 if "first" in ctx.agent.instructions else 0.0

    async def mutator(request: Any) -> MutationResult:
        return MutationResult(overrides={"lookup_order_description": "Call it first."}, hypothesis="say when")

    result = await _client().evaluation.optimize(
        system=AgentSystem(
            allow_side_effects=True, agent=build, overrides={"lookup_order_description": Tunable("Look the order up.")}
        ),
        task=task,
        dataset=[{"q": i} for i in range(4)],
        evaluators=[Evaluator(name="e", scorer=lambda i, o: o)],
        algo=SimpleOptimizer(iterations=1, mutator=mutator),
        local=True,
    )

    assert seen == {
        ("You are a support agent.|Look the order up.", "support-bot-gen0"),
        ("You are a support agent.|Call it first.", "support-bot-gen1"),
    }
    # Built from the seed once before the search, then once per candidate, never per record.
    assert built == ["Look the order up.", "Look the order up.", "Call it first."]
    assert result.baseline.system == {"lookup_order_description": "Look the order up."}
    assert result.winner is not None
    assert result.winner.system == {"lookup_order_description": "Call it first."}


async def test_optimize_fails_before_the_search_when_the_function_cannot_build_the_seed() -> None:
    def build(*, instructions: str = "x") -> FakeAgent:
        msg = "missing tool handler"
        raise RuntimeError(msg)

    with pytest.raises(RuntimeError, match="missing tool handler"):
        await _client().evaluation.optimize(
            system=AgentSystem(agent=build, overrides={"instructions": Tunable("x")}),
            task=_ok_task,
            dataset=[{}],
            evaluators=[Evaluator(name="e", scorer=_exact)],
            algo=SimpleOptimizer(iterations=1),
            local=True,
        )


class SupportBotParamsWithFactories(BaseModel):
    lookup_order_description: str = "Get an order."
    tags: str = Field(default_factory=lambda: "support")
    summary: str = Field(default_factory=lambda data: f"Uses: {data['lookup_order_description']}")


def build_from_model_with_factories(params: SupportBotParamsWithFactories) -> FakeAgent:
    return FakeAgent(instructions=f"{params.summary}|{params.tags}")


async def test_the_base_of_a_field_made_from_the_other_fields_is_unknown() -> None:
    seen = await _run_agent_system(
        AgentSystem(
            agent=build_from_model_with_factories,
            overrides={"lookup_order_description": "Call it first.", "tags": "x", "summary": "s"},
        )
    )

    assert seen["system"].spec["base"] == {
        "lookup_order_description": "Get an order.",
        "tags": "support",
        "summary": None,
    }


def build_with_postponed_annotations(params: Any) -> Any:
    return build_from_model(params)


# As ``from __future__ import annotations`` leaves them, with a return type the module imports only for
# type checkers: the parameter's class is still found.
build_with_postponed_annotations.__annotations__ = {"params": "SupportBotParams", "return": "agents.Agent"}


async def test_a_postponed_parameter_class_is_found_whatever_the_return_annotation() -> None:
    seen = await _run_agent_system(AgentSystem(agent=build_with_postponed_annotations, overrides={"max_turns": 5}))

    assert seen["agent"].instructions == "You are a support agent.|Get an order.|5"


class SupportBotParamsWithAlias(BaseModel):
    lookup_order_description: str = Field("Get an order.", alias="lookupOrderDescription")


def build_from_model_with_alias(params: SupportBotParamsWithAlias) -> FakeAgent:
    return FakeAgent(instructions=params.lookup_order_description)


async def test_an_override_of_a_field_with_an_alias_is_applied() -> None:
    seen = await _run_agent_system(
        AgentSystem(agent=build_from_model_with_alias, overrides={"lookup_order_description": "Call it first."})
    )

    assert seen["agent"].instructions == "Call it first."
    assert seen["system"].spec["base"] == {"lookup_order_description": "Get an order."}


class SupportBotBuilder:
    def build(self, params: Any) -> Any:
        return FakeAgent(instructions=params.instructions)


SupportBotBuilder.build.__annotations__ = {"params": "SupportBotParams", "return": "agents.Agent"}


async def test_a_postponed_parameter_class_is_found_on_a_bound_method() -> None:
    seen = await _run_agent_system(
        AgentSystem(agent=SupportBotBuilder().build, overrides={"instructions": "Be brief."})
    )

    assert seen["agent"].instructions == "Be brief."


# Side effects: what AgentSystem checks when declared or optimized. The guard itself is in test_tool_guard.py.


def test_from_record_reads_a_value_at_its_path() -> None:
    mock = from_record("fixtures.refund")
    assert mock.read({"fixtures": {"refund": {"id": "rf-1"}}}) == (True, {"id": "rf-1"})
    assert mock.read({"fixtures": {"refund": None}}) == (True, None)
    assert mock.read({"fixtures": {}}) == (False, None)
    assert mock.read({"fixtures": "not a mapping"}) == (False, None)


@pytest.mark.parametrize("path", ["", "fixtures.", ".refund", "a..b"])
def test_from_record_refuses_a_path_without_keys(path: str) -> None:
    with pytest.raises(ValueError, match="keys joined by dots"):
        from_record(path)


def test_a_mock_is_a_function_or_from_record() -> None:
    with pytest.raises(TypeError, match=r"mocked_tools\['refund_order'\] must be a function"):
        AgentSystem(agent=FakeAgent(), mocked_tools={"refund_order": {"status": "pending"}})
    AgentSystem(agent=FakeAgent(), mocked_tools={"refund_order": lambda order_id: {}, "lookup": from_record("a")})


def test_a_deployed_agents_tools_can_be_neither_mocked_nor_blocked() -> None:
    with pytest.raises(ValueError, match="can't mock a deployed agent's tools"):
        AgentSystem(agent="support-bot", mocked_tools={"refund_order": from_record("a")})
    with pytest.raises(ValueError, match="can't block a deployed agent's tools"):
        AgentSystem(agent="support-bot", allow_side_effects=False)


async def test_optimize_warns_before_running_a_deployed_agent_unless_side_effects_are_allowed() -> None:
    async def optimize(allow_side_effects: bool | None) -> list[str]:
        system = AgentSystem(
            agent="support-bot", overrides={"instructions": Tunable("Be nice.")}, allow_side_effects=allow_side_effects
        )
        with structlog.testing.capture_logs() as logs, pytest.raises(ValueError, match="local=False"):
            await _client().evaluation.optimize(
                system=system,
                task=_ok_task,
                dataset=[{"q": i} for i in range(4)],
                evaluators=[Evaluator(name="e", scorer=_exact)],
                algo=SimpleOptimizer(iterations=1),
                local=True,
            )
        return [str(log["event"]) for log in logs if log["log_level"] == "warning"]

    warned = await optimize(None)
    assert any("runs deployed agent 'support-bot' about 8 turns" in event for event in warned)
    assert not any("deployed agent" in event for event in await optimize(True))


def test_planned_agent_turns_follow_the_algorithms_budget() -> None:
    assert _planned_agent_turns(SimpleOptimizer(iterations=4), 10, 2) == 100
    # 20 records: holdout 4, D_pareto 8, budget max(15 x 8, 100) = 120.
    assert _planned_agent_turns(GEPA(), 20, 1) == 8 + 120 + 2 * 4
    # No holdout: the seed and the winner are scored on D_pareto (3 records) again.
    assert _planned_agent_turns(GEPA(iterations=2, minibatch_size=2, holdout=0), 6, 1) == 3 + 2 * (4 + 3) + 2 * 3
    assert _planned_agent_turns(GEPA(split="split"), 20, 1) is None


def test_the_optimized_variants_keep_the_side_effect_settings() -> None:
    system = AgentSystem(agent=FakeAgent(), mocked_tools={"refund_order": from_record("a")}, allow_side_effects=None)
    assert not system._blocks_side_effects
    searched = system._checked_for_search({})
    variant = searched.with_overrides({"temperature": 0.0}, name="gen1")
    assert variant._watches_side_effects
    assert not variant._blocks_side_effects
    assert variant.mocked_tools == system.mocked_tools
    assert not AgentSystem(agent=FakeAgent(), allow_side_effects=True)._checked_for_search({})._watches_side_effects
    assert AgentSystem(agent=FakeAgent(), allow_side_effects=False)._blocks_side_effects


async def test_each_generation_counts_the_calls_its_task_did_not_let_run() -> None:
    async def task(ctx: TaskContext) -> str:
        for tool in ctx.input_record["blocked"]:
            _tool_guard._note_blocked(tool)
        return "done"

    run = await _client().evaluation.run(
        dataset=[{"blocked": ["refund_order", "refund_order", "send_email"]}, {"blocked": []}],
        task=task,
        evaluators=[Evaluator(name="e", scorer=_exact)],
        local=True,
    )
    assert [record.generations[0].metadata for record in run.output_records] == [
        {"blocked_tool_calls": {"refund_order": 2, "send_email": 1}},
        {},
    ]


async def test_the_run_warns_about_the_calls_that_may_have_changed_data() -> None:
    async def task(ctx: TaskContext) -> str:
        for tool in ctx.input_record["ran"]:
            _tool_guard._note_may_write(tool)
        return "done"

    with structlog.testing.capture_logs() as logs:
        run = await _client().evaluation.run(
            dataset=[{"ran": ["refund_order", "refund_order"]}, {"ran": ["send_email"]}],
            task=task,
            evaluators=[Evaluator(name="e", scorer=_exact)],
            local=True,
        )

    assert [record.generations[0].metadata for record in run.output_records] == [
        {"may_write_tool_calls": {"refund_order": 2}},
        {"may_write_tool_calls": {"send_email": 1}},
    ]
    warnings = [str(log["event"]) for log in logs if log["log_level"] == "warning"]
    assert any("3 tool calls of the agent ran" in w and "refund_order x2, send_email x1" in w for w in warnings)


def _policy(*rules: dict[str, Any], default: str = "ask") -> SimpleNamespace:
    base = {"denylist": (), "sensitive": (), "allowlist": (), "decision": "allow"}
    return SimpleNamespace(rules=[SimpleNamespace(**{**base, **rule}) for rule in rules], default=default)


@pytest.mark.parametrize(
    ("arguments", "decision"),
    [
        ({"path": "/tmp/x"}, "allow"),
        ({"path": "/etc/passwd"}, "deny"),
        ({"path": "/home/me/.ssh/id"}, "ask"),
        ({"path": "/home/me/notes"}, "ask"),
    ],
)
def test_the_guard_reads_the_authors_policy_like_the_agents_sdk(arguments: dict[str, str], decision: str) -> None:
    policy = _policy(
        {"tools": ("files.*",), "denylist": ('*"/etc/*',), "sensitive": ("*.ssh*",), "allowlist": ('*"/tmp/*',)},
        {"tools": ("*",), "decision": "deny"},
    )

    assert _tool_guard.policy_decision(policy, "files.read", arguments) == decision


def test_the_guard_falls_back_on_the_policys_default() -> None:
    policy = _policy({"tools": ("mcp.*",), "decision": "deny"}, default="allow")

    assert _tool_guard.policy_decision(policy, "connector.gmail.send", {}) == "allow"


def test_an_agent_whose_tools_cant_be_reached_is_not_run_unguarded() -> None:
    with pytest.raises(ImportError, match="allow_side_effects=True"):
        _tool_guard.guarded(FakeAgent(), {}, block=True, activity="optimization")


def test_read_only_tools_match_a_tools_name_or_id() -> None:
    patterns = ["search_issues", "drive.get_*"]

    assert _tool_guard.declared_read_only(patterns, "linear.search_issues", "search_issues")
    assert _tool_guard.declared_read_only(patterns, "drive.get_file", "get_file")
    assert not _tool_guard.declared_read_only(patterns, "linear.create_issue", "create_issue")


def test_read_only_tools_cant_apply_to_a_deployed_agent() -> None:
    with pytest.raises(ValueError, match="read_only_tools can't apply to a deployed agent"):
        AgentSystem(agent="support-bot", read_only_tools=["search_issues"])


def test_the_optimized_variants_keep_the_read_only_tools() -> None:
    system = AgentSystem(agent=FakeAgent(), read_only_tools=["search_issues"])

    assert system.with_overrides({}).read_only_tools == ["search_issues"]


@pytest.mark.parametrize("pattern", ["linear.get_?", "linear.get_[a-z]*"])
def test_read_only_tools_only_take_star_as_a_wildcard(pattern: str) -> None:
    assert not _tool_guard.declared_read_only([pattern], "linear.get_x", "get_x")
    assert not _tool_guard.declared_read_only([pattern], "linear.get_issue", "get_issue")
