from __future__ import annotations

from ...models.base import JsonValue
from ..base import ConnectorClient
from .generated_requests import (
    TwilioGetMessageRequest,
    TwilioListMessagesRequest,
    TwilioSendSmsRequest,
)
from .models import (
    TwilioGetMessageResponse,
    TwilioListMessagesResponse,
    TwilioSendSmsResponse,
)

#: Slug used in every gateway path for this connector.
_SLUG = "twilio"


class TwilioClient(ConnectorClient):
    """SDK client for the Twilio connector."""

    def __init__(
        self,
        gateway_url: str,
        *,
        account_sid: str,
        auth_token: str,
        from_number: str,
        access_token: str | None = None,
        timeout: float = 30.0,
    ) -> None:
        super().__init__(gateway_url, access_token=access_token, timeout=timeout)
        self._require_credentials("twilio", account_sid=account_sid, auth_token=auth_token, from_number=from_number)
        self._creds: dict[str, JsonValue] = {
            "account_sid": account_sid,
            "auth_token": auth_token,
            "from_number": from_number,
        }

    def send_sms(self, request: TwilioSendSmsRequest) -> TwilioSendSmsResponse:
        to = request.to
        body = request.body
        from_number = request.from_number
        messaging_service_sid = request.messaging_service_sid
        status_callback = request.status_callback
        media_url = request.media_url
        body = self._merge(
            self._creds,
            {
                "to": to,
                "body": body,
                "from_number": from_number,
                "messaging_service_sid": messaging_service_sid,
                "status_callback": status_callback,
                "media_url": media_url,
            },
        )
        raw = self._post_raw(self._make_path(_SLUG, "send-sms"), body)
        return TwilioSendSmsResponse.from_dict(raw)

    def get_message(self, request: TwilioGetMessageRequest) -> TwilioGetMessageResponse:
        message_sid = request.message_sid
        body = self._merge(self._creds, {"message_sid": message_sid})
        raw = self._post_raw(self._make_path(_SLUG, "get-message"), body)
        return TwilioGetMessageResponse.from_dict(raw)

    def list_messages(self, request: TwilioListMessagesRequest) -> TwilioListMessagesResponse:
        to = request.to
        from_ = request.from_
        date_sent = request.date_sent
        date_sent_before = request.date_sent_before
        date_sent_after = request.date_sent_after
        page_size = request.page_size
        body = self._merge(
            self._creds,
            {
                "to": to,
                "from_": from_,
                "date_sent": date_sent,
                "date_sent_before": date_sent_before,
                "date_sent_after": date_sent_after,
                "page_size": page_size,
            },
        )
        raw = self._post_raw(self._make_path(_SLUG, "list-messages"), body)
        return TwilioListMessagesResponse.from_dict(raw)
