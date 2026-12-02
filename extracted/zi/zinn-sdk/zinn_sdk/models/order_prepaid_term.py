from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="OrderPrepaidTerm")


@_attrs_define
class OrderPrepaidTerm:
    """
    Attributes:
        months (int): What a cart line sends as `prepaid_term_months`; `1` is monthly.
        amount_minor (int): The charge for the whole term (one month, or every upfront month at once).
        currency (str):
        per_month_minor (int):
        saving_minor (int): Saved against paying monthly for the same months; `0` on the monthly row.
        saving_percent (int):
    """

    months: int
    amount_minor: int
    currency: str
    per_month_minor: int
    saving_minor: int
    saving_percent: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        months = self.months

        amount_minor = self.amount_minor

        currency = self.currency

        per_month_minor = self.per_month_minor

        saving_minor = self.saving_minor

        saving_percent = self.saving_percent

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "months": months,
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
        months = d.pop("months")

        amount_minor = d.pop("amount_minor")

        currency = d.pop("currency")

        per_month_minor = d.pop("per_month_minor")

        saving_minor = d.pop("saving_minor")

        saving_percent = d.pop("saving_percent")

        order_prepaid_term = cls(
            months=months,
            amount_minor=amount_minor,
            currency=currency,
            per_month_minor=per_month_minor,
            saving_minor=saving_minor,
            saving_percent=saving_percent,
        )

        order_prepaid_term.additional_properties = d
        return order_prepaid_term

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
