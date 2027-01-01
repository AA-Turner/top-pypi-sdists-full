"""OpenAI GPT-Live speech model integration."""

import asyncio
import audioop
import base64
import binascii
import json
import os
from collections import deque
from typing import Any, Dict, Literal, Optional, cast
from uuid import uuid4

import aiohttp
import structlog
from pydantic import BaseModel, ConfigDict, ValidationError, field_validator

from rasa.api.voice.speech_model.v1._websocket import SpeechModelWebSocket
from rasa.api.voice.speech_model.v1.constants import (
    OPENAI_LIVE_INPUT_SPEECH_GAP_MS,
    OPENAI_LIVE_SESSION_CLOSE_TIMEOUT_SECONDS,
    OPENAI_LIVE_TRANSCRIPT_HISTORY_MS,
    OPENAI_LIVE_WEBSOCKET_URL,
)
from rasa.api.voice.speech_model.v1.engine import (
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
    L16_24KHZ,
    MULAW_8KHZ,
    AudioEncoding,
    AudioFormat,
    RasaAudioBytes,
)
from rasa.shared.constants import OPENAI_API_KEY_ENV_VAR

logger = structlog.get_logger(__name__)

_CLIENT_DELEGATION_INSTRUCTIONS = """
Delegation policy:
Backend tools:
- Rasa agent: use the agent capabilities described in the preceding instructions.

Generate <|SpawnThinking|> when:
- The request needs an agent capability or careful reasoning.
- A correction, confirmation, or new detail changes work already requested.

Do not generate <|SpawnThinking|> when:
- You can answer from the live conversation or a still-current agent result.
- You need a brief clarification before the agent can act.

Generate <|SpawnThinking|> before giving an answer that depends on agent work.
Do not guess the result while waiting.
""".strip()


class OpenAILiveConfig(BaseModel):
    """Configure an OpenAI GPT-Live interaction-model session."""

    model: Literal["gpt-live-1"] = "gpt-live-1"
    voice: str = "marin"
    instructions: str

    model_config = ConfigDict(extra="forbid", frozen=True)

    @field_validator("instructions")
    @classmethod
    def _instructions_must_not_be_empty(cls, instructions: str) -> str:
        if not instructions.strip():
            raise ValueError("instructions must not be empty")
        return instructions


class _TranscriptFragment(BaseModel):
    role: Literal["caller", "interaction_model"]
    delta: str
    start_ms: int
    end_ms: int

    model_config = ConfigDict(frozen=True)


class OpenAILiveEngine(SpeechModel):
    """Exchange channel audio and Rasa background work with GPT-Live."""

    provider_name = "OpenAI GPT-Live"

    @classmethod
    def from_config_dict(
        cls,
        config: Dict[str, Any],
        audio_format: AudioFormat,
        output_audio_sender: Optional[OutputAudioSender] = None,
        interrupt_playback: Optional[InterruptPlayback] = None,
    ) -> "OpenAILiveEngine":
        """Validate GPT-Live configuration and create its engine."""
        try:
            validated_config = OpenAILiveConfig.model_validate(config)
        except ValidationError as error:
            details = "; ".join(
                f"{'.'.join(str(part) for part in item['loc'])}: {item['msg']}"
                for item in error.errors(include_input=False)
            )
            raise SpeechModelConfigException(
                f"Invalid OpenAI GPT-Live configuration: {details}"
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
        config: OpenAILiveConfig,
        connection: Optional[aiohttp.ClientWebSocketResponse] = None,
        output_audio_sender: Optional[OutputAudioSender] = None,
        interrupt_playback: Optional[InterruptPlayback] = None,
    ) -> None:
        """Initialize the engine without opening a network connection."""
        if not self._is_supported_channel_format(audio_format):
            raise ValueError(
                "OpenAI GPT-Live does not support the voice channel audio format "
                f"{audio_format}."
            )
        super().__init__(audio_format)
        self.config = config
        self._websocket = SpeechModelWebSocket(self.provider_name, connection)
        self._output_audio_sender = output_audio_sender
        self._interrupt_playback = interrupt_playback
        self._input_resample_state: Optional[tuple] = None
        self._output_resample_state: Optional[tuple] = None
        self._transcript_fragments: deque[_TranscriptFragment] = deque()
        self._last_delegation_offset_ms = 0
        self._last_input_end_ms: Optional[int] = None
        self._started = False

    async def connect(self) -> None:
        """Open the GPT-Live websocket and wait until its session is ready."""
        if self._started:
            return
        if not self._websocket.is_open:
            api_key = os.environ.get(OPENAI_API_KEY_ENV_VAR)
            if not api_key:
                raise SpeechModelConfigException(
                    f"{OPENAI_API_KEY_ENV_VAR} must be set to use OpenAI GPT-Live."
                )
            await self._websocket.open(
                OPENAI_LIVE_WEBSOCKET_URL, {"Authorization": f"Bearer {api_key}"}
            )
        await self._send_event(
            {
                "type": "session.start",
                "event_id": self._event_id("session_start"),
                "session": self._session_config(),
            }
        )
        while True:
            event = self._decode_event(await self._websocket.receive())
            if event.get("type") == "session.started":
                self._started = True
                return
            self._raise_for_error(event)

    async def close(self) -> None:
        """Finalize the GPT-Live session and close its websocket."""
        if not self._websocket.is_open:
            return
        if self._started:
            await self._send_event({"type": "session.close"})
            try:
                async with asyncio.timeout(OPENAI_LIVE_SESSION_CLOSE_TIMEOUT_SECONDS):
                    while True:
                        event = self._decode_event(await self._websocket.receive())
                        if event.get("type") == "session.closed":
                            break
                        self._raise_for_error(event)
            except TimeoutError:
                logger.warning("voice_channel.speech_model.session_close_timed_out")
        self._started = False
        await self._websocket.close()

    async def send_audio(self, audio: RasaAudioBytes) -> None:
        """Append one base64-encoded caller audio chunk to GPT-Live."""
        if audio.format != self.audio_format:
            raise ValueError(
                f"Expected audio format {self.audio_format}; received {audio.format}."
            )
        provider_audio = self._channel_audio_to_provider(audio.data)
        await self._send_event(
            {
                "type": "session.input_audio.append",
                "audio": base64.b64encode(provider_audio).decode("ascii"),
            }
        )

    async def run(self, on_background_input: BackgroundInputHandler) -> None:
        """Route GPT-Live audio, transcript fragments, and client delegations.

        Returns when GPT-Live ends the session.

        Raises:
            SpeechModelConnectionException: If GPT-Live reported an error or
                the connection dropped.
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
            if event_type == "session.output_audio.delta":
                await self._send_output_audio(event)
            elif event_type == "session.input_transcript.delta":
                await self._record_transcript(event, "caller")
            elif event_type == "session.output_transcript.delta":
                await self._record_transcript(event, "interaction_model")
            elif event_type == "session.delegation.created":
                await self._dispatch_delegation(event, on_background_input)
            elif event_type == "session.closed":
                self._started = False
                return
            else:
                self._raise_for_error(event)

    async def send_initial_context(self, messages: list[str]) -> None:
        """Give session-start messages to GPT-Live as spoken commentary."""
        if messages:
            await self._send_commentary(None, "\n".join(messages))

    async def send_background_result(self, call_id: str, messages: list[str]) -> None:
        """Return completed Rasa work to its GPT-Live client delegation."""
        content = "\n".join(messages)
        if not content:
            content = "The background agent completed without a spoken response."
        await self._send_commentary(call_id, content)

    def _session_config(self) -> dict[str, Any]:
        return {
            "model": self.config.model,
            "instructions": (
                f"{self.config.instructions.rstrip()}\n\n"
                f"{_CLIENT_DELEGATION_INSTRUCTIONS}"
            ),
            "audio": {
                "format": self._provider_audio_format(),
                "output": {"voice": self.config.voice},
            },
            "delegation": {"type": "client"},
            "store": False,
        }

    async def _record_transcript(
        self,
        event: dict[str, Any],
        role: Literal["caller", "interaction_model"],
    ) -> None:
        delta = event.get("delta")
        start_ms = event.get("start_ms")
        end_ms = event.get("end_ms")
        if (
            not isinstance(delta, str)
            or not isinstance(start_ms, int)
            or not isinstance(end_ms, int)
        ):
            logger.warning("voice_channel.speech_model.invalid_transcript_delta")
            return
        if (
            role == "caller"
            and self._interrupt_playback is not None
            and (
                self._last_input_end_ms is None
                or start_ms - self._last_input_end_ms > OPENAI_LIVE_INPUT_SPEECH_GAP_MS
            )
        ):
            await self._interrupt_playback()
        if role == "caller":
            self._last_input_end_ms = max(end_ms, self._last_input_end_ms or end_ms)
        self._transcript_fragments.append(
            _TranscriptFragment(
                role=role,
                delta=delta,
                start_ms=start_ms,
                end_ms=end_ms,
            )
        )
        history_cutoff_ms = end_ms - OPENAI_LIVE_TRANSCRIPT_HISTORY_MS
        while (
            self._transcript_fragments
            and self._transcript_fragments[0].end_ms < history_cutoff_ms
        ):
            self._transcript_fragments.popleft()

    async def _dispatch_delegation(
        self,
        event: dict[str, Any],
        on_background_input: BackgroundInputHandler,
    ) -> None:
        delegation = event.get("delegation")
        offset_ms = event.get("offset_ms")
        if not isinstance(delegation, dict) or not isinstance(offset_ms, int):
            logger.warning("voice_channel.speech_model.invalid_delegation")
            return
        call_id = delegation.get("id")
        if delegation.get("target") != "client" or not isinstance(call_id, str):
            return
        fragments = sorted(
            (
                fragment
                for fragment in self._transcript_fragments
                if fragment.end_ms > self._last_delegation_offset_ms
                and fragment.start_ms <= offset_ms
            ),
            key=lambda fragment: (fragment.start_ms, fragment.end_ms),
        )
        message = self._background_request(fragments)
        self._last_delegation_offset_ms = offset_ms
        if not message.strip():
            logger.warning(
                "voice_channel.speech_model.missing_delegation_transcript",
                provider=self.provider_name,
                call_id=call_id,
            )
            await self._send_commentary(
                call_id,
                "The caller transcript was unavailable. Ask the caller to repeat it.",
            )
            return
        logger.debug(
            "voice_channel.speech_model.background_input_received",
            provider=self.provider_name,
            call_id=call_id,
            request_length=len(message),
            request=message,
        )
        await on_background_input(call_id, message)

    @staticmethod
    def _background_request(fragments: list[_TranscriptFragment]) -> str:
        caller_messages = OpenAILiveEngine._transcript_messages(fragments, "caller")
        caller_message = " ".join(caller_messages)
        if not caller_message.strip():
            return ""

        interaction_messages = OpenAILiveEngine._transcript_messages(
            fragments, "interaction_model"
        )
        if not interaction_messages:
            return caller_message

        return (
            f"interaction_model: {interaction_messages[-1]}\n"
            f"caller: {caller_message}"
        )

    @staticmethod
    def _transcript_messages(
        fragments: list[_TranscriptFragment],
        role: Literal["caller", "interaction_model"],
    ) -> list[str]:
        messages = []
        current_message = []
        for fragment in fragments:
            if fragment.role == role:
                current_message.append(fragment.delta)
            elif current_message:
                messages.append(" ".join("".join(current_message).split()))
                current_message = []
        if current_message:
            messages.append(" ".join("".join(current_message).split()))
        return messages

    async def _send_output_audio(self, event: dict[str, Any]) -> None:
        delta = event.get("delta")
        if not isinstance(delta, str):
            logger.warning("voice_channel.speech_model.invalid_audio_delta")
            return
        try:
            provider_audio = base64.b64decode(delta, validate=True)
            channel_audio = self._provider_audio_to_channel(provider_audio)
        except (audioop.error, binascii.Error, ValueError):
            logger.warning("voice_channel.speech_model.invalid_audio_delta")
            return
        if self._output_audio_sender is None:
            raise RuntimeError("Speech model audio output is not configured.")
        await self._output_audio_sender(
            RasaAudioBytes(channel_audio, format=self.audio_format)
        )

    async def _send_commentary(
        self, delegation_id: Optional[str], content: str
    ) -> None:
        await self._send_event(
            {
                "type": "session.commentary.append",
                "event_id": self._event_id("commentary"),
                "delegation_id": delegation_id,
                "content": content,
            }
        )

    async def _send_event(self, event: dict[str, Any]) -> None:
        await self._websocket.send_json(event)

    @staticmethod
    def _decode_event(raw_event: str | bytes) -> dict[str, Any]:
        try:
            event = json.loads(raw_event)
        except (json.JSONDecodeError, UnicodeDecodeError) as error:
            raise SpeechModelConnectionException(
                "OpenAI GPT-Live sent invalid JSON."
            ) from error
        if not isinstance(event, dict):
            raise SpeechModelConnectionException(
                "OpenAI GPT-Live sent an invalid event."
            )
        return cast(dict[str, Any], event)

    @staticmethod
    def _raise_for_error(event: dict[str, Any]) -> None:
        if event.get("type") != "error":
            return
        error = event.get("error")
        message = error.get("message") if isinstance(error, dict) else None
        raise SpeechModelConnectionException(
            message if isinstance(message, str) else "OpenAI GPT-Live error."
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

    def _provider_audio_format(self) -> dict[str, Any]:
        if self.audio_format == MULAW_8KHZ:
            return {"type": "audio/pcmu", "rate": 8000}
        return {"type": "audio/pcm", "rate": self._provider_sample_rate()}

    def _provider_sample_rate(self) -> int:
        if self.audio_format.sample_rate in {16000, 24000}:
            return self.audio_format.sample_rate
        return L16_24KHZ.sample_rate

    def _channel_audio_to_provider(self, audio: bytes) -> bytes:
        if self.audio_format == MULAW_8KHZ:
            return audio
        provider_sample_rate = self._provider_sample_rate()
        if self.audio_format.sample_rate == provider_sample_rate:
            return audio
        converted, self._input_resample_state = audioop.ratecv(
            audio,
            2,
            1,
            self.audio_format.sample_rate,
            provider_sample_rate,
            self._input_resample_state,
        )
        return converted

    def _provider_audio_to_channel(self, audio: bytes) -> bytes:
        if self.audio_format == MULAW_8KHZ:
            return audio
        provider_sample_rate = self._provider_sample_rate()
        if self.audio_format.sample_rate == provider_sample_rate:
            return audio
        converted, self._output_resample_state = audioop.ratecv(
            audio,
            2,
            1,
            provider_sample_rate,
            self.audio_format.sample_rate,
            self._output_resample_state,
        )
        return converted
