from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define

if TYPE_CHECKING:
    from ..models.email_marketing_sender_request import EmailMarketingSenderRequest
    from ..models.email_marketing_sms_prices_item import EmailMarketingSmsPricesItem
    from ..models.email_marketing_sms_whatsapp_signup_type_0 import EmailMarketingSmsWhatsappSignupType0
    from ..models.email_marketing_whatsapp_health import EmailMarketingWhatsappHealth


T = TypeVar("T", bound="EmailMarketingSms")


@_attrs_define
class EmailMarketingSms:
    """
    Attributes:
        whatsapp_open (bool): WhatsApp sending is open to this organisation (line, account and switch).
        whatsapp_paused (bool): WhatsApp sending is paused for this organisation (its own spike pause).
        sender_request_countries (list[str]):
        sender_requests (list[EmailMarketingSenderRequest]):
        open_ (bool):
        paused (bool):
        credit_balance_usd_micros (int): The Zinn® credit a text can spend now (bought credit; plan-included AI credit
            is excluded), the same number the send is gated on and the US registration shows.
        max_characters (int):
        prices (list[EmailMarketingSmsPricesItem]):
        sender_id (str):
        sender_id_countries (list[str]):
        whatsapp_connected (bool):
        whatsapp_display_phone (str):
        whatsapp_health (EmailMarketingWhatsappHealth): Whether Meta lets the organisation's OWN WhatsApp Business
            Account send (docs/1052 §3.5j), as last read (`checked_at`). `blocked`: Meta refuses its messages and our sends
            are refused with `whatsapp_cannot_send` until every blocking reason is fixed. `limited`: sends go out, capped.
            `unknown`: Meta could not be read yet (not blocked by us). `not_connected`: no account. Each reason says where
            it is fixed: `meta` = a Meta Business page (open in a new tab), `app` = a dashboard path.
        whatsapp_signup (EmailMarketingSmsWhatsappSignupType0 | None): Embedded Signup's app and configuration ids; null
            when not offered yet.
    """

    whatsapp_open: bool
    whatsapp_paused: bool
    sender_request_countries: list[str]
    sender_requests: list[EmailMarketingSenderRequest]
    open_: bool
    paused: bool
    credit_balance_usd_micros: int
    max_characters: int
    prices: list[EmailMarketingSmsPricesItem]
    sender_id: str
    sender_id_countries: list[str]
    whatsapp_connected: bool
    whatsapp_display_phone: str
    whatsapp_health: EmailMarketingWhatsappHealth
    whatsapp_signup: EmailMarketingSmsWhatsappSignupType0 | None

    def to_dict(self) -> dict[str, Any]:
        from ..models.email_marketing_sms_whatsapp_signup_type_0 import EmailMarketingSmsWhatsappSignupType0  # noqa: PLC0415

        whatsapp_open = self.whatsapp_open

        whatsapp_paused = self.whatsapp_paused

        sender_request_countries = self.sender_request_countries

        sender_requests = []
        for sender_requests_item_data in self.sender_requests:
            sender_requests_item = sender_requests_item_data.to_dict()
            sender_requests.append(sender_requests_item)

        open_ = self.open_

        paused = self.paused

        credit_balance_usd_micros = self.credit_balance_usd_micros

        max_characters = self.max_characters

        prices = []
        for prices_item_data in self.prices:
            prices_item = prices_item_data.to_dict()
            prices.append(prices_item)

        sender_id = self.sender_id

        sender_id_countries = self.sender_id_countries

        whatsapp_connected = self.whatsapp_connected

        whatsapp_display_phone = self.whatsapp_display_phone

        whatsapp_health = self.whatsapp_health.to_dict()

        whatsapp_signup: dict[str, Any] | None
        if isinstance(self.whatsapp_signup, EmailMarketingSmsWhatsappSignupType0):
            whatsapp_signup = self.whatsapp_signup.to_dict()
        else:
            whatsapp_signup = self.whatsapp_signup

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "whatsapp_open": whatsapp_open,
                "whatsapp_paused": whatsapp_paused,
                "sender_request_countries": sender_request_countries,
                "sender_requests": sender_requests,
                "open": open_,
                "paused": paused,
                "credit_balance_usd_micros": credit_balance_usd_micros,
                "max_characters": max_characters,
                "prices": prices,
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
        from ..models.email_marketing_sender_request import EmailMarketingSenderRequest  # noqa: PLC0415
        from ..models.email_marketing_sms_prices_item import EmailMarketingSmsPricesItem  # noqa: PLC0415
        from ..models.email_marketing_sms_whatsapp_signup_type_0 import EmailMarketingSmsWhatsappSignupType0  # noqa: PLC0415
        from ..models.email_marketing_whatsapp_health import EmailMarketingWhatsappHealth  # noqa: PLC0415

        d = dict(src_dict)
        whatsapp_open = d.pop("whatsapp_open")

        whatsapp_paused = d.pop("whatsapp_paused")

        sender_request_countries = cast(list[str], d.pop("sender_request_countries"))

        sender_requests = []
        _sender_requests = d.pop("sender_requests")
        for sender_requests_item_data in _sender_requests:
            sender_requests_item = EmailMarketingSenderRequest.from_dict(sender_requests_item_data)

            sender_requests.append(sender_requests_item)

        open_ = d.pop("open")

        paused = d.pop("paused")

        credit_balance_usd_micros = d.pop("credit_balance_usd_micros")

        max_characters = d.pop("max_characters")

        prices = []
        _prices = d.pop("prices")
        for prices_item_data in _prices:
            prices_item = EmailMarketingSmsPricesItem.from_dict(prices_item_data)

            prices.append(prices_item)

        sender_id = d.pop("sender_id")

        sender_id_countries = cast(list[str], d.pop("sender_id_countries"))

        whatsapp_connected = d.pop("whatsapp_connected")

        whatsapp_display_phone = d.pop("whatsapp_display_phone")

        whatsapp_health = EmailMarketingWhatsappHealth.from_dict(d.pop("whatsapp_health"))

        def _parse_whatsapp_signup(data: object) -> EmailMarketingSmsWhatsappSignupType0 | None:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                whatsapp_signup_type_0 = EmailMarketingSmsWhatsappSignupType0.from_dict(data)

                return whatsapp_signup_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(EmailMarketingSmsWhatsappSignupType0 | None, data)

        whatsapp_signup = _parse_whatsapp_signup(d.pop("whatsapp_signup"))

        email_marketing_sms = cls(
            whatsapp_open=whatsapp_open,
            whatsapp_paused=whatsapp_paused,
            sender_request_countries=sender_request_countries,
            sender_requests=sender_requests,
            open_=open_,
            paused=paused,
            credit_balance_usd_micros=credit_balance_usd_micros,
            max_characters=max_characters,
            prices=prices,
            sender_id=sender_id,
            sender_id_countries=sender_id_countries,
            whatsapp_connected=whatsapp_connected,
            whatsapp_display_phone=whatsapp_display_phone,
            whatsapp_health=whatsapp_health,
            whatsapp_signup=whatsapp_signup,
        )

        return email_marketing_sms
