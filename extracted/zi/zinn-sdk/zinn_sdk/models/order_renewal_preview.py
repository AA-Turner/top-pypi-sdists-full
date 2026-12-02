from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.billing_interval import BillingInterval

T = TypeVar("T", bound="OrderRenewalPreview")


@_attrs_define
class OrderRenewalPreview:
    """The first renewal of an unpaid order's plan, computed by the engine.

    Attributes:
        renews_on (datetime.date): The date the first renewal falls on if the order is paid today.
        amount_minor (int): The gross the renewal charges, in integer minor units of `currency`.
        currency (str): ISO 4217 currency code.
        interval (BillingInterval): The recurrence a price is quoted for.
    """

    renews_on: datetime.date
    amount_minor: int
    currency: str
    interval: BillingInterval
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        renews_on = self.renews_on.isoformat()

        amount_minor = self.amount_minor

        currency = self.currency

        interval = self.interval.value

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "renews_on": renews_on,
                "amount_minor": amount_minor,
                "currency": currency,
                "interval": interval,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        renews_on = datetime.date.fromisoformat(d.pop("renews_on"))

        amount_minor = d.pop("amount_minor")

        currency = d.pop("currency")

        interval = BillingInterval(d.pop("interval"))

        order_renewal_preview = cls(
            renews_on=renews_on,
            amount_minor=amount_minor,
            currency=currency,
            interval=interval,
        )

        order_renewal_preview.additional_properties = d
        return order_renewal_preview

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
