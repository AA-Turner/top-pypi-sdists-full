"""Rime Prism speech model integration over WebSockets."""

import audioop
import base64
import binascii
import json
import os
from typing import Any, Dict, Optional
from uuid import uuid4

import aiohttp
import structlog
from pydantic import BaseModel, ConfigDict, ValidationError, field_validator

from rasa.api.voice.speech_model.v1._websocket import SpeechModelWebSocket
from rasa.api.voice.speech_model.v1.constants import (
    DELEGATE_TOOL_NAME,
    RIME_PRISM_PROVIDER_INPUT_SAMPLE_RATE,
    RIME_PRISM_PROVIDER_OUTPUT_SAMPLE_RATE,
    RIME_PRISM_WEBSOCKET_URL,
)
from rasa.api.voice.speech_model.v1.engine import (
    DELEGATION_INSTRUCTIONS,
    BackgroundInputHandler,
    InterruptPlayback,
    OutputAudioSender,
    SpeechModel,
)
from rasa.api.voice.speech_model.v1.exceptions import (
    SpeechModelConfigException,
    SpeechModelConnectionException,
)
from rasa.api.voice.v1.audio import (
    MULAW_8KHZ,
    AudioEncoding,
    AudioFormat,
    RasaAudioBytes,
)
from rasa.shared.constants import RIME_API_KEY_ENV_VAR

logger = structlog.get_logger(__name__)


class RimePrismConfig(BaseModel):
    """Configure a Rime Prism interaction-model session."""

    voice: str = "aurora"
    instructions: str

    model_config = ConfigDict(extra="forbid", frozen=True)

    @field_validator("instructions")
    @classmethod
    def _instructions_must_not_be_empty(cls, instructions: str) -> str:
        if not instructions.strip():
            raise ValueError("instructions must not be empty")
        return instructions


class RimePrismEngine(SpeechModel):
    """Exchange channel audio and Rasa background work with Prism."""

    provider_name = "Rime Prism"

    @classmethod
    def from_config_dict(
        cls,
        config: Dict[str, Any],
        audio_format: AudioFormat,
        output_audio_sender: Optional[OutputAudioSender] = None,
        interrupt_playback: Optional[InterruptPlayback] = None,
    ) -> "RimePrismEngine":
        """Validate Prism configuration and create its engine."""
        try:
            validated_config = RimePrismConfig.model_validate(config)
        except ValidationError as error:
            details = "; ".join(
                f"{'.'.join(str(part) for part in item['loc'])}: {item['msg']}"
                for item in error.errors(include_input=False)
            )
            raise SpeechModelConfigException(
                f"Invalid Rime Prism configuration: {details}"
            ) from error
        return cls(
            audio_format,
            validated_config,
            output_audio_sender=output_audio_sender,
            interrupt_playback=interrupt_playback,
        )

    def __init__(
        self,
        audio_format: AudioFormat,
        config: RimePrismConfig,
        connection: Optional[aiohttp.ClientWebSocketResponse] = None,
        output_audio_sender: Optional[OutputAudioSender] = None,
        interrupt_playback: Optional[InterruptPlayback] = None,
    ) -> None:
        """Initialize the engine without opening a network connection."""
        if not self._is_supported_channel_format(audio_format):
            raise ValueError(
                "Rime Prism does not support the voice channel audio format "
                f"{audio_format}."
            )
        super().__init__(audio_format)
        self.config = config
        self._websocket = SpeechModelWebSocket(self.provider_name, connection)
        self._output_audio_sender = output_audio_sender
        self._interrupt_playback = interrupt_playback
        self._input_resample_state: Optional[tuple] = None
        self._output_resample_state: Optional[tuple] = None
        self._started = False

    async def connect(self) -> None:
        """Open the Prism websocket and wait until its session is ready."""
        if self._started:
            return
        if not self._websocket.is_open:
            api_key = os.environ.get(RIME_API_KEY_ENV_VAR)
            if not api_key:
                raise SpeechModelConfigException(
                    f"{RIME_API_KEY_ENV_VAR} must be set to use Rime Prism."
                )
            await self._websocket.open(
                RIME_PRISM_WEBSOCKET_URL, {"Authorization": f"Bearer {api_key}"}
            )
        await self._send_event(
            {
                "type": "session.update",
                "event_id": self._event_id("session_update"),
                "session": self._session_config(),
            }
        )
        while True:
            event = self._decode_event(await self._websocket.receive())
            if event.get("type") == "session.updated":
                self._started = True
                return
            self._raise_for_error(event)
            if event.get("type") == "session.closed":
                raise SpeechModelConnectionException(
                    "Rime Prism closed the session before configuration completed."
                )

    async def close(self) -> None:
        """Close the Prism websocket and release its resources."""
        self._started = False
        await self._websocket.close()

    async def send_audio(self, audio: RasaAudioBytes) -> None:
        """Append a base64-encoded caller audio chunk to Prism."""
        if audio.format != self.audio_format:
            raise ValueError(
                f"Expected audio format {self.audio_format}; received {audio.format}."
            )
        provider_audio = self._channel_audio_to_provider(audio.data)
        await self._send_event(
            {
                "type": "input_audio_buffer.append",
                "audio": base64.b64encode(provider_audio).decode("ascii"),
            }
        )

    async def run(self, on_background_input: BackgroundInputHandler) -> None:
        """Route Prism audio, interruptions, and background requests.

        Returns when Prism ends the session.

        Raises:
            SpeechModelConnectionException: If Prism reported an error or the
                connection dropped.
        """
        while True:
            try:
                message = await self._websocket.receive_until_closed()
            except SpeechModelConnectionException:
                self._started = False
                raise
            if message is None:
                self._started = False
                return
            event = self._decode_event(message)
            event_type = event.get("type")
            if event_type == "response.audio.delta":
                await self._send_output_audio(event)
            elif event_type == "response.function_call_arguments.done":
                await self._dispatch_background_input(event, on_background_input)
            elif event_type == "input_audio_buffer.speech_started":
                if self._interrupt_playback is not None:
                    await self._interrupt_playback()
            elif event_type == "session.closed":
                self._started = False
                return
            else:
                self._raise_for_error(event)

    async def send_initial_context(self, messages: list[str]) -> None:
        """Give session-start messages to Prism as authoritative context."""
        if not messages:
            return
        context = json.dumps({"messages": messages})
        await self._send_event(
            {
                "type": "conversation.item.create",
                "item": {
                    "type": "message",
                    "role": "system",
                    "content": [
                        {
                            "type": "input_text",
                            "text": (
                                "The background agent produced these session-start "
                                f"messages. Communicate them to the caller: {context}"
                            ),
                        }
                    ],
                },
            }
        )
        await self._send_event({"type": "response.create"})

    async def send_background_result(self, call_id: str, messages: list[str]) -> None:
        """Return completed Rasa work to its correlated Prism tool call."""
        content = json.dumps({"messages": messages})
        if not messages:
            content = json.dumps(
                {"messages": ["The background agent completed without a response."]}
            )
        await self._send_event(
            {
                "type": "conversation.item.create",
                "item": {
                    "type": "function_call_output",
                    "call_id": call_id,
                    "output": content,
                },
            }
        )
        await self._send_event({"type": "response.create"})

    def _session_config(self) -> dict[str, Any]:
        return {
            "voice": self.config.voice,
            "instructions": (
                f"{self.config.instructions.rstrip()}\n\n{DELEGATION_INSTRUCTIONS}"
            ),
            "tools": [
                {
                    "type": "function",
                    "name": DELEGATE_TOOL_NAME,
                    "description": (
                        "Send the caller's message to the background agent when its "
                        "capabilities or background work are needed. Preserve the "
                        "caller's meaning exactly."
                    ),
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "message": {
                                "type": "string",
                                "description": (
                                    "The caller's message in first person, preserving "
                                    "confirmations, denials, corrections, identifiers, "
                                    "and requested actions exactly."
                                ),
                            }
                        },
                        "required": ["message"],
                        "additionalProperties": False,
                    },
                }
            ],
        }

    async def _dispatch_background_input(
        self,
        event: dict[str, Any],
        on_background_input: BackgroundInputHandler,
    ) -> None:
        call_id = event.get("call_id")
        if event.get("name") != DELEGATE_TOOL_NAME or not isinstance(call_id, str):
            return
        try:
            arguments = json.loads(event.get("arguments", ""))
        except (json.JSONDecodeError, TypeError):
            arguments = None
        message = arguments.get("message") if isinstance(arguments, dict) else None
        if not isinstance(message, str) or not message.strip():
            logger.warning(
                "voice_channel.speech_model.invalid_background_input",
                provider=self.provider_name,
                call_id=call_id,
            )
            await self.send_background_result(
                call_id,
                ["The caller's request was unavailable. Ask them to repeat it."],
            )
            return
        logger.debug(
            "voice_channel.speech_model.background_input_received",
            provider=self.provider_name,
            call_id=call_id,
            request_length=len(message),
        )
        await on_background_input(call_id, message)

    async def _send_output_audio(self, event: dict[str, Any]) -> None:
        delta = event.get("delta")
        if not isinstance(delta, str):
            logger.warning(
                "voice_channel.speech_model.invalid_audio_delta",
                provider=self.provider_name,
            )
            return
        try:
            provider_audio = base64.b64decode(delta, validate=True)
            channel_audio = self._provider_audio_to_channel(provider_audio)
        except (audioop.error, binascii.Error, ValueError):
            logger.warning(
                "voice_channel.speech_model.invalid_audio_delta",
                provider=self.provider_name,
            )
            return
        if self._output_audio_sender is None:
            raise RuntimeError("Speech model audio output is not configured.")
        await self._output_audio_sender(
            RasaAudioBytes(channel_audio, format=self.audio_format)
        )

    async def _send_event(self, event: dict[str, Any]) -> None:
        await self._websocket.send_json(event)

    def _channel_audio_to_provider(self, audio: bytes) -> bytes:
        if self.audio_format == MULAW_8KHZ:
            pcm_audio = audioop.ulaw2lin(audio, 2)
            source_sample_rate = MULAW_8KHZ.sample_rate
        else:
            pcm_audio = audio if len(audio) % 2 == 0 else audio + b"\x00"
            source_sample_rate = self.audio_format.sample_rate
        if source_sample_rate == RIME_PRISM_PROVIDER_INPUT_SAMPLE_RATE:
            return pcm_audio
        converted, self._input_resample_state = audioop.ratecv(
            pcm_audio,
            2,
            1,
            source_sample_rate,
            RIME_PRISM_PROVIDER_INPUT_SAMPLE_RATE,
            self._input_resample_state,
        )
        return converted

    def _provider_audio_to_channel(self, audio: bytes) -> bytes:
        if self.audio_format == MULAW_8KHZ:
            converted, self._output_resample_state = audioop.ratecv(
                audio,
                2,
                1,
                RIME_PRISM_PROVIDER_OUTPUT_SAMPLE_RATE,
                MULAW_8KHZ.sample_rate,
                self._output_resample_state,
            )
            return audioop.lin2ulaw(converted, 2)
        if self.audio_format.sample_rate == RIME_PRISM_PROVIDER_OUTPUT_SAMPLE_RATE:
            return audio
        converted, self._output_resample_state = audioop.ratecv(
            audio,
            2,
            1,
            RIME_PRISM_PROVIDER_OUTPUT_SAMPLE_RATE,
            self.audio_format.sample_rate,
            self._output_resample_state,
        )
        return converted

    @staticmethod
    def _decode_event(raw_event: str | bytes) -> dict[str, Any]:
        try:
            event = json.loads(raw_event)
        except (json.JSONDecodeError, UnicodeDecodeError) as error:
            raise SpeechModelConnectionException(
                "Rime Prism sent invalid JSON."
            ) from error
        if not isinstance(event, dict):
            raise SpeechModelConnectionException("Rime Prism sent an invalid event.")
        return event

    @staticmethod
    def _raise_for_error(event: dict[str, Any]) -> None:
        if event.get("type") != "error":
            return
        error = event.get("error")
        message = error.get("message") if isinstance(error, dict) else None
        raise SpeechModelConnectionException(
            message if isinstance(message, str) else "Rime Prism error."
        )

    @staticmethod
    def _event_id(prefix: str) -> str:
        return f"{prefix}_{uuid4().hex}"

    @staticmethod
    def _is_supported_channel_format(audio_format: AudioFormat) -> bool:
        return audio_format == MULAW_8KHZ or (
            audio_format.encoding == AudioEncoding.LINEAR
            and audio_format.bit_depth == 16
            and audio_format.channels == 1
        )
