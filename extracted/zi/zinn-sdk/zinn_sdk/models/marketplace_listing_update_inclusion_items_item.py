from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="MarketplaceListingUpdateInclusionItemsItem")


@_attrs_define
class MarketplaceListingUpdateInclusionItemsItem:
    """
    Attributes:
        label (str):
        required (bool | Unset): Optional items are excluded from the release denominator, so a seller's payout never
            depends on a buyer bothering to tick a nice-to-have. Default: True.
    """

    label: str
    required: bool | Unset = True
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        label = self.label

        required = self.required

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "label": label,
            }
        )
        if required is not UNSET:
            field_dict["required"] = required

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        label = d.pop("label")

        required = d.pop("required", UNSET)

        marketplace_listing_update_inclusion_items_item = cls(
            label=label,
            required=required,
        )

        marketplace_listing_update_inclusion_items_item.additional_properties = d
        return marketplace_listing_update_inclusion_items_item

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
