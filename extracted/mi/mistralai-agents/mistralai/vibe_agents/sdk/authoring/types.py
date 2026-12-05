import math
from enum import StrEnum
from typing import Literal

from mistralai.vibe.harness.app_server.session import BuiltinsConfig
from mistralai.vibe_agents.session_workflow.agent_settings import Builtins, ProgrammaticToolCallingConfig
from mistralai.vibe_agents.session_workflow.commands import ReasoningEffort

from .errors import SdkError

PermissionMode = Literal["auto", "ask", "deny"]
"""Which tool calls need an approval: ``"auto"`` runs every call that the agent's ``permission_policy``
allows (every call without one), ``"ask"`` opens an approval for each call, and ``"deny"`` refuses them."""


class LLMProvider(StrEnum):
    MISTRAL = "mistral"
    OPENAI = "openai"
    ANTHROPIC = "anthropic"


# The range every built-in provider config accepts. A model may allow less, and then the
# provider's refusal names its own limit.
MIN_TEMPERATURE = 0.0
MAX_TEMPERATURE = 2.0


def check_temperature(temperature: object, *, owner: str) -> None:
    """Reject a temperature no built-in provider accepts, before any Turn runs."""

    if temperature is None:
        return
    if isinstance(temperature, bool) or not isinstance(temperature, int | float):
        raise SdkError(f"{owner} temperature must be a number, got {temperature!r}")
    # The range check comes first: math.isnan() cannot convert a very large integer.
    if not MIN_TEMPERATURE <= temperature <= MAX_TEMPERATURE or math.isnan(temperature):
        raise SdkError(
            f"{owner} temperature must be between {MIN_TEMPERATURE:g} and {MAX_TEMPERATURE:g}, got {temperature!r}"
        )


def builtins_to_config(builtins: Builtins) -> BuiltinsConfig:
    # Private to the SDK: the Harness BuiltinsConfig is the wire encoding of the Builtins switches.
    return BuiltinsConfig.model_validate(builtins, from_attributes=True)


__all__ = [
    "MAX_TEMPERATURE",
    "MIN_TEMPERATURE",
    "Builtins",
    "LLMProvider",
    "PermissionMode",
    "ProgrammaticToolCallingConfig",
    "ReasoningEffort",
    "check_temperature",
]
