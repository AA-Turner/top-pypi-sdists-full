from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define

if TYPE_CHECKING:
    from ..models.email_marketing_own_senders_whatsapp_signup_type_0 import EmailMarketingOwnSendersWhatsappSignupType0
    from ..models.email_marketing_sender_request import EmailMarketingSenderRequest
    from ..models.email_marketing_whatsapp_health import EmailMarketingWhatsappHealth


T = TypeVar("T", bound="EmailMarketingOwnSenders")


@_attrs_define
class EmailMarketingOwnSenders:
    """The organisation's OWN sending identities (owner ruling 2026-11-08): SMS and WhatsApp go out under the customer's
    name and WhatsApp Business Account, never Zinn®'s.

        Attributes:
            sender_request_countries (list[str]): Countries that open once this organisation's own sender name is registered
                there (`POST /v1/email-marketing/sms/sender-requests`). Approvals can take a few days.
            sender_requests (list[EmailMarketingSenderRequest]): The latest request per country.
            sender_id (str): The alphanumeric SMS sender ID ("" when not set).
            sender_id_countries (list[str]): Countries where `sender_id` is used. Others need a registered number.
            whatsapp_connected (bool): The organisation's own WhatsApp Business Account is connected.
            whatsapp_display_phone (str):
            whatsapp_health (EmailMarketingWhatsappHealth): Whether Meta lets the organisation's OWN WhatsApp Business
                Account send (docs/1052 §3.5j), as last read (`checked_at`). `blocked`: Meta refuses its messages and our sends
                are refused with `whatsapp_cannot_send` until every blocking reason is fixed. `limited`: sends go out, capped.
                `unknown`: Meta could not be read yet (not blocked by us). `not_connected`: no account. Each reason says where
                it is fixed: `meta` = a Meta Business page (open in a new tab), `app` = a dashboard path.
            whatsapp_signup (EmailMarketingOwnSendersWhatsappSignupType0 | None): What the browser needs to open Meta's
                Embedded Signup window (our app id and its signup configuration id); null when WhatsApp signup is not offered
                yet.
    """

    sender_request_countries: list[str]
    sender_requests: list[EmailMarketingSenderRequest]
    sender_id: str
    sender_id_countries: list[str]
    whatsapp_connected: bool
    whatsapp_display_phone: str
    whatsapp_health: EmailMarketingWhatsappHealth
    whatsapp_signup: EmailMarketingOwnSendersWhatsappSignupType0 | None

    def to_dict(self) -> dict[str, Any]:
        from ..models.email_marketing_own_senders_whatsapp_signup_type_0 import (
            EmailMarketingOwnSendersWhatsappSignupType0,  # noqa: PLC0415
        )

        sender_request_countries = self.sender_request_countries

        sender_requests = []
        for sender_requests_item_data in self.sender_requests:
            sender_requests_item = sender_requests_item_data.to_dict()
            sender_requests.append(sender_requests_item)

        sender_id = self.sender_id

        sender_id_countries = self.sender_id_countries

        whatsapp_connected = self.whatsapp_connected

        whatsapp_display_phone = self.whatsapp_display_phone

        whatsapp_health = self.whatsapp_health.to_dict()

        whatsapp_signup: dict[str, Any] | None
        if isinstance(self.whatsapp_signup, EmailMarketingOwnSendersWhatsappSignupType0):
            whatsapp_signup = self.whatsapp_signup.to_dict()
        else:
            whatsapp_signup = self.whatsapp_signup

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "sender_request_countries": sender_request_countries,
                "sender_requests": sender_requests,
                "sender_id": sender_id,
                "sender_id_countries": sender_id_countries,
                "whatsapp_connected": whatsapp_connected,
                "whatsapp_display_phone": whatsapp_display_phone,
                "whatsapp_health": whatsapp_health,
                "whatsapp_signup": whatsapp_signup,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.email_marketing_own_senders_whatsapp_signup_type_0 import (
            EmailMarketingOwnSendersWhatsappSignupType0,  # noqa: PLC0415
        )
        from ..models.email_marketing_sender_request import EmailMarketingSenderRequest  # noqa: PLC0415
        from ..models.email_marketing_whatsapp_health import EmailMarketingWhatsappHealth  # noqa: PLC0415

        d = dict(src_dict)
        sender_request_countries = cast(list[str], d.pop("sender_request_countries"))

        sender_requests = []
        _sender_requests = d.pop("sender_requests")
        for sender_requests_item_data in _sender_requests:
            sender_requests_item = EmailMarketingSenderRequest.from_dict(sender_requests_item_data)

            sender_requests.append(sender_requests_item)

        sender_id = d.pop("sender_id")

        sender_id_countries = cast(list[str], d.pop("sender_id_countries"))

        whatsapp_connected = d.pop("whatsapp_connected")

        whatsapp_display_phone = d.pop("whatsapp_display_phone")

        whatsapp_health = EmailMarketingWhatsappHealth.from_dict(d.pop("whatsapp_health"))

        def _parse_whatsapp_signup(data: object) -> EmailMarketingOwnSendersWhatsappSignupType0 | None:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                whatsapp_signup_type_0 = EmailMarketingOwnSendersWhatsappSignupType0.from_dict(data)

                return whatsapp_signup_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(EmailMarketingOwnSendersWhatsappSignupType0 | None, data)

        whatsapp_signup = _parse_whatsapp_signup(d.pop("whatsapp_signup"))

        email_marketing_own_senders = cls(
            sender_request_countries=sender_request_countries,
            sender_requests=sender_requests,
            sender_id=sender_id,
            sender_id_countries=sender_id_countries,
            whatsapp_connected=whatsapp_connected,
            whatsapp_display_phone=whatsapp_display_phone,
            whatsapp_health=whatsapp_health,
            whatsapp_signup=whatsapp_signup,
        )

        return email_marketing_own_senders
