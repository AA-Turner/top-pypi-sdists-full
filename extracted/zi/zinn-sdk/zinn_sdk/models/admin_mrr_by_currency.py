from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="AdminMrrByCurrency")


@_attrs_define
class AdminMrrByCurrency:
    """One currency's monthly recurring revenue, in integer minor units. ⛔ Never add two of these together: they are
    different currencies and there is no rate here. Present them side by side, or convert with a rate you state.

        Attributes:
            currency (str): ISO 4217 currency code (money is minor units + this code — CLAUDE.md §2.8). Example: USD.
            mrr_minor (int):
    """

    currency: str
    mrr_minor: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        currency = self.currency

        mrr_minor = self.mrr_minor

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "currency": currency,
                "mrr_minor": mrr_minor,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        currency = d.pop("currency")

        mrr_minor = d.pop("mrr_minor")

        admin_mrr_by_currency = cls(
            currency=currency,
            mrr_minor=mrr_minor,
        )

        admin_mrr_by_currency.additional_properties = d
        return admin_mrr_by_currency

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
