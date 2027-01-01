"""Speech model contract and OpenAI-compatible implementation."""

import audioop
import base64
import binascii
import json
from abc import ABC, abstractmethod
from types import TracebackType
from typing import Any, Awaitable, Callable, Dict, Optional, cast

import structlog
from openai import AsyncOpenAI
from openai.resources.realtime.realtime import (
    AsyncRealtimeConnection,
    AsyncRealtimeConnectionManager,
)
from openai.types.realtime.conversation_item_param import ConversationItemParam
from openai.types.realtime.input_audio_buffer_speech_started_event import (
    InputAudioBufferSpeechStartedEvent,
)
from openai.types.realtime.realtime_session_create_request_param import (
    RealtimeSessionCreateRequestParam,
)
from openai.types.realtime.response_audio_delta_event import ResponseAudioDeltaEvent
from openai.types.realtime.response_function_call_arguments_done_event import (
    ResponseFunctionCallArgumentsDoneEvent,
)
from pydantic import BaseModel, ConfigDict, ValidationError, field_validator

from rasa.api.voice.speech_model.v1.constants import DELEGATE_TOOL_NAME
from rasa.api.voice.speech_model.v1.exceptions import (
    SpeechModelConfigException,
    SpeechModelConnectionException,
)
from rasa.api.voice.v1.audio import (
    L16_24KHZ,
    MULAW_8KHZ,
    AudioEncoding,
    AudioFormat,
    RasaAudioBytes,
)

logger = structlog.get_logger(__name__)

DELEGATION_INSTRUCTIONS = """
When you call delegate_to_background, write `message` in first person as if the
caller were speaking directly to the background agent. Preserve explicit
confirmations, denials, corrections, identifiers, and requested actions. Never
replace them with a third-person summary such as "the user wants ...". If the
background agent asked a question, send the caller's answer to that question,
not a summary of the overall goal. Once the background agent responds to a
delegated request, it owns that task until its result says the task is complete.
Relay its questions to the caller and always call delegate_to_background with
the caller's next answer before asking another task-specific question. Do not
collect task fields or advance the workflow yourself. Background-agent results
contain `messages` in their original order. Treat them as authoritative and
communicate them naturally without claiming an action succeeded unless the
result says it did.
""".strip()

OutputAudioSender = Callable[[RasaAudioBytes], Awaitable[None]]
InterruptPlayback = Callable[[], Awaitable[None]]
BackgroundInputHandler = Callable[[str, str], Awaitable[None]]


class RealtimeSpeechModelConfig(BaseModel):
    """Configure behavior shared by OpenAI-compatible Realtime providers."""

    model: str
    instructions: str
    max_output_tokens: int = 4096

    model_config = ConfigDict(extra="forbid", frozen=True)

    @field_validator("instructions")
    @classmethod
    def _instructions_must_not_be_empty(cls, instructions: str) -> str:
        if not instructions.strip():
            raise ValueError("instructions must not be empty")
        return instructions


class SpeechModel(ABC):
    """Exchange live audio and background work with a speech model provider."""

    provider_name = "Speech model"

    def __init__(self, audio_format: AudioFormat) -> None:
        """Initialize a session that uses one format in both audio directions."""
        self.audio_format = audio_format

    @classmethod
    @abstractmethod
    def from_config_dict(
        cls,
        config: Dict[str, Any],
        audio_format: AudioFormat,
        output_audio_sender: Optional[OutputAudioSender] = None,
        interrupt_playback: Optional[InterruptPlayback] = None,
    ) -> "SpeechModel":
        """Create a speech model from its provider-specific configuration."""

    @abstractmethod
    async def connect(self) -> None:
        """Open and configure the provider session."""

    @abstractmethod
    async def close(self) -> None:
        """Close the provider session and release its resources."""

    @abstractmethod
    async def send_audio(self, audio: RasaAudioBytes) -> None:
        """Send one caller audio chunk to the speech model."""

    @abstractmethod
    async def run(self, on_background_input: BackgroundInputHandler) -> None:
        """Handle provider output until its session ends."""

    @abstractmethod
    async def send_initial_context(self, messages: list[str]) -> None:
        """Give session-start messages to the speech model and request a reply."""

    @abstractmethod
    async def send_background_result(self, call_id: str, messages: list[str]) -> None:
        """Return completed background work to its correlated model request."""

    async def __aenter__(self) -> "SpeechModel":
        """Connect the provider session when entering an async context."""
        await self.connect()
        return self

    async def __aexit__(
        self,
        exc_type: Optional[type[BaseException]],
        exc_value: Optional[BaseException],
        traceback: Optional[TracebackType],
    ) -> bool:
        """Close the session without suppressing exceptions from the context."""
        await self.close()
        return False


class OpenAICompatibleSpeechModel(SpeechModel):
    """Implement the shared OpenAI-compatible Realtime protocol."""

    config_type: type[RealtimeSpeechModelConfig]
    config_error_name: str

    @classmethod
    def from_config_dict(
        cls,
        config: Dict[str, Any],
        audio_format: AudioFormat,
        output_audio_sender: Optional[OutputAudioSender] = None,
        interrupt_playback: Optional[InterruptPlayback] = None,
    ) -> "OpenAICompatibleSpeechModel":
        """Validate provider configuration and create its engine."""
        try:
            validated_config = cls.config_type.model_validate(config)
        except ValidationError as error:
            details = "; ".join(
                f"{'.'.join(str(part) for part in item['loc'])}: {item['msg']}"
                for item in error.errors(include_input=False)
            )
            raise SpeechModelConfigException(
                f"Invalid {cls.config_error_name} configuration: {details}"
            ) from error
        return cls(
            audio_format=audio_format,
            config=validated_config,
            output_audio_sender=output_audio_sender,
            interrupt_playback=interrupt_playback,
        )

    def __init__(
        self,
        audio_format: AudioFormat,
        config: RealtimeSpeechModelConfig,
        client: Optional[AsyncOpenAI] = None,
        output_audio_sender: Optional[OutputAudioSender] = None,
        interrupt_playback: Optional[InterruptPlayback] = None,
    ) -> None:
        """Initialize the engine without opening a network connection."""
        if not self._is_supported_channel_format(audio_format):
            raise ValueError(
                f"{self.provider_name} does not support the voice channel audio "
                f"format {audio_format}."
            )
        super().__init__(audio_format)
        self.config = config
        self._output_audio_sender = output_audio_sender
        self._interrupt_playback = interrupt_playback
        self._input_resample_state: Optional[tuple] = None
        self._output_resample_state: Optional[tuple] = None
        self._client = client
        self._owns_client = client is None
        self._connection_manager: Optional[AsyncRealtimeConnectionManager] = None
        self._connection: Optional[AsyncRealtimeConnection] = None

    async def connect(self) -> None:
        """Open the Realtime websocket and configure the provider session."""
        if self._connection is not None:
            return
        if self._client is None:
            self._client = self._create_client()
        self._connection_manager = self._client.realtime.connect(
            model=self.config.model
        )
        self._connection = await self._connection_manager.__aenter__()
        await self._connection.session.update(session=self._session_config())

    def _create_client(self) -> AsyncOpenAI:
        return AsyncOpenAI()

    async def close(self) -> None:
        """Close the Realtime websocket and an internally-created API client."""
        if self._connection_manager is not None:
            await self._connection_manager.__aexit__(None, None, None)
        self._connection = None
        self._connection_manager = None
        if self._owns_client and self._client is not None:
            await self._client.close()
            self._client = None

    async def send_audio(self, audio: RasaAudioBytes) -> None:
        """Append a base64-encoded caller audio chunk to the provider buffer."""
        if audio.format != self.audio_format:
            raise ValueError(
                f"Expected audio format {self.audio_format}; received {audio.format}."
            )
        connection = self._require_connection()
        provider_audio = self._channel_audio_to_provider(audio.data)
        encoded_audio = base64.b64encode(provider_audio).decode("ascii")
        await connection.input_audio_buffer.append(audio=encoded_audio)

    async def run(self, on_background_input: BackgroundInputHandler) -> None:
        """Route provider audio, interruptions, and background requests."""
        connection = self._require_connection()
        async for provider_event in connection:
            if isinstance(provider_event, ResponseAudioDeltaEvent):
                await self._send_output_audio(provider_event)
            elif isinstance(provider_event, ResponseFunctionCallArgumentsDoneEvent):
                background_input = self._translate_background_input(provider_event)
                if background_input is not None:
                    call_id, message = background_input
                    logger.debug(
                        "voice_channel.speech_model.background_input_received",
                        provider=self.provider_name,
                        call_id=call_id,
                        request_length=len(message),
                        arguments=provider_event.arguments,
                        request=message,
                    )
                    await on_background_input(call_id, message)
            elif isinstance(provider_event, InputAudioBufferSpeechStartedEvent):
                if self._interrupt_playback is not None:
                    await self._interrupt_playback()

    async def _send_output_audio(self, provider_event: ResponseAudioDeltaEvent) -> None:
        audio = self._translate_audio(provider_event)
        if audio is None:
            return
        if self._output_audio_sender is None:
            raise RuntimeError("Speech model audio output is not configured.")
        await self._output_audio_sender(audio)

    async def send_background_result(self, call_id: str, messages: list[str]) -> None:
        """Add a correlated tool result and ask the model to respond with it."""
        connection = self._require_connection()
        item = cast(
            ConversationItemParam,
            {
                "type": "function_call_output",
                "call_id": call_id,
                "output": json.dumps({"messages": messages}),
            },
        )
        await connection.conversation.item.create(item=item)
        await connection.response.create()

    async def send_initial_context(self, messages: list[str]) -> None:
        """Add session-start messages as authoritative background context."""
        if not messages:
            return
        connection = self._require_connection()
        context = json.dumps({"messages": messages})
        item = cast(
            ConversationItemParam,
            {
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
        )
        await connection.conversation.item.create(item=item)
        await connection.response.create()

    def _session_config(self) -> RealtimeSessionCreateRequestParam:
        session: dict[str, Any] = {
            "type": "realtime",
            "model": self.config.model,
            "instructions": (
                f"{self.config.instructions.rstrip()}\n\n{DELEGATION_INSTRUCTIONS}"
            ),
            "output_modalities": ["audio"],
            "audio": {
                "input": {
                    "format": self._input_audio_format_config(),
                    "turn_detection": self._turn_detection_config(),
                },
                "output": self._audio_output_config(),
            },
            "max_output_tokens": self.config.max_output_tokens,
            "tool_choice": "auto",
            "tools": [self._delegation_tool()],
        }
        return cast(RealtimeSessionCreateRequestParam, session)

    def _delegation_tool(self) -> dict[str, Any]:
        properties: dict[str, Any] = {
            "message": {
                "type": "string",
                "description": (
                    "The caller's message in first person, preserving confirmations, "
                    "denials, corrections, identifiers, and requested actions exactly."
                ),
            },
            **self._additional_delegation_properties(),
        }
        return {
            "type": "function",
            "name": DELEGATE_TOOL_NAME,
            "description": (
                "Send the caller's message to the background agent when its "
                "capabilities or background work are needed. Preserve the caller's "
                "meaning exactly."
            ),
            "parameters": {
                "type": "object",
                "properties": properties,
                "required": ["message", *self._additional_required_properties()],
                "additionalProperties": False,
            },
        }

    def _additional_delegation_properties(self) -> dict[str, Any]:
        return {}

    def _additional_required_properties(self) -> list[str]:
        return []

    @abstractmethod
    def _turn_detection_config(self) -> Any:
        """Return provider turn-detection configuration."""

    @abstractmethod
    def _audio_output_config(self) -> dict[str, Any]:
        """Return provider audio-output configuration."""

    @abstractmethod
    def _provider_outputs_mulaw(self) -> bool:
        """Return whether the provider sends G.711 mu-law output."""

    def _require_connection(self) -> AsyncRealtimeConnection:
        if self._connection is None:
            raise SpeechModelConnectionException(
                f"{self.provider_name} session is not connected."
            )
        return self._connection

    def _translate_audio(
        self, provider_event: ResponseAudioDeltaEvent
    ) -> Optional[RasaAudioBytes]:
        try:
            provider_audio = base64.b64decode(provider_event.delta, validate=True)
            audio = self._provider_audio_to_channel(provider_audio)
        except (audioop.error, binascii.Error, ValueError):
            logger.warning(
                "voice_channel.speech_model.invalid_audio_delta",
                provider=self.provider_name,
                response_id=provider_event.response_id,
            )
            return None
        return RasaAudioBytes(audio, format=self.audio_format)

    @staticmethod
    def _is_supported_channel_format(audio_format: AudioFormat) -> bool:
        return audio_format == MULAW_8KHZ or (
            audio_format.encoding == AudioEncoding.LINEAR
            and audio_format.bit_depth == 16
            and audio_format.channels == 1
        )

    def _input_audio_format_config(self) -> Any:
        if self.audio_format == MULAW_8KHZ:
            return {"type": "audio/pcmu"}
        return {"type": "audio/pcm", "rate": L16_24KHZ.sample_rate}

    def _channel_audio_to_provider(self, audio: bytes) -> bytes:
        if self.audio_format == MULAW_8KHZ:
            return audio
        converted, self._input_resample_state = audioop.ratecv(
            audio,
            2,
            1,
            self.audio_format.sample_rate,
            L16_24KHZ.sample_rate,
            self._input_resample_state,
        )
        return converted

    def _provider_audio_to_channel(self, audio: bytes) -> bytes:
        if self._provider_outputs_mulaw():
            return audio
        converted, self._output_resample_state = audioop.ratecv(
            audio,
            2,
            1,
            L16_24KHZ.sample_rate,
            self.audio_format.sample_rate,
            self._output_resample_state,
        )
        if self.audio_format == MULAW_8KHZ:
            return audioop.lin2ulaw(converted, 2)
        return converted

    def _translate_background_input(
        self, provider_event: ResponseFunctionCallArgumentsDoneEvent
    ) -> Optional[tuple[str, str]]:
        if provider_event.name != DELEGATE_TOOL_NAME:
            return None
        try:
            arguments: Any = json.loads(provider_event.arguments)
        except json.JSONDecodeError:
            arguments = None
        if not isinstance(arguments, dict):
            return self._invalid_background_input(provider_event.call_id)
        message = arguments.get("message")
        if not isinstance(message, str) or not message.strip():
            return self._invalid_background_input(provider_event.call_id)
        return provider_event.call_id, message

    @staticmethod
    def _invalid_background_input(call_id: str) -> None:
        logger.warning(
            "voice_channel.speech_model.invalid_background_input",
            call_id=call_id,
        )
        return None
