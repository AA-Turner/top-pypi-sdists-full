"""A turn picked on an org custom provider runs on that provider's endpoint and credential."""
from types import SimpleNamespace

import pytest

from xpander_sdk.models.configuration import Configuration
from xpander_sdk.modules.agents.sub_modules.agent import Agent, AgentGraph
from xpander_sdk.modules.backend.frameworks import agno as agno_module
from xpander_sdk.modules.tools_repository.tools_repository_module import ToolsRepository
from xpander_sdk.utils import cache as cache_module


def _agent(**over):
    from tests.helpers.factories import make_agent

    data = make_agent(**over)
    agent = Agent.model_validate({**data, "graph": None, "tools": None, "configuration": Configuration()})
    agent.graph = AgentGraph(data.get("graph") or [])
    agent.tools = ToolsRepository(configuration=agent.configuration, tools=data.get("tools") or [], agent_graph=agent.graph)
    return agent


def _task(provider="openai", model="qwen-lab-1", slug="lab_vllm"):
    return SimpleNamespace(
        id="task-1", llm_model_provider=provider, llm_model_name=model, llm_reasoning_effort=None,
        payload_extension={"llm_custom_provider": slug} if slug else None, user_tokens=None,
    )


def _client(model):
    return getattr(model, "client_params", None) or {}


def test_an_openai_leg_turn_runs_on_the_endpoint_and_its_key():
    model = agno_module._load_llm_model(
        agent=_agent(model_provider="openai", model_name="gpt-5.2"), task=_task(),
        org_default_llm_headers={}, custom_endpoint={"base_url": "http://vllm.lab.internal/v1", "api_key": "sk-lab"},
    )
    assert model.id == "qwen-lab-1" and model.base_url == "http://vllm.lab.internal/v1" and model.api_key == "sk-lab"


def test_a_keyless_endpoint_gets_the_empty_placeholder():
    model = agno_module._load_llm_model(
        agent=_agent(model_provider="openai", model_name="gpt-5.2"), task=_task(),
        org_default_llm_headers={}, custom_endpoint={"base_url": "http://vllm.lab.internal/v1", "api_key": None},
    )
    assert model.api_key == "EMPTY"


def test_an_anthropic_leg_turn_runs_on_the_endpoint():
    model = agno_module._load_llm_model(
        agent=_agent(model_provider="anthropic", model_name="claude-opus-5-5"), task=_task(provider="anthropic", model="claude-onprem-1"),
        org_default_llm_headers={}, custom_endpoint={"base_url": "https://claude.corp.example", "api_key": "ak-1"},
    )
    assert model.id == "claude-onprem-1" and model.api_key == "ak-1"
    assert _client(model).get("base_url") == "https://claude.corp.example"


def test_no_endpoint_keeps_the_agents_own_model():
    model = agno_module._load_llm_model(
        agent=_agent(model_provider="openai", model_name="gpt-5.2"), task=None, org_default_llm_headers={},
    )
    assert model.id == "gpt-5.2" and not model.base_url


def test_an_unknown_provider_with_an_endpoint_falls_to_openai_like():
    model = agno_module._load_llm_model(
        agent=_agent(model_provider="openai", model_name="gpt-5.2", llm_api_base="http://box.internal/v1"),
        task=_task(provider="p5", model="muse-glimmer", slug=None), org_default_llm_headers={},
    )
    assert model.id == "muse-glimmer" and model.base_url == "http://box.internal/v1"


def test_an_unknown_provider_without_an_endpoint_names_the_repair():
    with pytest.raises(NotImplementedError, match="Settings"):
        agno_module._load_llm_model(
            agent=_agent(model_provider="openai", model_name="gpt-5.2"),
            task=_task(provider="p5", model="muse-glimmer", slug=None), org_default_llm_headers={},
        )


@pytest.mark.asyncio
async def test_a_folded_turn_gets_proxy_access_once_and_never_a_provider_key(monkeypatch):
    agno_module._turn_custom_endpoints.clear()
    calls = []

    async def fake_request(self, path, method="GET", **kwargs):
        calls.append((method, path))
        return {"provider": "openai", "token": "turn-tok"}

    monkeypatch.setattr(agno_module.APIClient, "make_request", fake_request)
    agent = SimpleNamespace(id="a-1", configuration=Configuration(base_url="http://controller:9016"))
    assert await agno_module._aget_turn_custom_llm_endpoint(agent, _task(slug=None)) is None
    assert await agno_module._aget_turn_custom_llm_endpoint(agent, None) is None
    first = await agno_module._aget_turn_custom_llm_endpoint(agent, _task())
    second = await agno_module._aget_turn_custom_llm_endpoint(agent, _task())
    assert first == second == {
        "base_url": "http://controller:9016/llm-proxy/openai",
        "api_key": "turn-tok",
        "headers": {"x-xpander-execution-id": "task-1"},
    }
    assert calls == [("POST", "/agents/a-1/custom-llm-endpoint/task-1")]


def test_the_proxy_access_reaches_the_model_with_the_execution_header():
    model = agno_module._load_llm_model(
        agent=_agent(model_provider="openai", model_name="gpt-5.2"), task=_task(), org_default_llm_headers={},
        custom_endpoint={
            "base_url": "http://controller:9016/llm-proxy/openai", "api_key": "turn-tok",
            "headers": {"x-xpander-execution-id": "task-1"},
        },
    )
    assert model.base_url == "http://controller:9016/llm-proxy/openai" and model.api_key == "turn-tok"
    assert model.extra_headers["x-xpander-execution-id"] == "task-1"


@pytest.mark.asyncio
async def test_a_controller_without_the_route_leaves_the_turn_as_before(monkeypatch):
    agno_module._turn_custom_endpoints.clear()

    async def fake_request(self, path, **kwargs):
        raise RuntimeError("404")

    monkeypatch.setattr(agno_module.APIClient, "make_request", fake_request)
    agent = SimpleNamespace(id="a-1", configuration=Configuration())
    assert await agno_module._aget_turn_custom_llm_endpoint(agent, _task()) is None


@pytest.mark.asyncio
async def test_a_hung_controller_never_stalls_the_turn(monkeypatch):
    agno_module._turn_custom_endpoints.clear()
    monkeypatch.setattr(agno_module, "CUSTOM_ENDPOINT_RESOLVE_TIMEOUT_SECONDS", 0.05)

    async def hang(self, path, **kwargs):
        import asyncio

        await asyncio.sleep(5)

    monkeypatch.setattr(agno_module.APIClient, "make_request", hang)
    agent = SimpleNamespace(id="a-1", configuration=Configuration())
    assert await agno_module._aget_turn_custom_llm_endpoint(agent, _task()) is None


def test_the_bounded_cache_get_and_set_respect_size_and_ttl():
    cache = cache_module.BoundedCache(maxsize=2, ttl_seconds=60)
    cache.set("a", 1)
    cache.set("b", 2)
    cache.set("c", 3)
    assert cache.get("a") is None and cache.get("b") == 2 and cache.get("c") == 3
    expired = cache_module.BoundedCache(maxsize=2, ttl_seconds=0)
    expired.set("x", 1)
    assert expired.get("x") is None
