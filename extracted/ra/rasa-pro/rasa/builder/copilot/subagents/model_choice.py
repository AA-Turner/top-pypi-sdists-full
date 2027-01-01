"""The model a user picked in the chat, carried into a subagent's job."""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, ConfigDict

try:
    from pydantic_ai.models import Model
    from pydantic_ai.settings import ModelSettings
except ImportError as exc:
    raise ImportError(
        "pydantic-ai-slim is required for Copilot v2. "
        "Install with: pip install rasa-pro[copilot-v2]"
    ) from exc

from rasa.builder.copilot.pydantic_ai.config import PydanticAIConfig
from rasa.builder.copilot.pydantic_ai.model_registry import (
    build_model_settings,
    resolve_model,
)
from rasa.builder.copilot.pydantic_ai.types import RunRequest, ThinkingPref
from rasa.builder.copilot.registry import current_registry

_PAYLOAD_KEY = "model"


class ModelChoice(BaseModel):
    """The model and thinking setting a subagent runs with.

    ``id`` is a menu id that ``validate_model`` already accepted at the request
    boundary, or ``None`` for the configured default.
    """

    model_config = ConfigDict(frozen=True)

    id: str | None = None
    thinking: ThinkingPref = ThinkingPref()

    @classmethod
    def from_request(cls, request: RunRequest) -> ModelChoice:
        """Return the choice the user made for this chat run."""
        return cls(id=request.model, thinking=request.thinking)

    @classmethod
    def from_payload(cls, payload: dict[str, Any]) -> ModelChoice:
        """Return the choice a job recorded, or the default for an older job."""
        recorded = payload.get(_PAYLOAD_KEY)
        return cls() if recorded is None else cls.model_validate(recorded)

    def to_payload(self) -> dict[str, Any]:
        """Return the job payload entry that records this choice."""
        return {_PAYLOAD_KEY: self.model_dump(mode="json")}

    def model(self) -> Model | str:
        """Return the model to run, with OpenAI on the Responses API."""
        return resolve_model(self._model_id())

    def model_settings(self) -> ModelSettings | None:
        """Return the provider settings for this model and thinking setting."""
        return build_model_settings(self._model_id(), self.thinking)

    def _model_id(self) -> str:
        # A stored id that left the menu runs on the configured default.
        if self.id and current_registry().on_menu(self.id):
            return self.id
        return PydanticAIConfig().model_name
