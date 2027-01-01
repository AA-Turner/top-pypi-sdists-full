from __future__ import annotations

import json
import uuid
from typing import Any, Dict, Literal, Optional, Text

import structlog
from pydantic import BaseModel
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
    DTMFInputAction,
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
from rasa.core.channels.voice_stream.audio_bytes import L16_24KHZ, RasaAudioBytes
from rasa.core.channels.voice_stream.util import repack_voice_credentials

logger = structlog.get_logger()

"""
Jambonz Streams Integration.
The integration uses Jambonz verbs. It initially accepts accepts on a /webhook endpoint,
which responds with a "listen" verb to start the audio stream.

Docs: https://docs.jambonz.org/verbs/verbs/listen
"""

JAMBONZ_STREAMS_WEBSOCKET_PATH = "webhooks/jambonz_stream/websocket"


def map_call_params(data: Dict[Text, str]) -> CallParameters:
    """Map the Jambonz stream parameters to the CallParameters dataclass."""
    call_sid = data.get("callSid", "None")
    from_number = data.get("from", "Unknown")
    to_number = data.get("to")
    return CallParameters(
        call_id=call_sid,
        user_phone=from_number,
        bot_phone=to_number,
        stream_id=call_sid,
    )


class MarkerOutput(BaseModel):
    name: str


class MarkerMessage(BaseModel):
    type: Literal["mark"] = "mark"
    data: MarkerOutput


class JambonzStreamOutputChannel(VoiceOutputChannel):
    @classmethod
    def name(cls) -> str:
        return "jambonz_stream"

    async def send_audio_bytes(
        self, recipient_id: str, audio_bytes: RasaAudioBytes
    ) -> None:
        """Jambonz needs L16 24kHz."""
        if self.recording_session is not None:
            self.recording_session.record_bot_audio(audio_bytes)
        await self.voice_websocket.send(audio_bytes.data)

    def create_marker_message(self, marker_input: MarkerInput) -> MarkerMessageOutput:
        """Create a marker message to track audio stream position."""
        marker_output = MarkerOutput(name=uuid.uuid4().hex)

        message = MarkerMessage(data=marker_output)

        logger.debug(
            "jambonz_stream.create_marker_message",
            marker_message=marker_output.model_dump(),
            marker=message,
        )

        return MarkerMessageOutput(
            message_id=marker_output.name,
            message=message.model_dump_json(),
        )


class JambonzStreamInputChannel(CredentialsConnectMixin, VoiceInputChannel):
    @classmethod
    def name(cls) -> str:
        return "jambonz_stream"

    def __init__(
        self,
        server_url: str | None = None,
        asr_config: Dict | None = None,
        tts_config: Dict | None = None,
        username: Optional[Text] = None,
        password: Optional[Text] = None,
        **voice_config: Any,
    ) -> None:
        """Initialize the channel.

        Args:
            server_url: URL where the server is hosted.
            asr_config: ASR engine configuration.
            tts_config: TTS engine configuration.
            username: Optional username for basic auth.
            password: Optional password for basic auth.
            voice_config: Shared voice settings, including background audio,
                forwarded to the base channel so a new base setting does not
                need a change here.
        """
        super().__init__(
            server_url,
            asr_config,
            tts_config,
            **voice_config,
        )
        self.username = username
        self.password = password
        self.audio_format = L16_24KHZ

    @classmethod
    def from_credentials(
        cls, credentials: Optional[Dict[Text, Any]]
    ) -> JambonzStreamInputChannel:
        """Create a channel from credentials dictionary.

        Args:
            credentials: Dictionary containing the required credentials:
                - server_url: URL where the server is hosted
                - asr: ASR engine configuration
                - tts: TTS engine configuration
                - username: Optional username for basic auth
                - password: Optional password for basic auth

        Returns:
            JambonzStreamInputChannel instance
        """
        # Get common credentials from parent
        cls.validate_credentials(credentials)
        new_creds = repack_voice_credentials(credentials)
        return cls(**new_creds)

    @classmethod
    def validate_credentials(cls, credentials: Optional[Dict[Text, Any]]) -> None:
        cls.validate_basic_credentials(credentials)
        # Check optional basic auth credentials
        username = credentials.get("username")  # type: ignore[union-attr]
        password = credentials.get("password")  # type: ignore[union-attr]
        validate_username_password_credentials(username, password, "Jambonz Stream")

    def channel_bytes_to_rasa_audio_bytes(self, input_bytes: bytes) -> RasaAudioBytes:
        """Jambonz is sending L16 PCM 24kHz."""
        return RasaAudioBytes(input_bytes, format=self.audio_format)

    async def collect_call_parameters(
        self,
        channel_websocket: Websocket,
        request: Optional[Any] = None,
    ) -> Optional[CallParameters]:
        # Wait for initial metadata message
        message = await channel_websocket.recv()
        logger.debug("jambonz.collect_call_parameters", message=message)
        metadata = json.loads(message)
        return map_call_params(metadata)

    async def map_input_message(
        self, message: Any, ws: Websocket
    ) -> VoiceChannelAction:
        # Handle binary audio frames
        if isinstance(message, bytes):
            channel_bytes = message
            audio_bytes = self.channel_bytes_to_rasa_audio_bytes(channel_bytes)
            return NewAudioAction(audio_bytes)

        # Handle JSON messages
        data = json.loads(message)
        if data.get("event") == "dtmf":
            return DTMFInputAction(
                digit=data["dtmf"],
            )
        if data.get("type") == "mark":
            # Forward the client's marker echo to the playback tracking handler.
            marker_output = MarkerOutput.model_validate(data.get("data"))
            return PlaybackMarkerAckAction(marker_id=marker_output.name)
        else:
            logger.warning("jambonz.unexpected_message", message=data)

        return ContinueConversationAction()

    def create_output_channel(
        self, voice_websocket: Websocket, tts_engine: Optional[TTSEngine]
    ) -> VoiceOutputChannel:
        return peer_class(self, JambonzStreamOutputChannel)(
            voice_websocket=voice_websocket,
            tts_engine=tts_engine,
            tts_cache=self.tts_cache,
            audio_format=self.audio_format,
        )

    async def interrupt_playback(
        self, ws: Websocket, call_parameters: CallParameters
    ) -> None:
        """Interrupt the current playback of audio."""
        await ws.send(json.dumps({"type": "killAudio"}))

    def conversation_blueprint(self, agent: RuntimeAgent) -> Blueprint:
        blueprint = Blueprint("jambonz_stream", __name__)

        @blueprint.route("/", methods=["GET"])
        async def health(_: Request) -> HTTPResponse:
            return response.json({"status": "ok"})

        @blueprint.route("/call_status", methods=["POST"])
        @requires_basic_auth(self.username, self.password)
        async def call_status(request: Request) -> HTTPResponse:
            """Handle call status updates from Jambonz."""
            data = request.json
            logger.debug("jambonz.call_status.received", data=data)
            return response.json({"status": "ok"})

        @blueprint.route("/webhook", methods=["POST"])
        @requires_basic_auth(self.username, self.password)
        async def webhook(request: Request) -> HTTPResponse:
            """Handle incoming webhook requests from Jambonz."""
            data = request.json
            logger.debug("jambonz.webhook.received", data=data)
            listen: Dict[str, Any] = {
                "verb": "listen",
                "url": self._websocket_stream_url(),
                "sampleRate": self.audio_format.sample_rate,
                "passDtmf": True,
                "bidirectionalAudio": {
                    "enabled": True,
                    "streaming": True,
                    "sampleRate": self.audio_format.sample_rate,
                },
            }
            if self.username and self.password:
                listen["wsAuth"] = {
                    "username": self.username,
                    "password": self.password,
                }
            return response.json([listen])

        @blueprint.websocket("/websocket", subprotocols=["audio.jambonz.org"])  # type: ignore[misc]
        @requires_basic_auth(self.username, self.password)
        async def handle_message(request: Request, ws: Websocket) -> None:
            try:
                await self.run_audio_streaming(agent, ws)
            except Exception as e:
                logger.error("jambonz.handle_message.error", error=e)

        return blueprint

    def _websocket_stream_url(self) -> str:
        """Return the websocket stream URL."""
        # depending on the config value, the url might contain http as a
        # protocol or not - we'll make sure both work
        if self.server_url.startswith("http"):
            base_url = self.server_url.replace("http", "ws")
        else:
            base_url = f"wss://{self.server_url}"
        return f"{base_url}/{JAMBONZ_STREAMS_WEBSOCKET_PATH}"
