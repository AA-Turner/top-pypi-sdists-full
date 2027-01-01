"""PolyAI Dialog-RSN-1 speech model configuration."""

import os
from typing import Any, Literal, cast
from urllib.parse import urlparse

from openai import AsyncOpenAI
from pydantic import ConfigDict, field_validator

from rasa.api.voice.speech_model.v1.constants import (
    POLYAI_DIALOG_DEFAULT_WEBSOCKET_BASE_URL,
)
from rasa.api.voice.speech_model.v1.engine import (
    OpenAICompatibleSpeechModel,
    RealtimeSpeechModelConfig,
)
from rasa.api.voice.speech_model.v1.exceptions import SpeechModelConfigException
from rasa.shared.constants import POLY_API_KEY_ENV_VAR

DEFAULT_WEBSOCKET_BASE_URL = POLYAI_DIALOG_DEFAULT_WEBSOCKET_BASE_URL


class PolyAIDialogConfig(RealtimeSpeechModelConfig):
    """Configure a PolyAI Dialog-RSN-1 interaction-model session."""

    model: Literal["dialog-rsn-1"] = "dialog-rsn-1"
    voice: str = ""
    websocket_base_url: str = DEFAULT_WEBSOCKET_BASE_URL

    model_config = ConfigDict(extra="forbid", frozen=True)

    @field_validator("websocket_base_url")
    @classmethod
    def _validate_websocket_base_url(cls, value: str) -> str:
        parsed = urlparse(value)
        if (
            parsed.scheme != "wss"
            or parsed.hostname is None
            or not parsed.hostname.endswith(".poly.ai")
            or parsed.path.rstrip("/") != "/v1"
            or parsed.params
            or parsed.query
            or parsed.fragment
        ):
            raise ValueError(
                "websocket_base_url must be a PolyAI wss URL ending in /v1"
            )
        return value.rstrip("/")


class PolyAIDialogEngine(OpenAICompatibleSpeechModel):
    """Apply Dialog-RSN-1 differences to the Realtime protocol."""

    provider_name = "PolyAI Dialog-RSN-1"
    config_type = PolyAIDialogConfig
    config_error_name = "PolyAI Dialog-RSN-1"

    @property
    def polyai_config(self) -> PolyAIDialogConfig:
        return cast(PolyAIDialogConfig, self.config)

    def _create_client(self) -> AsyncOpenAI:
        api_key = os.environ.get(POLY_API_KEY_ENV_VAR)
        if not api_key:
            raise SpeechModelConfigException(
                f"{POLY_API_KEY_ENV_VAR} must be set to use PolyAI Dialog-RSN-1."
            )
        return AsyncOpenAI(
            api_key=api_key,
            websocket_base_url=self.polyai_config.websocket_base_url,
        )

    def _turn_detection_config(self) -> dict[str, Any]:
        return {"type": "server_vad", "create_response": True}

    def _audio_output_config(self) -> dict[str, Any]:
        output: dict[str, Any] = {"format": {"type": "audio/pcm"}}
        if self.polyai_config.voice:
            output["voice"] = self.polyai_config.voice
        return output

    def _additional_delegation_properties(self) -> dict[str, Any]:
        return {
            "utterance": {
                "type": "string",
                "description": (
                    "A brief natural acknowledgement to say while the background "
                    "request runs."
                ),
                "poly_spoken": True,
            }
        }

    def _provider_outputs_mulaw(self) -> bool:
        return False
