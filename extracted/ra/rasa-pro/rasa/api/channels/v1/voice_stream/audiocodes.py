from __future__ import annotations

import base64
import hmac
import json
import re
from typing import Any, Dict, Mapping, Optional, Text

import structlog
from sanic import (  # type: ignore[attr-defined]
    Blueprint,
    HTTPResponse,
    Request,
    Websocket,
    response,
)

from rasa.api.channels._credentials import CredentialsConnectMixin, peer_class
from rasa.api.channels._runtime import RuntimeAgent
from rasa.api.channels.v1.transfer import TransferError
from rasa.api.channels.v1.voice_ready.audiocodes import map_call_params
from rasa.api.channels.v1.voice_stream.voice_channel.input_channel import (
    VoiceInputChannel,
)
from rasa.api.channels.v1.voice_stream.voice_channel.output_channel import (
    VoiceOutputChannel,
)
from rasa.api.channels.v1.voice_stream.voice_channel.types import (
    BotPlaybackStoppedAction,
    ContinueConversationAction,
    DTMFInputAction,
    EndConversationAction,
    MarkerInput,
    NewAudioAction,
    VoiceChannelAction,
)
from rasa.api.voice.tts.v1.base.engine import TTSEngine
from rasa.core.channels.voice_ready.utils import CallParameters
from rasa.core.channels.voice_stream.audio_bytes import L16_24KHZ, RasaAudioBytes
from rasa.core.channels.voice_stream.call_state import (
    call_state,
)
from rasa.core.channels.voice_stream.util import repack_voice_credentials
from rasa.core.voice.event_composition.events.input_events import (
    BotPlaybackStartedInputEvent,
)
from rasa.shared.utils.common import mark_as_beta_feature

logger = structlog.get_logger(__name__)
PREFERRED_AUDIO_FORMAT = "raw/lpcm16_24"
RASA_AUDIO_FORMAT = L16_24KHZ
AUDIOCODES_SPEECH_STARTED = "userStream.speech.started"
AUDIOCODES_SPEECH_STOPPED = "userStream.speech.stopped"

"""
This module implements a Voice Channel for Audiocodes Bot API, Websocket Mode.
Documentation: https://techdocs.audiocodes.com/livehub/#Bot-API/ac-bot-api-mode-websocket.htm?Highlight=session.initiate
"""


class AudiocodesVoiceOutputChannel(VoiceOutputChannel):
    @classmethod
    def name(cls) -> str:
        return "audiocodes_stream"

    @property
    def supports_transfer(self) -> bool:
        """AudioCodes accepts transfer activities over the call websocket."""
        return True

    def validate_transfer(
        self, target: str | None, context: Mapping[str, Any] | None
    ) -> None:
        """Validate the destination and SIP headers for an AudioCodes transfer."""
        super().validate_transfer(target, context)
        if target is not None and (
            not isinstance(target, str)
            or re.fullmatch(r"(?:tel|sips?):[^\s\x00-\x1f\x7f]+", target, re.I) is None
        ):
            raise TransferError("The target must be a tel or SIP URI without spaces.")
        if context is None:
            return
        if not isinstance(context, Mapping) or len(context) > 100:
            raise TransferError(
                "Transfer context must contain at most 100 SIP headers."
            )
        size = 0
        for name, value in context.items():
            if (
                not isinstance(name, str)
                or re.fullmatch(r"[A-Za-z0-9.!%*+_`'~-]+", name) is None
                or not isinstance(value, str)
                or any(ord(char) < 32 or ord(char) == 127 for char in value)
            ):
                raise TransferError("Transfer context contains an invalid SIP header.")
            size += len(name) + len(value)
        if size > 12000:
            raise TransferError("Transfer context exceeds the SIP header size limit.")

    async def transfer(
        self,
        recipient_id: str,
        *,
        target: str | None = None,
        context: Mapping[str, Any] | None = None,
    ) -> None:
        """Send an AudioCodes transfer activity."""
        self.validate_transfer(target, context)
        params: Dict[str, Any] = {}
        if target is not None:
            params["transferTarget"] = target
        if context:
            params["transferSipHeaders"] = [
                {"name": name, "value": value} for name, value in context.items()
            ]
        activity: Dict[str, Any] = {"type": "event", "name": "transfer"}
        if params:
            activity["activityParams"] = params
        background_audio = self.background_audio
        if background_audio is not None:
            await background_audio.stop()
        try:
            await self.voice_websocket.send(
                json.dumps({"type": "activities", "activities": [activity]})
            )
        except Exception:
            if background_audio is not None:
                background_audio.start(
                    lambda chunk: self.send_background_audio_bytes(recipient_id, chunk)
                )
            raise

    def rasa_audio_bytes_to_channel_bytes(
        self, rasa_audio_bytes: RasaAudioBytes
    ) -> bytes:
        return base64.b64encode(rasa_audio_bytes.data)

    def channel_bytes_to_message(self, recipient_id: str, channel_bytes: bytes) -> str:
        media_message = json.dumps(
            {
                "type": "playStream.chunk",
                "streamId": self._get_stream_id(),
                "audioChunk": channel_bytes.decode("utf-8"),
            }
        )
        return media_message

    async def send_start_marker(self, marker_input: MarkerInput) -> None:
        """Send playStream.start before first audio chunk."""
        self._increment_stream_id()
        stream_id = self._get_stream_id()
        media_message = json.dumps(
            {
                "type": "playStream.start",
                "streamId": stream_id,
                "mediaFormat": PREFERRED_AUDIO_FORMAT,
            }
        )
        logger.debug("Sending start marker", stream_id=stream_id)
        await self.voice_websocket.send(media_message)

        # This should be set when the bot actually starts speaking
        # however, Audiocodes does not have an event to indicate that.
        # This is an approximation, as the bot will be sent the audio chunks next
        # which are played to the user immediately.
        if self.input_queue is not None:
            await self.input_queue.put(BotPlaybackStartedInputEvent())

    async def send_end_marker(self, marker_input: MarkerInput) -> None:
        """Send playStream.stop after last audio chunk."""
        media_message = json.dumps(
            {
                "type": "playStream.stop",
                "streamId": self._get_stream_id(),
            }
        )
        logger.debug("Sending end marker", stream_id=self._get_stream_id())
        await self.voice_websocket.send(media_message)

    def _ensure_stream_id(self) -> None:
        """Audiocodes requires a stream ID with playStream messages."""
        if "stream_id" not in call_state.channel_data:
            call_state.channel_data["stream_id"] = 0

    def _increment_stream_id(self) -> None:
        self._ensure_stream_id()
        call_state.channel_data["stream_id"] += 1

    def _get_stream_id(self) -> str:
        self._ensure_stream_id()
        return str(call_state.channel_data["stream_id"])


class AudiocodesVoiceInputChannel(CredentialsConnectMixin, VoiceInputChannel):
    @classmethod
    def name(cls) -> str:
        return "audiocodes_stream"

    def __init__(
        self,
        server_url: str | None = None,
        asr_config: Dict | None = None,
        tts_config: Dict | None = None,
        token: Optional[Text] = None,
        **voice_config: Any,
    ):
        mark_as_beta_feature("Audiocodes (audiocodes_stream) Channel")
        super().__init__(
            server_url=server_url,
            asr_config=asr_config,
            tts_config=tts_config,
            **voice_config,
        )
        self.audio_format = RASA_AUDIO_FORMAT
        self.token = token

    @classmethod
    def from_credentials(
        cls,
        credentials: Optional[Dict[str, Any]],
    ) -> AudiocodesVoiceInputChannel:
        cls.validate_basic_credentials(credentials)
        new_creds = repack_voice_credentials(credentials)
        return cls(**new_creds)

    def channel_bytes_to_rasa_audio_bytes(self, input_bytes: bytes) -> RasaAudioBytes:
        return RasaAudioBytes(base64.b64decode(input_bytes), format=self.audio_format)

    async def collect_call_parameters(
        self,
        channel_websocket: Websocket,
        request: Optional[Any] = None,
    ) -> Optional[CallParameters]:
        async for message in channel_websocket:
            data = json.loads(message)
            message_type = data.get("type")
            if message_type == "session.initiate":
                # contains info about mediaformats
                logger.info(
                    "audiocodes_stream.collect_call_parameters.session.initiate",
                    data=data,
                )
                await self._send_accepted(channel_websocket, data)
            elif message_type == "activities":
                for activity in data.get("activities") or []:
                    if not isinstance(activity, dict):
                        logger.warning(
                            "audiocodes_stream.collect_call_parameters.invalid_activity",
                            activity_type=type(activity).__name__,
                        )
                        continue
                    logger.debug(
                        "audiocodes_stream.collect_call_parameters.activity",
                        data=activity,
                    )
                    if activity.get("name") == "start":
                        parameters = activity.get("parameters")
                        if parameters is None:
                            logger.warning(
                                "audiocodes_stream.collect_call_parameters.missing_parameters",
                                activity_name=activity.get("name"),
                            )
                            continue
                        return map_call_params(parameters)
            elif message_type == "connection.validate":
                # not part of call flow; only sent when integration is created
                logger.info(
                    "audiocodes_stream.collect_call_parameters.connection.validate",
                    event_info="received request to validate integration",
                )
                await self._send_validated(channel_websocket, data)
            else:
                logger.warning("audiocodes_stream.unknown_message", data=data)
        return None

    async def map_input_message(
        self,
        message: Any,
        ws: Websocket,
    ) -> VoiceChannelAction:
        data = json.loads(message)
        message_type = data.get("type")
        if message_type == "activities":
            for activity in data.get("activities") or []:
                if not isinstance(activity, dict):
                    logger.warning(
                        "audiocodes_stream.map_input_message.invalid_activity",
                    )
                    continue
                activity_name = activity.get("name")
                if activity_name == "start":
                    # handled in collect_call_parameters
                    pass
                elif activity_name == "DTMF":
                    digit = activity.get("value")
                    if digit is None:
                        logger.warning(
                            "audiocodes_stream.map_input_message.missing_dtmf_value",
                        )
                        continue
                    return DTMFInputAction(digit=digit)
                elif activity_name == "playFinished":
                    logger.debug("audiocodes_stream.playFinished", data=activity)
                    if call_state.hangup_requested:
                        logger.info("audiocodes_stream.hangup")
                        await self._send_hangup(ws, data)
                        # the conversation should continue until
                        # we receive a end message from audiocodes
                    return BotPlaybackStoppedAction()
                else:
                    logger.warning(
                        "audiocodes_stream.unknown_activity",
                        activity_name=activity_name,
                    )
        elif message_type == "userStream.start":
            logger.debug("audiocodes_stream.userStream.start", data=data)
            await self._send_recognition_started(ws, data)
        elif message_type == "userStream.chunk":
            audio_chunk = data.get("audioChunk")
            if audio_chunk is None:
                logger.warning(
                    "audiocodes_stream.map_input_message.missing_audio_chunk",
                )
                return ContinueConversationAction()
            audio_bytes = self.channel_bytes_to_rasa_audio_bytes(audio_chunk)
            return NewAudioAction(audio_bytes)
        elif message_type == "userStream.stop":
            logger.debug("audiocodes_stream.stop_recognition", data=data)
            await self._send_recognition_ended(ws, data)
        elif message_type == "session.resume":
            logger.debug("audiocodes_stream.resume", data=data)
            await self._send_accepted(ws, data)
        elif message_type == "session.end":
            logger.debug("audiocodes_stream.end", data=data)
            return EndConversationAction()
        else:
            logger.warning(
                "audiocodes_stream.map_input_message.unknown_message", data=data
            )

        return ContinueConversationAction()

    async def interrupt_playback(
        self, ws: Websocket, call_parameters: CallParameters
    ) -> None:
        """Trigger AudioCodes barge-in for the currently playing prompt.

        AudioCodes does not expose a generic buffer-clear command in WebSocket mode.
        Instead, VAIC uses bot-sent user speech events as the barge-in signal.
        """
        for event_type in (AUDIOCODES_SPEECH_STARTED, AUDIOCODES_SPEECH_STOPPED):
            await ws.send(json.dumps({"type": event_type}))

    def create_output_channel(
        self, voice_websocket: Websocket, tts_engine: Optional[TTSEngine]
    ) -> VoiceOutputChannel:
        return peer_class(self, AudiocodesVoiceOutputChannel)(
            voice_websocket=voice_websocket,
            tts_engine=tts_engine,
            tts_cache=self.tts_cache,
            audio_format=self.audio_format,
        )

    def conversation_blueprint(self, agent: RuntimeAgent) -> Blueprint:
        """Defines a Sanic blueprint."""
        blueprint = Blueprint("audiocodes_stream", __name__)

        @blueprint.route("/", methods=["GET"])
        async def health(_: Request) -> HTTPResponse:
            return response.json({"status": "ok"})

        @blueprint.websocket("/websocket")  # type: ignore
        async def receive(request: Request, ws: Websocket) -> None:
            if not self._is_token_valid(request.token):
                logger.error(
                    "audiocodes_stream.invalid_token",
                    invalid_token=request.token,
                )
                await ws.close(code=1008, reason="Invalid token")
                return

            logger.info(
                "audiocodes_stream.receive", event_info="Started websocket connection"
            )
            try:
                await self.run_audio_streaming(agent, ws)
            except Exception as e:
                logger.exception(
                    "audiocodes_stream.receive",
                    message="Error during audio streaming",
                    error=e,
                )
                await ws.close(code=1011, reason="Error during audio streaming")
                raise

        return blueprint

    async def _send_accepted(self, ws: Websocket, data: Dict[Text, Any]) -> None:
        supported_formats = data.get("supportedMediaFormats", [])
        preferred_format = PREFERRED_AUDIO_FORMAT

        if preferred_format not in supported_formats:
            logger.warning(
                "audiocodes_stream.format_not_supported",
                supported_formats=supported_formats,
                preferred_format=preferred_format,
            )
            raise

        payload = {
            "type": "session.accepted",
            "mediaFormat": PREFERRED_AUDIO_FORMAT,
        }
        await ws.send(json.dumps(payload))

    async def _send_recognition_started(
        self, ws: Websocket, data: Dict[Text, Any]
    ) -> None:
        payload = {"type": "userStream.started"}
        await ws.send(json.dumps(payload))

    async def _send_recognition_ended(
        self, ws: Websocket, data: Dict[Text, Any]
    ) -> None:
        payload = {"type": "userStream.stopped"}
        await ws.send(json.dumps(payload))

    def _send_hypothesis(self, ws: Websocket, data: Dict[Text, Any]) -> None:
        """TODO: Hypothesis message for partial recognition results.

        Using this message is recommended, as VAIC relies on it for barge-in.
        """
        pass

    def _send_recognition(self, ws: Websocket, data: Dict[Text, Any]) -> None:
        """TODO: Recognition message sent by the bot to provide the final result.

        Using this message is recommended mainly for logging purposes.
        """
        pass

    async def _send_hangup(self, ws: Websocket, data: Dict[Text, Any]) -> None:
        payload = {
            "conversationId": data["conversationId"],
            "type": "activities",
            "activities": [{"type": "event", "name": "hangup"}],
        }
        await ws.send(json.dumps(payload))

    async def _send_validated(self, ws: Websocket, data: Dict[Text, Any]) -> None:
        payload = {
            "type": "connection.validated",
            "success": True,
        }
        await ws.send(json.dumps(payload))

    def _is_token_valid(self, token: Optional[Text]) -> bool:
        # If no token is set, always return True
        if not self.token:
            return True

        # Token is required, but not provided
        if not token:
            return False

        return hmac.compare_digest(str(self.token), str(token))
