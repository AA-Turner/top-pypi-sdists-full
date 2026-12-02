from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

from ..models.billing_interval import BillingInterval

T = TypeVar("T", bound="ComputeZonePrice")


@_attrs_define
class ComputeZonePrice:
    """One tier's published price **in one data centre**.

    ⛔⛔ **A different fact from `ComputeTierPrice`, not a refinement of it.** On the Zinn® Private Cloud range the same
    machine is $14.99/month in Falkenstein and $51.99 in Ashburn, because that is what it costs us. A client that
    rendered one of these where it meant the other would be wrong by $37 a month, with nothing to warn it.

        Attributes:
            zone (str): The data-centre id — the same value sent back as the order's `zone` and as `ComputeLineConfig.zone`,
                so the choice a customer made is the choice that is priced.
            interval (BillingInterval): The recurrence a price is quoted for.
            amount_minor (int): **Our** sell price in this data centre at this cadence, in minor units.
            currency (str): ISO 4217 currency code (money is minor units + this code — CLAUDE.md §2.8). Example: USD.
    """

    zone: str
    interval: BillingInterval
    amount_minor: int
    currency: str

    def to_dict(self) -> dict[str, Any]:
        zone = self.zone

        interval = self.interval.value

        amount_minor = self.amount_minor

        currency = self.currency

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "zone": zone,
                "interval": interval,
                "amount_minor": amount_minor,
                "currency": currency,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        zone = d.pop("zone")

        interval = BillingInterval(d.pop("interval"))

        amount_minor = d.pop("amount_minor")

        currency = d.pop("currency")

        compute_zone_price = cls(
            zone=zone,
            interval=interval,
            amount_minor=amount_minor,
            currency=currency,
        )

        return compute_zone_price
