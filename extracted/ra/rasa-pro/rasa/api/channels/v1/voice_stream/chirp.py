from __future__ import annotations

import json
import time
import uuid
from typing import Any, Dict, Optional, Text

import structlog
from sanic import (  # type: ignore[attr-defined]
    Blueprint,
    HTTPResponse,
    Request,
    Websocket,
    response,
)

from rasa.api.channels._auth import requires_basic_auth
from rasa.api.channels._credentials import CredentialsConnectMixin, peer_class
from rasa.api.channels._runtime import RuntimeAgent
from rasa.api.channels.v1.voice_stream.voice_channel.input_channel import (
    VoiceInputChannel,
)
from rasa.api.channels.v1.voice_stream.voice_channel.output_channel import (
    VoiceOutputChannel,
)
from rasa.api.channels.v1.voice_stream.voice_channel.types import (
    ContinueConversationAction,
    MarkerInput,
    MarkerMessageOutput,
    NewAudioAction,
    PlaybackMarkerAckAction,
    VoiceChannelAction,
)
from rasa.api.voice.tts.v1.base.engine import TTSEngine
from rasa.core.channels.voice_ready.utils import (
    CallParameters,
    validate_username_password_credentials,
)
from rasa.core.channels.voice_stream.audio_bytes import L16_16KHZ, RasaAudioBytes
from rasa.core.channels.voice_stream.call_state import (
    call_state,
)
from rasa.core.channels.voice_stream.util import repack_voice_credentials
from rasa.core.voice.event_composition.events.input_events import MarkerType

logger = structlog.get_logger()

CHIRP_SAMPLE_RATE = L16_16KHZ.sample_rate
CHIRP_SAMPLE_WIDTH_BYTES = 2
CHIRP_BOT_UTTERANCE_ID_KEY = "bot_utterance_id"
CHIRP_SPEECH_STARTED = "speech.started"
CHIRP_SPEECH_COMPLETED = "speech.completed"
CHIRP_MARK = "mark"


def make_chirp_event(event_type: str, data: Dict[str, Any]) -> str:
    """Create a CHIRP text event."""
    return json.dumps(
        {
            "type": event_type,
            "id": str(uuid.uuid4()),
            "ts_ms": int(time.time() * 1000),
            "data": data,
        }
    )


class ChirpOutputChannel(VoiceOutputChannel):
    @classmethod
    def name(cls) -> str:
        return "chirp"

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        self.current_utterance_id: Optional[str] = None

    def rasa_audio_bytes_to_channel_bytes(
        self, rasa_audio_bytes: RasaAudioBytes
    ) -> bytes:
        return rasa_audio_bytes.data

    def channel_bytes_to_message(self, recipient_id: str, channel_bytes: bytes) -> str:
        raise NotImplementedError("CHIRP sends audio as raw WebSocket binary frames.")

    async def send_audio_bytes(
        self, recipient_id: str, audio_bytes: RasaAudioBytes
    ) -> None:
        if self.recording_session is not None:
            self.recording_session.record_bot_audio(audio_bytes)
        await self.voice_websocket.send(
            self.rasa_audio_bytes_to_channel_bytes(audio_bytes)
        )

    def create_marker_message(self, marker_input: MarkerInput) -> MarkerMessageOutput:
        marker_id = uuid.uuid4().hex
        return MarkerMessageOutput(
            message_id=marker_id,
            message=make_chirp_event(CHIRP_MARK, {"name": marker_id}),
        )

    async def send_start_marker(self, marker_input: MarkerInput) -> None:
        self.current_utterance_id = f"rasa-{uuid.uuid4().hex}"
        call_state.channel_data[CHIRP_BOT_UTTERANCE_ID_KEY] = self.current_utterance_id

        marker = self._create_speech_event(
            MarkerInput(
                recipient_id=marker_input.recipient_id,
                marker_type=MarkerType.START,
            )
        )
        await self._send_marker_message_via_websocket(marker.message_id, marker.message)
        await self.send_marker_message(marker_input)

    async def send_end_marker(self, marker_input: MarkerInput) -> None:
        # Pop before any await so interrupt_playback cannot claim the same utterance.
        bot_utterance_id = call_state.channel_data.pop(CHIRP_BOT_UTTERANCE_ID_KEY, None)
        if bot_utterance_id is not None:
            marker = self._create_speech_event(marker_input)
            await self._send_marker_message_via_websocket(
                marker.message_id, marker.message
            )
            self.latest_message_id = marker.message_id
            await self.send_marker_message(marker_input)
        elif self.current_utterance_id is not None:
            self.latest_message_id = self.current_utterance_id
            self.current_utterance_id = None

    def _create_speech_event(self, marker_input: MarkerInput) -> MarkerMessageOutput:
        if self.current_utterance_id is None:
            self.current_utterance_id = f"rasa-{uuid.uuid4().hex}"

        utterance_id = self.current_utterance_id
        event_type = (
            CHIRP_SPEECH_STARTED
            if marker_input.marker_type == MarkerType.START
            else CHIRP_SPEECH_COMPLETED
        )

        if marker_input.marker_type == MarkerType.END:
            self.current_utterance_id = None

        return MarkerMessageOutput(
            message_id=utterance_id,
            message=make_chirp_event(
                event_type,
                {"utterance_id": utterance_id},
            ),
        )


class ChirpInputChannel(CredentialsConnectMixin, VoiceInputChannel):
    @classmethod
    def name(cls) -> str:
        return "chirp"

    def __init__(
        self,
        server_url: str | None = None,
        asr_config: Dict[str, Any] | None = None,
        tts_config: Dict[str, Any] | None = None,
        username: Optional[Text] = None,
        password: Optional[Text] = None,
        **voice_config: Any,
    ) -> None:
        super().__init__(
            server_url,
            asr_config,
            tts_config,
            **voice_config,
        )
        self.username = username
        self.password = password
        self.audio_format = L16_16KHZ

    @classmethod
    def from_credentials(
        cls, credentials: Optional[Dict[Text, Any]]
    ) -> ChirpInputChannel:
        cls.validate_credentials(credentials)
        new_creds = repack_voice_credentials(credentials or {})
        return cls(**new_creds)

    @classmethod
    def validate_credentials(cls, credentials: Optional[Dict[Text, Any]]) -> None:
        cls.validate_basic_credentials(credentials)
        username = credentials.get("username")  # type: ignore[union-attr]
        password = credentials.get("password")  # type: ignore[union-attr]
        validate_username_password_credentials(username, password, "CHIRP")

    def channel_bytes_to_rasa_audio_bytes(self, input_bytes: bytes) -> RasaAudioBytes:
        return RasaAudioBytes(input_bytes, format=self.audio_format)

    async def collect_call_parameters(
        self,
        channel_websocket: Websocket,
        request: Optional[Any] = None,
    ) -> Optional[CallParameters]:
        call_id = f"chirp-{uuid.uuid4()}"
        language: Optional[str] = None
        if request is not None:
            language = request.args.get("language") or None

        return CallParameters(
            call_id=call_id,
            user_phone="chirp",
            bot_phone="chirp",
            stream_id=call_id,
            language=language,
        )

    async def map_input_message(
        self, message: Any, ws: Websocket
    ) -> VoiceChannelAction:
        if isinstance(message, bytes):
            return await self._map_binary_message(message, ws)

        return await self._map_text_event(message, ws)

    async def interrupt_playback(
        self, ws: Websocket, call_parameters: CallParameters
    ) -> None:
        """Stop bot playback on Bluejay and signal the Digital Human can speak."""
        bot_utterance_id = call_state.channel_data.pop(CHIRP_BOT_UTTERANCE_ID_KEY, None)
        if bot_utterance_id:
            await ws.send(
                make_chirp_event(
                    CHIRP_SPEECH_COMPLETED,
                    {"utterance_id": bot_utterance_id},
                )
            )

        utterance_id = f"user-{uuid.uuid4().hex}"
        await ws.send(
            make_chirp_event(CHIRP_SPEECH_STARTED, {"utterance_id": utterance_id})
        )

    def create_output_channel(
        self, voice_websocket: Websocket, tts_engine: Optional[TTSEngine]
    ) -> VoiceOutputChannel:
        return peer_class(self, ChirpOutputChannel)(
            voice_websocket=voice_websocket,
            tts_engine=tts_engine,
            tts_cache=self.tts_cache,
            audio_format=self.audio_format,
        )

    def conversation_blueprint(self, agent: RuntimeAgent) -> Blueprint:
        """Register CHIRP routes; used by ``channel.register()`` at startup."""
        self._runtime_agent = agent
        blueprint = Blueprint("chirp", __name__)

        @blueprint.route("/", methods=["GET"])
        async def health(_: Request) -> HTTPResponse:
            return response.json({"status": "ok"})

        @blueprint.websocket("/websocket")  # type: ignore[misc]
        @requires_basic_auth(self.username, self.password)
        async def handle_message(request: Request, ws: Websocket) -> None:
            try:
                await self.run_audio_streaming(self._runtime_agent, ws, request=request)
            except Exception as e:
                logger.error("chirp.websocket.error", error=str(e))
                await ws.close(code=1011, reason="Error during audio streaming")

        return blueprint

    async def _send_session_error(self, ws: Websocket, code: str, message: str) -> None:
        await ws.send(
            make_chirp_event(
                "session.error",
                {
                    "code": code,
                    "message": message,
                },
            )
        )

    async def _map_binary_message(
        self, message: bytes, ws: Websocket
    ) -> VoiceChannelAction:
        if not message or len(message) % CHIRP_SAMPLE_WIDTH_BYTES != 0:
            await self._send_session_error(
                ws,
                "INVALID_AUDIO_FRAME",
                "Audio frames must be non-empty and have an even byte length.",
            )
            return ContinueConversationAction()

        return NewAudioAction(self.channel_bytes_to_rasa_audio_bytes(message))

    async def _map_text_event(self, message: str, ws: Websocket) -> VoiceChannelAction:
        try:
            event = json.loads(message)
        except json.JSONDecodeError:
            await self._send_session_error(
                ws,
                "INVALID_MESSAGE",
                "Text frames must be valid JSON.",
            )
            return ContinueConversationAction()

        event_type = event.get("type")
        data = event.get("data") or {}

        if event_type in {CHIRP_SPEECH_STARTED, CHIRP_SPEECH_COMPLETED}:
            # User speech boundaries come from Rasa's own ASR on the streamed audio,
            # so the client's VAD events are accepted but not acted on.
            logger.debug(
                "chirp.speech_event.ignored",
                event_type=event_type,
                utterance_id=data.get("utterance_id"),
            )
        elif event_type == CHIRP_MARK:
            marker_name = data.get("name")
            if not marker_name:
                await self._send_session_error(
                    ws,
                    "MISSING_FIELD",
                    "mark requires data.name.",
                )
                return ContinueConversationAction()

            return PlaybackMarkerAckAction(marker_id=marker_name)
        elif event_type == "session.error":
            logger.debug("chirp.session_error.received", data=data)
        else:
            await self._send_session_error(
                ws,
                "INVALID_MESSAGE",
                f"Unexpected CHIRP event type: {event_type!r}.",
            )

        return ContinueConversationAction()
