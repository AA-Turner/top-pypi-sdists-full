"""What a run records about the agent it evaluates.

The Agents SDK owns the agent's serialization, so the run records what it gives rather than a format of
our own:
- an agent from code: the portable config the SDK compiles (model and completion settings, instructions,
  builtins, permissions, subagents...), from ``to_agent_config()``, private (``_to_agent_config()``)
  since 1.1.0rc13 and with no public replacement yet;
- a deployed agent: its control plane record (``GET /agents/{id}``), with ``agent_id`` as the link.

Keeping secrets out of an agent's config is the user's job: the Agents SDK references credentials by
environment variable or workspace secret, never by value.
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

import structlog
from pydantic.types import JsonValue

logger = structlog.get_logger(__name__)

# Filled when the Agents SDK assembles a session, not by the agent's config: the serialization leaves them
# empty, which would read as "none". Recorded as unknown. Subagents keep theirs: they are given to the
# subagent itself, so the serialization compiles them.
_SESSION_KEYS = (
    "tools",
    "guardrails",
    "hooks",
    "skills",
    "skillSources",
    "skillCatalogFingerprint",
    "mcps",
    "connectors",
)

# Set in the completion config from the environment the agent runs in (a completion gateway), not by
# the agent: two runs of the same agent on two machines may differ there.
_ENVIRONMENT_COMPLETION_KEYS = ("base_url", "baseUrl", "api_key_env_var", "apiKeyEnvVar")

# Set by the control plane on every deploy, even an identical one.
_DEPLOY_STAMPS = ("harness_config_id", "created_at", "updated_at")

# Where an override's deployed value is in the control plane record's ``harness_config``.
_DEPLOYED_SETTINGS = {"model": "model_name", "reasoning_effort": "thinking"}


def code_agent_config(agent: Any) -> dict[str, JsonValue] | None:
    """The config of an agent from code, as the Agents SDK serializes it; None when this Agents SDK
    version can't serialize it. An agent the serialization rejects fails the run, as it would fail its
    sessions."""
    # Private since Agents SDK 1.1.0rc13, which has no public serialization yet (still none in 1.1.0):
    # without it, AI Studio would show no config for the agent.
    to_agent_config = getattr(agent, "to_agent_config", None) or getattr(agent, "_to_agent_config", None)
    if to_agent_config is None:
        logger.warning("This Agents SDK version can't serialize the agent: the run records its config as unknown")
        return None
    config: dict[str, JsonValue] = to_agent_config().model_dump(mode="json")
    for key in _SESSION_KEYS:
        if key in config:
            config[key] = None
    return config


def deployed_base(detail: Mapping[str, Any], overrides: Mapping[str, Any]) -> dict[str, JsonValue]:
    """The deployed values the overrides replace, one entry per override (``None`` for
    ``additional_instructions``: it adds, it replaces nothing)."""
    harness_config = detail.get("harness_config") or {}
    # A key with no deployed setting (``additional_instructions``) looks up None: its base is None.
    return {key: scalar(harness_config.get(_DEPLOYED_SETTINGS.get(key))) for key in overrides}


def comparable(spec: Mapping[str, JsonValue] | None) -> JsonValue:
    """What identifies the evaluated agent in a recorded spec, for a retry to check it is the same one.

    A code agent: its config, without what the environment sets. A deployed agent: its id and the
    settings its record holds (not its code, tools or skills), not the live status of its deployment.
    """
    if not spec:
        return None
    config = spec.get("config")
    if not isinstance(config, dict):
        return config
    if spec.get("source") == "deployed":
        harness_config = config.get("harness_config")
        if isinstance(harness_config, dict):
            harness_config = {key: value for key, value in harness_config.items() if key not in _DEPLOY_STAMPS}
        return {"agent_id": config.get("agent_id"), "harness_config": harness_config}
    return _without_environment(config)


def _without_environment(value: JsonValue) -> JsonValue:
    """``value`` without what the environment sets in each completion config, subagents' included."""
    if isinstance(value, list):
        return [_without_environment(item) for item in value]
    if not isinstance(value, dict):
        return value
    result = {key: _without_environment(item) for key, item in value.items()}
    completion = result.get("completion")
    if isinstance(completion, dict):
        result["completion"] = {
            key: item for key, item in completion.items() if key not in _ENVIRONMENT_COMPLETION_KEYS
        }
    return result


def scalar(value: Any) -> JsonValue:
    if value is None or isinstance(value, str | int | float | bool):
        return value
    return str(value)
