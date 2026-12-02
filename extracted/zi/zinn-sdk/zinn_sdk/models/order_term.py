from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.order_term_interval import OrderTermInterval

T = TypeVar("T", bound="OrderTerm")


@_attrs_define
class OrderTerm:
    """
    Attributes:
        interval (OrderTermInterval):
        amount_minor (int): What one term costs, in the currency's minor units.
        currency (str):
        per_month_minor (int): What this cadence works out at per month, so two rows compare honestly. Integer division
            with the remainder dropped — it is a comparison aid, and rounding up would let it exceed the monthly price on a
            plan whose annual saving is a penny.
        saving_minor (int): Saved against paying monthly for the same year (`12 x monthly - annual`, clamped at zero).
            **Computed, not described**: a "2 months free" string beside the prices would be a second expression of the same
            fact, and it is the copy that goes stale the first time one line is discounted differently from the rest.

            Always present. `0` where there is no monthly price to compare against — an omitted field renders as "no saving"
            in one client and "unknown" in another, and only one of those is true.
        saving_percent (int):
    """

    interval: OrderTermInterval
    amount_minor: int
    currency: str
    per_month_minor: int
    saving_minor: int
    saving_percent: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        interval = self.interval.value

        amount_minor = self.amount_minor

        currency = self.currency

        per_month_minor = self.per_month_minor

        saving_minor = self.saving_minor

        saving_percent = self.saving_percent

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "interval": interval,
                "amount_minor": amount_minor,
                "currency": currency,
                "per_month_minor": per_month_minor,
                "saving_minor": saving_minor,
                "saving_percent": saving_percent,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        interval = OrderTermInterval(d.pop("interval"))

        amount_minor = d.pop("amount_minor")

        currency = d.pop("currency")

        per_month_minor = d.pop("per_month_minor")

        saving_minor = d.pop("saving_minor")

        saving_percent = d.pop("saving_percent")

        order_term = cls(
            interval=interval,
            amount_minor=amount_minor,
            currency=currency,
            per_month_minor=per_month_minor,
            saving_minor=saving_minor,
            saving_percent=saving_percent,
        )

        order_term.additional_properties = d
        return order_term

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
