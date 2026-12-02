from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="PaymentOptionsCryptoUsdType0")


@_attrs_define
class PaymentOptionsCryptoUsdType0:
    """`getOrderPaymentOptions` only (owner 2026-11-18: crypto is USD only at checkout, docs/311). `null` when crypto is
    not offered for this order or the order is already USD. Otherwise either the EXACT USD quote a crypto payment would
    charge (`available: true`), which the customer confirms by sending `total_minor` as
    `payOrder.expected_usd_total_minor`, or `available: false` with why this order cannot be switched to USD (crypto
    stays offered; the screen shows `message`).

        Attributes:
            available (bool):
            currency (str | Unset): Always `USD` when available. Example: USD.
            total_minor (int | Unset): The exact USD total, tax included, in minor units. Example: 6000.
            tax_minor (int | Unset):  Example: 1000.
            order_currency (str | Unset):  Example: TRY.
            order_total_minor (int | Unset): The order's total in its own currency, before conversion. Example: 210000.
            usd_rate (str | Unset): Decimal string, one major unit of `order_currency` in USD. Example: 0.0285714.
            rate_date (datetime.date | None | Unset):
            reason (str | Unset): When unavailable, the machine reason: `order_status`, `invoice_issued`, `payment_exists`,
                `authorisation_in_flight`, `fulfilment_exists`, `refund_exists`, `linked_amount`, or `no_rate`.
            message_key (str | Unset):  Example: refusal.commerce.cryptoUsdUnavailable.
            message (str | Unset): The refusal, rendered in the request's locale.
    """

    available: bool
    currency: str | Unset = UNSET
    total_minor: int | Unset = UNSET
    tax_minor: int | Unset = UNSET
    order_currency: str | Unset = UNSET
    order_total_minor: int | Unset = UNSET
    usd_rate: str | Unset = UNSET
    rate_date: datetime.date | None | Unset = UNSET
    reason: str | Unset = UNSET
    message_key: str | Unset = UNSET
    message: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        available = self.available

        currency = self.currency

        total_minor = self.total_minor

        tax_minor = self.tax_minor

        order_currency = self.order_currency

        order_total_minor = self.order_total_minor

        usd_rate = self.usd_rate

        rate_date: None | str | Unset
        if isinstance(self.rate_date, Unset):
            rate_date = UNSET
        elif isinstance(self.rate_date, datetime.date):
            rate_date = self.rate_date.isoformat()
        else:
            rate_date = self.rate_date

        reason = self.reason

        message_key = self.message_key

        message = self.message

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "available": available,
            }
        )
        if currency is not UNSET:
            field_dict["currency"] = currency
        if total_minor is not UNSET:
            field_dict["total_minor"] = total_minor
        if tax_minor is not UNSET:
            field_dict["tax_minor"] = tax_minor
        if order_currency is not UNSET:
            field_dict["order_currency"] = order_currency
        if order_total_minor is not UNSET:
            field_dict["order_total_minor"] = order_total_minor
        if usd_rate is not UNSET:
            field_dict["usd_rate"] = usd_rate
        if rate_date is not UNSET:
            field_dict["rate_date"] = rate_date
        if reason is not UNSET:
            field_dict["reason"] = reason
        if message_key is not UNSET:
            field_dict["message_key"] = message_key
        if message is not UNSET:
            field_dict["message"] = message

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        available = d.pop("available")

        currency = d.pop("currency", UNSET)

        total_minor = d.pop("total_minor", UNSET)

        tax_minor = d.pop("tax_minor", UNSET)

        order_currency = d.pop("order_currency", UNSET)

        order_total_minor = d.pop("order_total_minor", UNSET)

        usd_rate = d.pop("usd_rate", UNSET)

        def _parse_rate_date(data: object) -> datetime.date | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                rate_date_type_0 = datetime.date.fromisoformat(data)

                return rate_date_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.date | None | Unset, data)

        rate_date = _parse_rate_date(d.pop("rate_date", UNSET))

        reason = d.pop("reason", UNSET)

        message_key = d.pop("message_key", UNSET)

        message = d.pop("message", UNSET)

        payment_options_crypto_usd_type_0 = cls(
            available=available,
            currency=currency,
            total_minor=total_minor,
            tax_minor=tax_minor,
            order_currency=order_currency,
            order_total_minor=order_total_minor,
            usd_rate=usd_rate,
            rate_date=rate_date,
            reason=reason,
            message_key=message_key,
            message=message,
        )

        payment_options_crypto_usd_type_0.additional_properties = d
        return payment_options_crypto_usd_type_0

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
