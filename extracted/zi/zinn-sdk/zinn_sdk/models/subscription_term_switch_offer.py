from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.subscription_term_switch_offer_reason import SubscriptionTermSwitchOfferReason

if TYPE_CHECKING:
    from ..models.site_plan_quote import SitePlanQuote


T = TypeVar("T", bound="SubscriptionTermSwitchOffer")


@_attrs_define
class SubscriptionTermSwitchOffer:
    """Whether a live monthly subscription can switch to annual billing now, and the figures every "Pay yearly and save"
    prompt prints. Integer minor units (never a float).

        Attributes:
            available (bool):
            paypal_rejoin (bool): The subscription is billed by a PayPal agreement. The switch ends that agreement and opens
                a yearly one; the switch result carries `paypal_approval_url` and the customer approves it at PayPal (abandoned,
                the yearly plan renews by invoice). The prompt says so before the customer confirms.
            reason (SubscriptionTermSwitchOfferReason): Empty when available; otherwise one stable code.
            currency (str): ISO 4217 currency of every figure.
            interval (str): The term switched to (`annual`), empty when not available.
            annual_price_minor (int):
            saving_minor (int): Twelve of the customer's monthly price less the annual price, never negative.
            new_period_end (datetime.datetime | None): The date the annual term would run to.
            quote (None | SitePlanQuote): What the switch takes today (`total_minor`), with the unused part credited.
    """

    available: bool
    paypal_rejoin: bool
    reason: SubscriptionTermSwitchOfferReason
    currency: str
    interval: str
    annual_price_minor: int
    saving_minor: int
    new_period_end: datetime.datetime | None
    quote: None | SitePlanQuote
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.site_plan_quote import SitePlanQuote  # noqa: PLC0415

        available = self.available

        paypal_rejoin = self.paypal_rejoin

        reason = self.reason.value

        currency = self.currency

        interval = self.interval

        annual_price_minor = self.annual_price_minor

        saving_minor = self.saving_minor

        new_period_end: None | str
        if isinstance(self.new_period_end, datetime.datetime):
            new_period_end = self.new_period_end.isoformat()
        else:
            new_period_end = self.new_period_end

        quote: dict[str, Any] | None
        if isinstance(self.quote, SitePlanQuote):
            quote = self.quote.to_dict()
        else:
            quote = self.quote

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "available": available,
                "paypal_rejoin": paypal_rejoin,
                "reason": reason,
                "currency": currency,
                "interval": interval,
                "annual_price_minor": annual_price_minor,
                "saving_minor": saving_minor,
                "new_period_end": new_period_end,
                "quote": quote,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.site_plan_quote import SitePlanQuote  # noqa: PLC0415

        d = dict(src_dict)
        available = d.pop("available")

        paypal_rejoin = d.pop("paypal_rejoin")

        reason = SubscriptionTermSwitchOfferReason(d.pop("reason"))

        currency = d.pop("currency")

        interval = d.pop("interval")

        annual_price_minor = d.pop("annual_price_minor")

        saving_minor = d.pop("saving_minor")

        def _parse_new_period_end(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                new_period_end_type_0 = datetime.datetime.fromisoformat(data)

                return new_period_end_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        new_period_end = _parse_new_period_end(d.pop("new_period_end"))

        def _parse_quote(data: object) -> None | SitePlanQuote:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                quote_type_1 = SitePlanQuote.from_dict(data)

                return quote_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | SitePlanQuote, data)

        quote = _parse_quote(d.pop("quote"))

        subscription_term_switch_offer = cls(
            available=available,
            paypal_rejoin=paypal_rejoin,
            reason=reason,
            currency=currency,
            interval=interval,
            annual_price_minor=annual_price_minor,
            saving_minor=saving_minor,
            new_period_end=new_period_end,
            quote=quote,
        )

        subscription_term_switch_offer.additional_properties = d
        return subscription_term_switch_offer

    @property
    def additional_keys(self) -> list[str]:
        return list(self.additional_properties.keys())

    def __getitem__(self, key: str) -> Any:
        return self.additional_properties[key]

    def __setitem__(self, key: str, value: Any) -> None:
        self.additional_properties[key] = value

    def __delitem__(self, key: str) -> None:
        del self.additional_properties[key]

    def __contains__(self, key: str) -> bool:
        return key in self.additional_properties
