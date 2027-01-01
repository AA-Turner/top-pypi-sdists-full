from __future__ import annotations

import base64
import json
import uuid
from http import HTTPStatus
from typing import (
    Any,
    Dict,
    Literal,
    Optional,
    Text,
)

import structlog
from pydantic import AliasChoices, BaseModel, ConfigDict, Field
from sanic import (  # type: ignore[attr-defined]
    Blueprint,
    HTTPResponse,
    Request,
    Websocket,
    response,
)
from sanic.request import RequestParameters
from twilio.request_validator import RequestValidator

# Import twilio at module level to raise error if not installed
from twilio.twiml.voice_response import VoiceResponse

from rasa.api.channels._auth import (
    create_auth_requested_response_provider,
    requires_basic_auth,
)
from rasa.api.channels._credentials import CredentialsConnectMixin, peer_class
from rasa.api.channels._runtime import RuntimeAgent
from rasa.api.channels.v1.twilio_utils import is_twilio_request_valid
from rasa.api.channels.v1.voice_stream.voice_channel.input_channel import (
    VoiceInputChannel,
)
from rasa.api.channels.v1.voice_stream.voice_channel.output_channel import (
    VoiceOutputChannel,
)
from rasa.api.channels.v1.voice_stream.voice_channel.types import (
    ContinueConversationAction,
    DTMFInputAction,
    EndConversationAction,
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
from rasa.core.channels.voice_stream.audio_bytes import RasaAudioBytes
from rasa.core.channels.voice_stream.call_state import _call_state
from rasa.core.channels.voice_stream.util import repack_voice_credentials

logger = structlog.get_logger(__name__)


TWILIO_MEDIA_STREAMS_WEBHOOK_PATH = "webhooks/twilio_media_streams/webhook"
TWILIO_MEDIA_STREAMS_WEBSOCKET_PATH = "webhooks/twilio_media_streams/websocket"


CALL_SID_REQUEST_KEY = "CallSid"
FROM_NUMBER_REQUEST_KEY = "From"
TO_NUMBER_REQUEST_KEY = "To"
DIRECTION_REQUEST_KEY = "Direction"
SIP_HEADER_REQUEST_PREFIX = "SipHeader_"


def map_call_params(data: Dict[Text, Any]) -> CallParameters:
    """Map the twilio stream parameters to the CallParameters dataclass."""
    stream_sid = data["streamSid"]
    parameters = data["start"]["customParameters"]
    standard_parameter_names = {"call_id", "user_phone", "bot_phone", "direction"}
    extra = {
        name: value
        for name, value in parameters.items()
        if name not in standard_parameter_names
    }
    return CallParameters(
        call_id=parameters.get("call_id", ""),
        user_phone=parameters.get("user_phone", ""),
        bot_phone=parameters.get("bot_phone", ""),
        direction=parameters.get("direction"),
        stream_id=stream_sid,
        extra=extra or None,
    )


class MarkerOutput(BaseModel):
    name: str


class MarkerMessage(BaseModel):
    model_config = ConfigDict(
        extra="ignore",
    )

    event: Literal["mark"] = "mark"
    stream_sid: str = Field(
        validation_alias=AliasChoices("streamSid", "stream_sid"),
        serialization_alias="streamSid",
    )
    mark: MarkerOutput


class TwilioMediaStreamsOutputChannel(VoiceOutputChannel):
    @classmethod
    def name(cls) -> str:
        return "twilio_media_streams"

    def rasa_audio_bytes_to_channel_bytes(
        self, rasa_audio_bytes: RasaAudioBytes
    ) -> bytes:
        return base64.b64encode(rasa_audio_bytes.data)

    def create_marker_message(self, marker_input: MarkerInput) -> MarkerMessageOutput:
        mark_message = MarkerMessage(
            stream_sid=self._stream_sid_for_recipient(marker_input.recipient_id),
            mark=MarkerOutput(name=uuid.uuid4().hex),
        )
        mark_message_str = mark_message.model_dump_json(by_alias=True)
        return MarkerMessageOutput(
            message_id=mark_message.mark.name, message=mark_message_str
        )

    def channel_bytes_to_message(self, recipient_id: str, channel_bytes: bytes) -> str:
        media_message = json.dumps(
            {
                "event": "media",
                "streamSid": self._stream_sid_for_recipient(recipient_id),
                "media": {
                    "payload": channel_bytes.decode("utf-8"),
                },
            }
        )
        return media_message

    def _stream_sid_for_recipient(self, recipient_id: str) -> str:
        current_call_state = _call_state.get(None)
        if current_call_state is not None:
            transport_recipient_id = current_call_state.channel_data.get(
                "transport_recipient_id"
            )
            if transport_recipient_id is not None:
                return transport_recipient_id
        return recipient_id


class TwilioMediaStreamsInputChannel(CredentialsConnectMixin, VoiceInputChannel):
    def __init__(
        self,
        server_url: str | None = None,
        asr_config: Dict | None = None,
        tts_config: Dict | None = None,
        username: Optional[Text] = None,
        password: Optional[Text] = None,
        auth_token: Optional[Text] = None,
        validate_signatures: bool = True,
        webhook_url: Optional[Text] = None,
        **voice_config: Any,
    ) -> None:
        super().__init__(
            server_url=server_url,
            asr_config=asr_config,
            tts_config=tts_config,
            **voice_config,
        )
        self.username = username
        self.password = password
        self.auth_token = auth_token
        self.validate_signatures = validate_signatures
        self.webhook_url = webhook_url
        self._request_validator = RequestValidator(auth_token) if auth_token else None

    @classmethod
    def from_credentials(
        cls,
        credentials: Optional[Dict[str, Any]],
    ) -> VoiceInputChannel:
        cls.validate_credentials(credentials)
        new_creds = repack_voice_credentials(credentials)
        return cls(**new_creds)

    @classmethod
    def validate_credentials(
        cls,
        credentials: Optional[Dict[str, Any]],
    ) -> None:
        cls.validate_basic_credentials(credentials)
        username = credentials.get("username") if credentials else None
        password = credentials.get("password") if credentials else None
        validate_username_password_credentials(username, password, "TwilioMediaStreams")

    @classmethod
    def name(cls) -> str:
        return "twilio_media_streams"

    def get_sender_id(self, call_parameters: CallParameters) -> str:
        """Use the stream ID by default; subclasses may choose another sender ID."""
        return call_parameters.stream_id  # type: ignore[return-value]

    def build_turn_metadata(self, call_parameters: CallParameters) -> Dict[str, Any]:
        metadata = super().build_turn_metadata(call_parameters)
        extra = metadata.get("extra")
        if extra:
            metadata["extra"] = {
                name: value
                for name, value in extra.items()
                if not name.startswith(SIP_HEADER_REQUEST_PREFIX)
            } or None
        return metadata

    def channel_bytes_to_rasa_audio_bytes(self, input_bytes: bytes) -> RasaAudioBytes:
        return RasaAudioBytes(base64.b64decode(input_bytes), format=self.audio_format)

    async def collect_call_parameters(
        self,
        channel_websocket: Websocket,
        request: Optional[Any] = None,
    ) -> Optional[CallParameters]:
        async for message in channel_websocket:
            data = json.loads(message)
            if data["event"] == "start":
                # retrieve parameters set in the webhook - contains info about the
                # caller
                call_parameters = map_call_params(data)
                current_call_state = _call_state.get(None)
                if current_call_state is not None:
                    current_call_state.channel_data["transport_recipient_id"] = (
                        call_parameters.stream_id
                    )
                return call_parameters
        return None

    async def map_input_message(
        self,
        message: Any,
        ws: Websocket,
    ) -> VoiceChannelAction:
        data = json.loads(message)
        if data["event"] == "media":
            audio_bytes = self.channel_bytes_to_rasa_audio_bytes(
                data["media"]["payload"]
            )
            return NewAudioAction(audio_bytes)
        elif data["event"] == "stop":
            return EndConversationAction()
        elif data["event"] == "dtmf":
            return DTMFInputAction(digit=data["dtmf"]["digit"])
        elif data["event"] == "mark":
            # Forward the client's marker echo to the playback tracking handler.
            marker_message = MarkerMessage.model_validate(data)
            return PlaybackMarkerAckAction(marker_id=marker_message.mark.name)
        return ContinueConversationAction()

    def create_output_channel(
        self, voice_websocket: Websocket, tts_engine: Optional[TTSEngine]
    ) -> VoiceOutputChannel:
        return peer_class(self, TwilioMediaStreamsOutputChannel)(
            voice_websocket=voice_websocket,
            tts_engine=tts_engine,
            tts_cache=self.tts_cache,
            audio_format=self.audio_format,
        )

    async def interrupt_playback(
        self, ws: Websocket, call_parameters: CallParameters
    ) -> None:
        """Interrupt the current playback of audio."""
        await ws.send(
            json.dumps(
                {
                    "event": "clear",
                    "streamSid": call_parameters.stream_id,
                }
            )
        )

    def conversation_blueprint(self, agent: RuntimeAgent) -> Blueprint:
        """Defines a Sanic blueprint for the voice input channel."""
        blueprint = Blueprint("twilio_media_streams", __name__)

        @blueprint.middleware("request")  # type: ignore[misc]
        async def validate_websocket_request(
            request: Request,
        ) -> Optional[HTTPResponse]:
            if request.headers.get("upgrade", "").lower() != "websocket":
                return None

            if self._is_request_from_twilio_authentic(
                request, request_url=self._websocket_stream_url()
            ):
                return None

            return response.text("", status=HTTPStatus.FORBIDDEN)

        @blueprint.route("/", methods=["GET"])
        async def health(_: Request) -> HTTPResponse:
            return response.json({"status": "ok"})

        @blueprint.route("/webhook", methods=["POST"])
        @requires_basic_auth(
            username=self.username,
            password=self.password,
            auth_request_provider=create_auth_requested_response_provider(
                realm=TWILIO_MEDIA_STREAMS_WEBHOOK_PATH
            ),
        )
        async def receive(request: Request) -> HTTPResponse:
            if not self._is_request_from_twilio_authentic(request):
                return response.text("", status=HTTPStatus.FORBIDDEN)

            voice_response = self._build_twilio_response(request)

            logger.debug("twilio_media_streams.webhook.twilio_response")

            return response.text(str(voice_response), content_type="text/xml")

        @blueprint.websocket("/websocket")  # type: ignore
        async def handle_message(request: Request, ws: Websocket) -> None:
            logger.debug("twilio_media_streams.handle_message")
            await self.run_audio_streaming(agent, ws, request=request)

        return blueprint

    def _is_request_from_twilio_authentic(
        self, request: Request, request_url: Optional[Text] = None
    ) -> bool:
        """Validate a Twilio webhook or media stream handshake signature."""
        if not self.validate_signatures:
            return True

        if self._request_validator is None:
            logger.warning(
                "twilio_media_streams.request.signature_validation_not_configured"
            )
            return False

        if is_twilio_request_valid(
            request,
            self._request_validator,
            request_url=request_url or self.webhook_url,
        ):
            return True

        logger.warning("twilio_media_streams.request.signature_validation_failed")
        return False

    def _websocket_stream_url(self) -> str:
        """Returns the websocket stream URL."""
        # depending on the config value, the url might contain http as a
        # protocol or not - we'll make sure both work
        if self.server_url.startswith("http"):
            base_url = self.server_url.replace("http", "ws")
        else:
            base_url = f"wss://{self.server_url}"
        return f"{base_url}/{TWILIO_MEDIA_STREAMS_WEBSOCKET_PATH}"

    def _build_twilio_response(self, request: Request) -> VoiceResponse:
        from twilio.twiml.voice_response import Connect, VoiceResponse

        form = request.form or RequestParameters()
        voice_response = VoiceResponse()
        start = Connect()
        stream = start.stream(url=self._websocket_stream_url())
        # pass information about the call to the webhook - so we can
        # store it in the input channel
        stream.parameter(name="call_id", value=form.get(CALL_SID_REQUEST_KEY, None))
        stream.parameter(
            name="user_phone", value=form.get(FROM_NUMBER_REQUEST_KEY, None)
        )
        stream.parameter(name="bot_phone", value=form.get(TO_NUMBER_REQUEST_KEY, None))
        stream.parameter(name="direction", value=form.get(DIRECTION_REQUEST_KEY, None))
        for name, value in form.items():
            if name.startswith(SIP_HEADER_REQUEST_PREFIX):
                stream.parameter(name=name, value=value)
        voice_response.append(start)
        return voice_response
