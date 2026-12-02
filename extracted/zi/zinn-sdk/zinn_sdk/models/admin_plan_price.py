from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.admin_plan_price_interval import AdminPlanPriceInterval

T = TypeVar("T", bound="AdminPlanPrice")


@_attrs_define
class AdminPlanPrice:
    """One authored list price on a plan version (integer minor units).

    Attributes:
        interval (AdminPlanPriceInterval):
        currency (str): ISO 4217 currency code (money is minor units + this code — CLAUDE.md §2.8). Example: USD.
        amount_minor (int):
    """

    interval: AdminPlanPriceInterval
    currency: str
    amount_minor: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        interval = self.interval.value

        currency = self.currency

        amount_minor = self.amount_minor

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "interval": interval,
                "currency": currency,
                "amount_minor": amount_minor,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        interval = AdminPlanPriceInterval(d.pop("interval"))

        currency = d.pop("currency")

        amount_minor = d.pop("amount_minor")

        admin_plan_price = cls(
            interval=interval,
            currency=currency,
            amount_minor=amount_minor,
        )

        admin_plan_price.additional_properties = d
        return admin_plan_price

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
