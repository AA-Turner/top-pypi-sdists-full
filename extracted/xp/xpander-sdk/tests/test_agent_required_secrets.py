"""Agent.required_secrets mirror and the RequiredSecret entry model."""

from typing import Any, Dict

import pytest
from pydantic import ValidationError

from xpander_sdk.models.configuration import Configuration
from xpander_sdk.modules.agents.models.agent import (
    RequiredSecret,
    RequiredSecretScope,
    SecretKind,
    SecretVendor,
)
from xpander_sdk.modules.agents.sub_modules.agent import Agent, AgentGraph
from tests.helpers.factories import make_agent

GITHUB_TOKEN: Dict[str, Any] = {
    "env_name": "GITHUB_TOKEN",
    "kind": "credential",
    "vendor": "github",
    "description": "Repo access for the coding agent",
    "required": True,
    "scope": "per_user",
}
OPENAI_KEY: Dict[str, Any] = {"env_name": "OPENAI_API_KEY", "kind": "env_secret"}


def _agent(**over: Any) -> Agent:
    data = make_agent(**over)
    return Agent.model_validate(
        {
            **data,
            "graph": AgentGraph([]),
            "tools": None,
            "configuration": Configuration(),
        }
    )


def test_agent_keeps_required_secrets_list_as_wire_dicts() -> None:
    agent = _agent(required_secrets=[GITHUB_TOKEN, OPENAI_KEY])
    assert agent.required_secrets == [GITHUB_TOKEN, OPENAI_KEY]
    assert all(isinstance(entry, dict) for entry in agent.required_secrets)


def test_agent_required_secrets_defaults_to_empty_list_when_absent() -> None:
    agent = _agent()
    assert agent.required_secrets == []


def test_agent_required_secrets_reads_null_as_empty_list() -> None:
    agent = _agent(required_secrets=None)
    assert agent.required_secrets == []


def test_agent_required_secrets_default_is_not_shared_between_instances() -> None:
    first = _agent(id="agent-1")
    first.required_secrets.append(OPENAI_KEY)
    assert _agent(id="agent-2").required_secrets == []


def test_agent_required_secrets_survive_model_dump() -> None:
    agent = _agent(required_secrets=[OPENAI_KEY])
    assert agent.model_dump(include={"required_secrets"}) == {
        "required_secrets": [OPENAI_KEY]
    }


def test_required_secret_parses_agent_entries_with_enums() -> None:
    agent = _agent(required_secrets=[GITHUB_TOKEN, OPENAI_KEY])
    parsed = [RequiredSecret.model_validate(e) for e in agent.required_secrets]
    assert parsed[0].kind is SecretKind.Credential
    assert parsed[0].vendor is SecretVendor.GitHub
    assert parsed[0].scope is RequiredSecretScope.PerUser
    assert parsed[0].required is True
    assert parsed[1].kind is SecretKind.EnvSecret
    assert parsed[1].vendor is None
    assert parsed[1].required is True
    assert parsed[1].scope is RequiredSecretScope.Shared
    assert parsed[0].model_dump_safe()["scope"] == "per_user"


def test_required_secret_kind_defaults_to_env_secret_when_omitted() -> None:
    parsed = RequiredSecret.model_validate({"env_name": "OPENAI_API_KEY"})
    assert parsed.kind is SecretKind.EnvSecret
    assert parsed.model_dump_safe()["kind"] == "env_secret"


def test_required_secret_takes_the_platform_oauth_kind() -> None:
    parsed = RequiredSecret.model_validate({"env_name": "SLACK_TOKEN", "kind": "oauth"})
    assert parsed.kind is SecretKind.OAuth
    assert parsed.model_dump_safe()["kind"] == "oauth"


@pytest.mark.parametrize(
    "env_name",
    ["github_token", "1TOKEN", "GITHUB-TOKEN", "GITHUB_TOKEN\n", "", "TOKEN "],
)
def test_required_secret_refuses_bad_env_name(env_name: str) -> None:
    with pytest.raises(ValidationError):
        RequiredSecret.model_validate({"env_name": env_name, "kind": "env_secret"})


@pytest.mark.parametrize("env_name", ["GITHUB_TOKEN", "_PRIVATE", "A", "X9_Y"])
def test_required_secret_accepts_upper_snake_env_name(env_name: str) -> None:
    parsed = RequiredSecret.model_validate({"env_name": env_name, "kind": "env_file"})
    assert parsed.env_name == env_name
    assert parsed.kind is SecretKind.EnvFile


@pytest.mark.parametrize(
    "bad",
    [
        {"env_name": "TOKEN", "kind": "plain"},
        {"env_name": "TOKEN", "kind": "credential", "vendor": "svn"},
        {"env_name": "TOKEN", "kind": "credential", "scope": "everyone"},
        {"kind": "env_secret"},
    ],
)
def test_required_secret_refuses_bad_kind_vendor_scope_or_missing_name(
    bad: Dict[str, Any],
) -> None:
    with pytest.raises(ValidationError):
        RequiredSecret.model_validate(bad)
