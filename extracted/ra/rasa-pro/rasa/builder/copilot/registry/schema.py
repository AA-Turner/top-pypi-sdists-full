"""Schema shared by the built-in defaults, the operator file and the pushed set."""

from __future__ import annotations

from enum import Enum
from typing import Annotated, Any, Literal

from pydantic import BaseModel, ConfigDict, Field, ValidationError

REGISTRY_SCHEMA_VERSION = 1


class RegistryConfigError(Exception):
    """The model registry configuration is invalid."""


class ComponentId(str, Enum):
    """A part of the builder that runs a model."""

    AGENT = "copilot.agent"
    PLANNER = "copilot.planner"
    BUILDER = "copilot.builder"
    EVALUATOR = "copilot.evaluator"
    ERROR_ANALYSIS = "copilot.error_analysis"
    CLASSIFIER = "copilot.classifier"
    TEXT = "copilot.text"
    AI_TAGGING = "ai_tagging"


class ProviderType(str, Enum):
    """Provider a connection talks to."""

    OPENAI = "openai"
    ANTHROPIC = "anthropic"


class ModelFamily(str, Enum):
    """Model family that decides the request settings."""

    OPENAI = "openai"
    ANTHROPIC = "anthropic"


class ModelApi(str, Enum):
    """API an OpenAI-style provider is driven through."""

    RESPONSES = "responses"
    CHAT = "chat"


class ReasoningType(str, Enum):
    """How a model accepts reasoning configuration.

    Sending the wrong request shape is a hard 400, so each entry declares it.
    """

    NONE = "none"
    OPENAI_EFFORT = "openai_effort"
    ANTHROPIC_ADAPTIVE = "anthropic_adaptive"


CredentialReference = Annotated[str, Field(pattern=r"^\$\{[A-Za-z_][A-Za-z0-9_]*\}$")]

_FROZEN = ConfigDict(frozen=True, extra="forbid")


class Connection(BaseModel):
    """How to reach one provider account."""

    model_config = _FROZEN

    provider: ProviderType
    api_key: CredentialReference | None = None
    api_base: str | None = None


class ModelEntry(BaseModel):
    """One model the builder may run."""

    model_config = _FROZEN

    id: str = Field(pattern=r"^\S+$")
    label: str
    connection: str
    model: str
    deployment: str | None = None
    family: ModelFamily
    api: ModelApi = ModelApi.RESPONSES
    reasoning: ReasoningType = ReasoningType.NONE
    off_effort: str | None = None

    @property
    def supports_reasoning(self) -> bool:
        """Whether this model can emit reasoning at all."""
        return self.reasoning is not ReasoningType.NONE


class RegistrySettings(BaseModel):
    """One layer of the registry."""

    model_config = _FROZEN

    version: Literal[1] = 1
    connections: dict[str, Connection] = {}
    models: list[ModelEntry] = []
    assignments: dict[ComponentId, str] = {}
    menu: list[str] | None = None


def parse_settings(data: Any, source: str) -> RegistrySettings:
    """Validate one layer without echoing input values in the error.

    Args:
        data: The parsed YAML or JSON.
        source: Where the data came from, for the error message.

    Raises:
        RegistryConfigError: If the data does not match the schema.
    """
    try:
        return RegistrySettings.model_validate(data or {})
    except ValidationError as exc:
        details = "; ".join(
            f"{'.'.join(str(part) for part in error['loc'])}: {error['msg']}"
            for error in exc.errors(include_input=False)
        )
        raise RegistryConfigError(f"Invalid model registry in {source}: {details}")
