from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

from ..models.billing_interval import BillingInterval

T = TypeVar("T", bound="ComputeTierPrice")


@_attrs_define
class ComputeTierPrice:
    """One tier's published price at one billing cadence. ⛔ The vendor is paid its `periodMonths` UP FRONT and auto-renews
    at that period, so the cadence a customer buys at is also the term we buy the machine for — which is why a cadence
    with no entry here cannot be offered at all.

        Attributes:
            interval (BillingInterval): The recurrence a price is quoted for.
            amount_minor (int): **Our** sell price at this cadence, in integer minor units.
            currency (str): ISO 4217 currency code (money is minor units + this code — CLAUDE.md §2.8). Example: USD.
    """

    interval: BillingInterval
    amount_minor: int
    currency: str

    def to_dict(self) -> dict[str, Any]:
        interval = self.interval.value

        amount_minor = self.amount_minor

        currency = self.currency

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "interval": interval,
                "amount_minor": amount_minor,
                "currency": currency,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        interval = BillingInterval(d.pop("interval"))

        amount_minor = d.pop("amount_minor")

        currency = d.pop("currency")

        compute_tier_price = cls(
            interval=interval,
            amount_minor=amount_minor,
            currency=currency,
        )

        return compute_tier_price
