from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="ExtraSeoPrice")


@_attrs_define
class ExtraSeoPrice:
    """
    Attributes:
        list_minor (int): One term at the monthly price (twelve of them for `yearly`), before any saving.
        amount_minor (int): What this purchase would be charged now, with every saving that applies.
        annual_discount_minor (int):
        bundle_discount_minor (int):
        without_bundle_minor (int): The price with the yearly saving only — what a customer below three tools pays.
    """

    list_minor: int
    amount_minor: int
    annual_discount_minor: int
    bundle_discount_minor: int
    without_bundle_minor: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        list_minor = self.list_minor

        amount_minor = self.amount_minor

        annual_discount_minor = self.annual_discount_minor

        bundle_discount_minor = self.bundle_discount_minor

        without_bundle_minor = self.without_bundle_minor

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "list_minor": list_minor,
                "amount_minor": amount_minor,
                "annual_discount_minor": annual_discount_minor,
                "bundle_discount_minor": bundle_discount_minor,
                "without_bundle_minor": without_bundle_minor,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        list_minor = d.pop("list_minor")

        amount_minor = d.pop("amount_minor")

        annual_discount_minor = d.pop("annual_discount_minor")

        bundle_discount_minor = d.pop("bundle_discount_minor")

        without_bundle_minor = d.pop("without_bundle_minor")

        extra_seo_price = cls(
            list_minor=list_minor,
            amount_minor=amount_minor,
            annual_discount_minor=annual_discount_minor,
            bundle_discount_minor=bundle_discount_minor,
            without_bundle_minor=without_bundle_minor,
        )

        extra_seo_price.additional_properties = d
        return extra_seo_price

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
