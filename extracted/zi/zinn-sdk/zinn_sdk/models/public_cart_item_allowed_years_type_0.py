from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="PublicCartItemAllowedYearsType0")


@_attrs_define
class PublicCartItemAllowedYearsType0:
    """s1014 DOMAINS: for a domain line, the terms (years) it can be changed to with `updatePublicCartItem` — the
    extension's own range, served by the engine so the basket, the dashboard and the AI read one source. Null on any
    other line.

        Attributes:
            min_ (int):
            max_ (int):
    """

    min_: int
    max_: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        min_ = self.min_

        max_ = self.max_

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "min": min_,
                "max": max_,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        min_ = d.pop("min")

        max_ = d.pop("max")

        public_cart_item_allowed_years_type_0 = cls(
            min_=min_,
            max_=max_,
        )

        public_cart_item_allowed_years_type_0.additional_properties = d
        return public_cart_item_allowed_years_type_0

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
