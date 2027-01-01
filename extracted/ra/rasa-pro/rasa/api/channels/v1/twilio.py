import logging
from http import HTTPStatus
from typing import TYPE_CHECKING, Any, Awaitable, Callable, Dict, Optional, Text

from sanic import Blueprint, response
from sanic.request import Request, RequestParameters
from sanic.response import HTTPResponse
from twilio.base.exceptions import TwilioRestException
from twilio.request_validator import RequestValidator
from twilio.rest import Client

from rasa.api.channels._credentials import CredentialsConnectMixin, peer_class
from rasa.api.channels.v1.base import (
    InputChannel,
    OutputChannel,
)
from rasa.api.channels.v1.twilio_utils import is_twilio_request_valid
from rasa.api.channels.v1.types import UserMessage

if TYPE_CHECKING:
    from twilio.rest.api.v2010.account.message import MessageInstance

logger = logging.getLogger(__name__)


class TwilioOutput(Client, OutputChannel):
    """Output channel for Twilio."""

    @classmethod
    def name(cls) -> Text:
        return "twilio"

    def __init__(
        self,
        account_sid: Optional[Text],
        auth_token: Optional[Text],
        twilio_number: Optional[Text],
    ) -> None:
        Client.__init__(self, account_sid, auth_token)
        self.twilio_number = twilio_number
        self.send_retry = 0
        self.max_retry = 5

    async def send_text_message(
        self, recipient_id: Text, text: Text, **kwargs: Any
    ) -> None:
        """Sends text message."""
        message_data = {"to": recipient_id, "from_": self.twilio_number}
        for message_part in text.strip().split("\n\n"):
            message_data.update({"body": message_part})
            await self._send_message(message_data)

    async def send_image_url(
        self, recipient_id: Text, image: Text, **kwargs: Any
    ) -> None:
        """Sends an image."""
        message_data = {
            "to": recipient_id,
            "from_": self.twilio_number,
            "media_url": [image],
        }
        await self._send_message(message_data)

    async def send_custom_json(
        self, recipient_id: Text, json_message: Dict[Text, Any], **kwargs: Any
    ) -> None:
        """Send custom json dict."""
        json_message.setdefault("to", recipient_id)
        if not json_message.get("media_url"):
            json_message.setdefault("body", "")
        if not json_message.get("messaging_service_sid"):
            json_message.setdefault("from_", self.twilio_number)

        await self._send_message(json_message)

    async def _send_message(self, message_data: Dict[Text, Any]) -> "MessageInstance":
        message = None
        try:
            while not message and self.send_retry < self.max_retry:
                message = self.messages.create(**message_data)
                self.send_retry += 1
        except TwilioRestException as e:
            logger.error("Something went wrong " + repr(e.msg))
        finally:
            self.send_retry = 0

        if not message and self.send_retry == self.max_retry:
            logger.error("Failed to send message. Max number of retires exceeded.")

        return message


class TwilioInput(CredentialsConnectMixin, InputChannel):
    """Twilio input channel."""

    @classmethod
    def name(cls) -> Text:
        return "twilio"

    @classmethod
    def from_credentials(cls, credentials: Optional[Dict[Text, Any]]) -> InputChannel:
        if not credentials:
            cls.raise_missing_credentials_exception()

        validate_signatures = credentials.get("validate_signatures", True)

        return cls(
            credentials.get("account_sid"),
            credentials.get("auth_token"),
            credentials.get("twilio_number"),
            webhook_url=credentials.get("webhook_url"),
            validate_signatures=validate_signatures,
        )

    def __init__(
        self,
        account_sid: Optional[Text] = None,
        auth_token: Optional[Text] = None,
        twilio_number: Optional[Text] = None,
        debug_mode: bool = True,
        webhook_url: Optional[Text] = None,
        validate_signatures: bool = True,
    ) -> None:
        self.account_sid = account_sid
        self.auth_token = auth_token
        self.twilio_number = twilio_number
        self.debug_mode = debug_mode
        self.webhook_url = webhook_url
        self.validate_signatures = validate_signatures
        self._request_validator = RequestValidator(auth_token) if auth_token else None

    def is_request_from_twilio_authentic(self, request: Request) -> bool:
        """Validate that the request was signed by Twilio.

        Args:
            request: Incoming webhook request.

        Returns:
            ``True`` if the ``X-Twilio-Signature`` header matches the payload.
        """
        if not self.validate_signatures:
            return True

        if not self._request_validator:
            logger.warning(
                "Twilio webhook signature validation is enabled but auth_token "
                "is not configured."
            )
            return False

        if is_twilio_request_valid(
            request, self._request_validator, request_url=self.webhook_url
        ):
            return True

        logger.warning(
            "Twilio webhook signature validation failed. If Rasa runs behind a "
            "TLS-terminating proxy, set `webhook_url` in credentials.yml to the "
            "public URL Twilio calls, or ensure the proxy sets X-Forwarded-Proto "
            "and X-Forwarded-Host to match that URL."
        )
        return False

    def blueprint(
        self, on_new_message: Callable[[UserMessage], Awaitable[Any]]
    ) -> Blueprint:
        twilio_webhook = Blueprint("twilio_webhook", __name__)

        @twilio_webhook.route("/", methods=["GET"])
        async def health(_: Request) -> HTTPResponse:
            return response.json({"status": "ok"})

        @twilio_webhook.route("/webhook", methods=["POST"])
        async def message(request: Request) -> HTTPResponse:
            if not self.is_request_from_twilio_authentic(request):
                return response.text("", status=HTTPStatus.FORBIDDEN)

            form = request.form or RequestParameters()
            sender = form.get("From", None)
            text = form.get("Body", None)
            out_channel = self.get_output_channel()

            if self._is_location_message(request):
                # Text is always None with a location message/media from Twilio whatsapp
                text = "/locationData{{'Latitude': {lat},'Longitude': {long}}}".format(
                    lat=form.get("Latitude"), long=form.get("Longitude")
                )

            if sender is not None and message is not None:
                metadata = self.get_metadata(request)
                try:
                    # @ signs get corrupted in SMSes by some carriers
                    text = text.replace("¡", "@")  # type: ignore[union-attr]
                    await on_new_message(
                        UserMessage(
                            text,
                            out_channel,
                            sender,
                            input_channel=self.name(),
                            metadata=metadata,
                        )
                    )
                except Exception as e:
                    logger.error(f"Exception when trying to handle message.{e}")
                    logger.debug(e, exc_info=True)
                    if self.debug_mode:
                        raise
                    pass
            else:
                logger.debug("Invalid message")

            return response.text("", status=204)

        return twilio_webhook

    def get_output_channel(self) -> OutputChannel:
        return peer_class(self, TwilioOutput)(
            self.account_sid, self.auth_token, self.twilio_number
        )

    @classmethod
    def _is_location_message(cls, request: Request) -> bool:
        """Check if the users message is a location."""
        form = request.form or RequestParameters()
        return bool(form.get("Latitude") and form.get("Longitude"))
