from __future__ import annotations

import copy
import hmac
import uuid
from dataclasses import asdict
from datetime import datetime, timezone
from typing import (
    Any,
    Awaitable,
    Callable,
    Dict,
    List,
    Optional,
    Text,
    Tuple,
)

import structlog
from jsonschema import ValidationError, validate
from sanic import Blueprint, response
from sanic.exceptions import SanicException
from sanic.request import Request
from sanic.response import HTTPResponse

from rasa.api.channels._credentials import CredentialsConnectMixin
from rasa.api.channels.v1.base import (
    InputChannel,
    OutputChannel,
)
from rasa.api.channels.v1.types import UserMessage
from rasa.core.channels.voice_ready.utils import (
    CallParameters,
    validate_voice_license_scope,
)
from rasa.shared.constants import INTENT_MESSAGE_PREFIX
from rasa.shared.core.constants import USER_INTENT_SESSION_START
from rasa.shared.exceptions import RasaException
from rasa.utils.io import remove_emojis

structlogger = structlog.get_logger()

CHANNEL_NAME = "audiocodes"
KEEP_ALIVE_SECONDS = 120
KEEP_ALIVE_EXPIRATION_FACTOR = 1.5
EVENT_START = "start"
EVENT_DTMF = "DTMF"
ACTIVITY_MESSAGE = "message"
ACTIVITY_EVENT = "event"
INFO_UNKNOWN = "unknown"
ACTIVITY_ID_KEY = "id"
CREDENTIALS_TOKEN_KEY = "token"
CREDENTIALS_USE_WEBSOCKET_KEY = "use_websocket"
CREDENTIALS_KEEP_ALIVE_KEY = "keep_alive"
CREDENTIALS_KEEP_ALIVE_EXPIRATION_FACTOR_KEY = "keep_alive_expiration_factor"


def map_call_params(parameters: Dict[Text, Any]) -> CallParameters:
    """Map the Audiocodes parameters to the CallParameters dataclass."""
    return CallParameters(
        call_id=parameters.get("vaigConversationId"),
        user_phone=parameters.get("caller"),
        bot_phone=parameters.get("callee"),
        user_name=parameters.get("callerDisplayName"),
        user_host=parameters.get("callerHost"),
        bot_host=parameters.get("calleeHost"),
    )


class HttpUnauthorized(SanicException):
    """**Status**: 401 Not Authorized."""

    status_code = 401
    quiet = True


class AudiocodesInput(CredentialsConnectMixin, InputChannel):
    """AudioCodes VoiceAI Connect input channel.

    The channel is stateless, so requests may be load-balanced across replicas
    as long as a shared tracker store and lock store are configured. Duplicate
    activities (AudioCodes retries an activity when the agent has not responded
    in time) are detected by the message processor via the ``message_id``.
    """

    @classmethod
    def name(cls) -> Text:
        return CHANNEL_NAME

    @classmethod
    def from_credentials(cls, credentials: Optional[Dict[Text, Any]]) -> InputChannel:
        if not credentials:
            cls.raise_missing_credentials_exception()
        if CREDENTIALS_USE_WEBSOCKET_KEY in credentials:
            raise RasaException(
                "The `use_websocket` option is no longer supported by the "
                "AudioCodes channel."
            )
        schema = {
            "type": "object",
            "required": ["token"],
            "properties": {
                "keep_alive": {"type": "number"},
                "keep_alive_expiration_factor": {
                    "type": "number",
                    "minimum": 1,
                },
                "token": {"type": "string"},
            },
        }

        try:
            validate(instance=credentials, schema=schema)
        except ValidationError as e:
            raise RasaException(f"Invalid credentials: {e.message}")

        return cls(
            credentials.get(CREDENTIALS_TOKEN_KEY, ""),
            credentials.get(CREDENTIALS_KEEP_ALIVE_KEY, KEEP_ALIVE_SECONDS),
            credentials.get(
                CREDENTIALS_KEEP_ALIVE_EXPIRATION_FACTOR_KEY,
                KEEP_ALIVE_EXPIRATION_FACTOR,
            ),
        )

    def __init__(
        self,
        token: Text | None = None,
        keep_alive: int | None = None,
        keep_alive_expiration_factor: float = KEEP_ALIVE_EXPIRATION_FACTOR,
    ) -> None:
        self.token = token
        if token is None:
            self.keep_alive = keep_alive
            self.keep_alive_expiration_factor = keep_alive_expiration_factor
            return

        validate_voice_license_scope()
        self.keep_alive = keep_alive
        self.keep_alive_expiration_factor = keep_alive_expiration_factor

    def handle_start_conversation(self, body: Dict[Text, Any]) -> Dict[Text, Any]:
        """Return the URLs AudioCodes should use for this conversation.

        Stateless and idempotent: repeated start requests for the same
        conversation (e.g. webhook retries) return the same URLs.
        """
        conversation_id = body.get("conversation")
        if not conversation_id:
            raise SanicException("Conversation id is required.", status_code=400)
        structlogger.debug(
            "audiocodes.handle_start_conversation", conversation=conversation_id
        )
        urls = {
            "activitiesURL": f"conversation/{conversation_id}/activities",
            "disconnectURL": f"conversation/{conversation_id}/disconnect",
            "refreshURL": f"conversation/{conversation_id}/keepalive",
            "expiresSeconds": self.keep_alive,
        }
        return urls

    @staticmethod
    def get_activity_metadata(activity: Dict[Text, Any]) -> Optional[Dict[Text, Any]]:
        """Get metadata from the activity.

        ONLY used for activities NOT for events (see _handle_event).
        """
        return activity.get("parameters")

    @staticmethod
    async def handle_activities(
        message: Dict[Text, Any],
        conversation_id: Text,
        input_channel_name: str,
        output_channel: OutputChannel,
        on_new_message: Callable[[UserMessage], Awaitable[Any]],
    ) -> None:
        """Handle activities sent by Audiocodes.

        The activity id is passed as the ``message_id`` so that the message
        processor can drop duplicate activities (AudioCodes retries activities
        when the agent has not responded in time).
        """
        structlogger.debug("audiocodes.handle.activities", conversation=conversation_id)
        if input_channel_name == "":
            structlogger.warning(
                "audiocodes.handle.activities.empty_input_channel_name",
                event_info=(
                    f"Audiocodes input channel name is empty "
                    f"for conversation {conversation_id}"
                ),
            )

        for activity in message["activities"]:
            text = None
            if activity["type"] == ACTIVITY_MESSAGE:
                text = activity["text"]
                metadata = AudiocodesInput.get_activity_metadata(activity)
            elif activity["type"] == ACTIVITY_EVENT:
                text, metadata = AudiocodesInput._handle_event(activity)
            else:
                structlogger.warning(
                    "audiocodes.handle.activities.unknown_activity_type",
                    activity_type=activity["type"],
                )
                continue

            if not text:
                continue
            user_msg = UserMessage(
                text=text,
                input_channel=input_channel_name,
                output_channel=output_channel,
                sender_id=conversation_id,
                message_id=activity[ACTIVITY_ID_KEY],
                metadata=metadata,
                is_voice=True,
            )
            try:
                await on_new_message(user_msg)
            except Exception as e:  # skipcq: PYL-W0703
                structlogger.exception(
                    "audiocodes.handle.activities.failure",
                    sender_id=conversation_id,
                    error=e,
                    exc_info=True,
                )

                await output_channel.send_custom_json(
                    conversation_id,
                    {
                        "type": "event",
                        "name": "hangup",
                        "text": "An error occurred while handling the last message.",
                    },
                )

    def blueprint(
        self, on_new_message: Callable[[UserMessage], Awaitable[Any]]
    ) -> Blueprint:
        ac_webhook = Blueprint("ac_webhook", __name__)

        @ac_webhook.route("/", methods=["GET"])
        async def health(request: Request) -> HTTPResponse:
            """Server health route."""
            return response.json({"status": "ok"})

        @ac_webhook.route("/webhook", methods=["GET", "POST"])
        async def receive(request: Request) -> HTTPResponse:
            """Triggered on new conversations.

            Example of payload: {"conversation": <conversation_id>, id, timestamp}.
            """
            self._check_token(request.token)
            if request.method == "GET":
                return response.json({"type": "ac-bot-api", "success": True})
            return response.json(self.handle_start_conversation(request.json))

        @ac_webhook.route(
            "/conversation/<conversation_id>/activities", methods=["POST"]
        )
        async def on_activities(
            request: Request, conversation_id: Text
        ) -> HTTPResponse:
            """Process activities sent by Audiocodes.

            Activities can be:
            - Messages
            - Notifications (e.g: status of success/failure of a transfer)
            - See official documentation for more examples:
            https://techdocs.audiocodes.com/voice-ai-connect/#VAIG_Combined/sending-activities.htm
            Example of payload:
            {"conversation": <conversation_id>, "activities": List[Activity]}.
            """
            structlogger.debug("audiocodes.on_activities", conversation=conversation_id)
            self._check_token(request.token)

            ac_output = AudiocodesOutput()
            await AudiocodesInput.handle_activities(
                request.json,
                conversation_id,
                input_channel_name=self.name(),
                output_channel=ac_output,
                on_new_message=on_new_message,
            )
            return response.json(
                {
                    "conversation": conversation_id,
                    "activities": ac_output.messages,
                }
            )

        @ac_webhook.route(
            "/conversation/<conversation_id>/disconnect", methods=["POST"]
        )
        async def disconnect(request: Request, conversation_id: Text) -> HTTPResponse:
            """Triggered when the call is disconnected.

            Example of payload: {"conversation": <conversation_id>,
            "reason": Optional[Text]}.
            """
            return await self._handle_disconnect(
                request, conversation_id, on_new_message
            )

        @ac_webhook.route("/conversation/<conversation_id>/keepalive", methods=["POST"])
        async def keepalive(request: Request, conversation_id: Text) -> HTTPResponse:
            """Triggered for keeping the connection alive.

            Invoked by VoiceAI Connect every `keep_alive`
            seconds to verify the status of the conversation
            Example of payload: # {"conversation": <conversation_id>}.
            """
            self._check_token(request.token)
            return response.json({})

        return ac_webhook

    def _check_token(self, token: Optional[Text]) -> None:
        if not token:
            structlogger.error("audiocodes.token_not_provided")
            raise HttpUnauthorized("Authentication token required.")

        if not hmac.compare_digest(str(token), str(self.token)):
            structlogger.error("audiocodes.invalid_token")
            raise HttpUnauthorized("Invalid authentication token.")

    @staticmethod
    def _handle_event(event: Dict[Text, Any]) -> Tuple[Text, Dict[Text, Any]]:
        """Handle events and return a tuple of text and metadata.

        Args:
            event: The event to handle.

        Returns:
            Tuple of text and metadata.
            text is either /session_start or /vaig_event_<event_name>
            metadata is a dictionary with the event parameters.
        """
        structlogger.debug("audiocodes.handle.event", event_payload=event)
        if "name" not in event:
            structlogger.warning(
                "audiocodes.handle.event.no_name_key", event_payload=event
            )
            return "", {}

        if event["name"] == EVENT_START:
            text = f"{INTENT_MESSAGE_PREFIX}{USER_INTENT_SESSION_START}"
            metadata = asdict(map_call_params(event.get("parameters", {})))
        elif event["name"] == EVENT_DTMF:
            text = f"{INTENT_MESSAGE_PREFIX}vaig_event_DTMF"
            metadata = {"value": event["value"]}
        else:
            # handle other events described by Audiocodes
            # https://techdocs.audiocodes.com/voice-ai-connect/#VAIG_Combined/inactivity-detection.htm?TocPath=Bot%2520integration%257CReceiving%2520notifications%257C_____3
            text = f"{INTENT_MESSAGE_PREFIX}vaig_event_{event['name']}"
            metadata = {**event.get("parameters", {})}
            if "value" in event:
                metadata["value"] = event["value"]

        return text, metadata

    async def _handle_disconnect(
        self,
        request: Request,
        conversation_id: Text,
        on_new_message: Callable[[UserMessage], Awaitable[Any]],
    ) -> HTTPResponse:
        """Triggered when the call is disconnected."""
        self._check_token(request.token)
        reason = {"reason": request.json.get("reason")}
        await on_new_message(
            UserMessage(
                text=f"{INTENT_MESSAGE_PREFIX}session_end",
                output_channel=None,
                input_channel=self.name(),
                sender_id=conversation_id,
                metadata=reason,
                is_voice=True,
            )
        )
        structlogger.debug(
            "audiocodes.disconnect",
            conversation=conversation_id,
            request=request.json,
        )
        return response.json({})


class AudiocodesOutput(OutputChannel):
    @classmethod
    def name(cls) -> Text:
        return CHANNEL_NAME

    def __init__(self) -> None:
        super().__init__()
        self.messages: List[Dict] = []

    async def add_message(self, message: Dict) -> None:
        """Add metadata and add message.

        Message is added to the list of
        activities to be sent to the VoiceAI Connect server.
        """
        structlogger.debug(
            "audiocodes.add.message",
            class_name=self.__class__.__name__,
            message=copy.deepcopy(message.get("text", "")),
        )
        message.update(
            {
                "timestamp": datetime.now(timezone.utc).isoformat("T")[:-3] + "Z",
                "id": str(uuid.uuid4()),
            }
        )
        await self.do_add_message(message)

    async def do_add_message(self, message: Dict) -> None:
        """Send a list of activities to the VoiceAI Connect server."""
        self.messages.append(message)

    async def send_text_message(
        self, recipient_id: Text, text: Text, **kwargs: Any
    ) -> None:
        """Send a text message."""
        text = remove_emojis(text)
        await self.add_message({"type": "message", "text": text})

    async def send_image_url(
        self, recipient_id: Text, image: Text, **kwargs: Any
    ) -> None:
        raise RasaException("Images are not supported by this channel")

    async def send_attachment(
        self, recipient_id: Text, attachment: Text, **kwargs: Any
    ) -> None:
        raise RasaException("Attachments are not supported by this channel")

    async def send_custom_json(
        self, recipient_id: Text, json_message: Dict[Text, Any], **kwargs: Any
    ) -> None:
        """Send an activity."""
        await self.add_message(json_message)

    async def hangup(self, recipient_id: Text, **kwargs: Any) -> None:
        """Indicate that the conversation should be ended."""
        await self.add_message({"type": "event", "name": "hangup"})

    async def send_text_with_buttons(
        self,
        recipient_id: str,
        text: str,
        buttons: List[Dict[str, Any]],
        **kwargs: Any,
    ) -> None:
        """Uses the concise button output format for voice channels."""
        await self.send_text_with_buttons_concise(recipient_id, text, buttons, **kwargs)
