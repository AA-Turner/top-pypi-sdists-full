from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="CartLineCreateRequirements")


@_attrs_define
class CartLineCreateRequirements:
    """P5-140 (e): the buyer's brief for a `marketplace_package` line, answered BEFORE paying, as `{key: value}` against
    the listing's questions (`MarketplacePublicListing.requirements`). A missing required answer, an unknown question or
    a value of the wrong kind is a `422` before any order exists. On payment the brief is submitted to the sale and the
    seller's delivery clock starts at once. Ignored on any other line kind.

    """

    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        cart_line_create_requirements = cls()

        cart_line_create_requirements.additional_properties = d
        return cart_line_create_requirements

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
