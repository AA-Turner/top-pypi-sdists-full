"""The catalog description reaches the model only for Agno agents, and it never replaces the agent's own instructions."""

from types import SimpleNamespace

import pytest

from xpander_sdk.models.frameworks import (
    Framework,
    should_include_description_in_prompt,
)
from xpander_sdk.modules.agents.models.agent import AgentInstructions
from xpander_sdk.modules.backend.frameworks.agno import _prompt_description

DESCRIPTION = "Sales analyst for the sales warehouse."
INSTRUCTIONS = "You are a data analyst for the Redshift database."


def _agent(framework, description=DESCRIPTION, general=INSTRUCTIONS):
    return SimpleNamespace(
        framework=framework,
        description=description,
        instructions=AgentInstructions(role=[], goal=[], general=general),
    )


def test_only_agno_includes_the_description():
    assert should_include_description_in_prompt(_agent(Framework.Agno)) is True
    assert should_include_description_in_prompt(_agent("agno")) is True


@pytest.mark.parametrize(
    "framework",
    [
        Framework.ExternalHarness,
        Framework.ClaudeCode,
        Framework.Codex,
        Framework.OpenClaw,
        Framework.LangChain,
        "opencode",
        None,
    ],
)
def test_other_frameworks_leave_the_description_out(framework):
    assert should_include_description_in_prompt(_agent(framework)) is False


def test_agno_prompt_carries_the_description_and_the_instructions():
    assert (
        _prompt_description(_agent(Framework.Agno))
        == f"{DESCRIPTION}\n\n{INSTRUCTIONS}"
    )


def test_agno_prompt_with_only_a_description():
    assert _prompt_description(_agent(Framework.Agno, general="")) == DESCRIPTION


def test_non_agno_prompt_carries_only_the_instructions():
    assert _prompt_description(_agent(Framework.ExternalHarness)) == INSTRUCTIONS
    assert _prompt_description(_agent(Framework.ExternalHarness, general="  ")) is None


def test_the_dispatch_decision_wins_over_the_rewritten_framework():
    agent = _agent(Framework.Agno)
    assert _prompt_description(agent, include_description=False) == INSTRUCTIONS


def test_dispatch_decides_on_the_stored_framework_before_forcing_agno():
    import asyncio
    from unittest.mock import AsyncMock, patch

    from xpander_sdk.modules.agents.sub_modules.agent import Agent
    from xpander_sdk.modules.backend.frameworks import dispatch

    from xpander_sdk import Configuration

    agent = Agent.model_construct(
        framework=Framework.ExternalHarness,
        description="d",
        configuration=Configuration(api_key="k", organization_id="o"),
    )
    seen = {}

    async def build(xpander_agent, include_description=None, **_):
        seen["include"] = include_description
        seen["framework"] = xpander_agent.framework
        return {}

    with patch(
        "xpander_sdk.modules.backend.frameworks.agno.build_agent_args",
        AsyncMock(side_effect=build),
    ):
        asyncio.run(dispatch.dispatch_get_args(agent=agent))
    assert seen == {"include": False, "framework": Framework.Agno}


def test_an_instructions_override_keeps_the_either_or_choice():
    task = SimpleNamespace(instructions_override="Only answer in French.")
    assert _prompt_description(_agent(Framework.Agno), task) == DESCRIPTION
    assert _prompt_description(_agent(Framework.ExternalHarness), task) == INSTRUCTIONS


def _dispatch_includes(agent, runs=2):
    import asyncio
    from unittest.mock import AsyncMock, patch

    from xpander_sdk.modules.backend.frameworks import dispatch

    seen = []

    async def build(xpander_agent, include_description=None, **_):
        seen.append(include_description)
        return {}

    with patch(
        "xpander_sdk.modules.backend.frameworks.agno.build_agent_args",
        AsyncMock(side_effect=build),
    ):
        for _ in range(runs):
            asyncio.run(dispatch.dispatch_get_args(agent=agent))
    return seen


def _stored_agent(framework):
    from xpander_sdk.modules.agents.sub_modules.agent import Agent

    from xpander_sdk import Configuration

    return Agent.model_construct(
        framework=framework,
        description=DESCRIPTION,
        instructions=AgentInstructions(role=[], goal=[], general=INSTRUCTIONS),
        configuration=Configuration(api_key="k", organization_id="o"),
    )


def test_reused_agent_keeps_the_stored_framework_rule():
    agent = _stored_agent(Framework.ExternalHarness)
    assert _dispatch_includes(agent) == [False, False]
    assert agent.framework == Framework.Agno
    assert _prompt_description(agent) == INSTRUCTIONS


def test_reused_agno_agent_keeps_the_description():
    assert _dispatch_includes(_stored_agent(Framework.Agno)) == [True, True]


def test_team_member_description_is_the_catalog_only():
    agent = _agent(Framework.ExternalHarness)
    assert (
        _prompt_description(agent, include_description=True, is_member=True)
        == DESCRIPTION
    )


def test_team_member_without_a_catalog_uses_its_instructions():
    agent = _agent(Framework.Agno, description="")
    assert _prompt_description(agent, include_description=True, is_member=True) == INSTRUCTIONS


def test_team_members_are_built_with_the_description():
    import asyncio
    from unittest.mock import AsyncMock, patch

    from xpander_sdk.modules.backend.frameworks import agno

    member = _agent(Framework.ExternalHarness)
    with patch.object(agno, "is_harness_member", return_value=False), patch.object(
        agno, "build_agent_args", AsyncMock(return_value={})
    ) as build:
        asyncio.run(
            agno._team_member_args(
                member,
                leader=SimpleNamespace(name="lead"),
                override=None,
                task=None,
                is_async=True,
                auth_events_callback=None,
            )
        )
    kwargs = build.call_args.kwargs
    assert kwargs["include_description"] is True
    assert kwargs["is_member"] is True
