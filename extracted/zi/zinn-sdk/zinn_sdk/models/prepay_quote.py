from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.prepay_quote_interval import PrepayQuoteInterval
from ..types import UNSET, Unset

T = TypeVar("T", bound="PrepayQuote")


@_attrs_define
class PrepayQuote:
    """What paying for N more whole billing periods would cost, and where the subscription would run to (W41-G). ⛔ It
    carries a **price** and makes no claim about the customer's balance: funds are read once, at charge time. Quoting
    against a balance read minutes earlier is how a customer who has since topped up gets refused with the money sitting
    there.

        Attributes:
            subscription_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
                0190f1a2-3b4c-7d8e-9f01-234567890abc.
            periods (int):
            interval (PrepayQuoteInterval):
            unit_amount_minor (int): The captured per-period price in minor units (§2.8) — never re-derived from the
                catalogue.
            total_amount_minor (int): Net of tax; tax is added on the order.
            currency (str):
            current_period_end (datetime.datetime):
            extends_to (datetime.datetime):
            max_periods (int): The most periods one payment may buy.
            debt_amount_minor (int | Unset): s1014 R40 GAP-9 (docs/747 §2c): a recorded debt — service already provided,
                brought back by staff while still owed — that this order pays FIRST, net minor units. Included in
                `total_amount_minor`. 0 when none.
            leaves_paypal (bool | Unset): P1-085: the subscription is billed by a PayPal agreement. Paying this prepayment
                cancels that agreement at PayPal first (never two charge clocks), then adds the time; afterwards the plan renews
                by invoice and can be switched back to PayPal on Billing.
    """

    subscription_id: UUID
    periods: int
    interval: PrepayQuoteInterval
    unit_amount_minor: int
    total_amount_minor: int
    currency: str
    current_period_end: datetime.datetime
    extends_to: datetime.datetime
    max_periods: int
    debt_amount_minor: int | Unset = UNSET
    leaves_paypal: bool | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        subscription_id = str(self.subscription_id)

        periods = self.periods

        interval = self.interval.value

        unit_amount_minor = self.unit_amount_minor

        total_amount_minor = self.total_amount_minor

        currency = self.currency

        current_period_end = self.current_period_end.isoformat()

        extends_to = self.extends_to.isoformat()

        max_periods = self.max_periods

        debt_amount_minor = self.debt_amount_minor

        leaves_paypal = self.leaves_paypal

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "subscription_id": subscription_id,
                "periods": periods,
                "interval": interval,
                "unit_amount_minor": unit_amount_minor,
                "total_amount_minor": total_amount_minor,
                "currency": currency,
                "current_period_end": current_period_end,
                "extends_to": extends_to,
                "max_periods": max_periods,
            }
        )
        if debt_amount_minor is not UNSET:
            field_dict["debt_amount_minor"] = debt_amount_minor
        if leaves_paypal is not UNSET:
            field_dict["leaves_paypal"] = leaves_paypal

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        subscription_id = UUID(d.pop("subscription_id"))

        periods = d.pop("periods")

        interval = PrepayQuoteInterval(d.pop("interval"))

        unit_amount_minor = d.pop("unit_amount_minor")

        total_amount_minor = d.pop("total_amount_minor")

        currency = d.pop("currency")

        current_period_end = datetime.datetime.fromisoformat(d.pop("current_period_end"))

        extends_to = datetime.datetime.fromisoformat(d.pop("extends_to"))

        max_periods = d.pop("max_periods")

        debt_amount_minor = d.pop("debt_amount_minor", UNSET)

        leaves_paypal = d.pop("leaves_paypal", UNSET)

        prepay_quote = cls(
            subscription_id=subscription_id,
            periods=periods,
            interval=interval,
            unit_amount_minor=unit_amount_minor,
            total_amount_minor=total_amount_minor,
            currency=currency,
            current_period_end=current_period_end,
            extends_to=extends_to,
            max_periods=max_periods,
            debt_amount_minor=debt_amount_minor,
            leaves_paypal=leaves_paypal,
        )

        prepay_quote.additional_properties = d
        return prepay_quote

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
