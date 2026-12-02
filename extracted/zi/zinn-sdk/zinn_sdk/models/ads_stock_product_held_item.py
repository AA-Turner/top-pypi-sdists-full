from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.ads_stock_product_held_item_level import AdsStockProductHeldItemLevel
from ..types import UNSET, Unset

T = TypeVar("T", bound="AdsStockProductHeldItem")


@_attrs_define
class AdsStockProductHeldItem:
    """
    Attributes:
        level (AdsStockProductHeldItemLevel | Unset):
        resource (str | Unset):
        label (str | Unset):
        change_id (str | Unset):
    """

    level: AdsStockProductHeldItemLevel | Unset = UNSET
    resource: str | Unset = UNSET
    label: str | Unset = UNSET
    change_id: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        level: str | Unset = UNSET
        if not isinstance(self.level, Unset):
            level = self.level.value

        resource = self.resource

        label = self.label

        change_id = self.change_id

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if level is not UNSET:
            field_dict["level"] = level
        if resource is not UNSET:
            field_dict["resource"] = resource
        if label is not UNSET:
            field_dict["label"] = label
        if change_id is not UNSET:
            field_dict["change_id"] = change_id

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        _level = d.pop("level", UNSET)
        level: AdsStockProductHeldItemLevel | Unset
        if isinstance(_level, Unset):
            level = UNSET
        else:
            level = AdsStockProductHeldItemLevel(_level)

        resource = d.pop("resource", UNSET)

        label = d.pop("label", UNSET)

        change_id = d.pop("change_id", UNSET)

        ads_stock_product_held_item = cls(
            level=level,
            resource=resource,
            label=label,
            change_id=change_id,
        )

        ads_stock_product_held_item.additional_properties = d
        return ads_stock_product_held_item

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
