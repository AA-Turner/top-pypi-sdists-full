from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.ads_site_tag import AdsSiteTag


T = TypeVar("T", bound="AdsSiteTagList")


@_attrs_define
class AdsSiteTagList:
    """
    Attributes:
        items (list[AdsSiteTag]):
        suggested_hosts (list[str]):
    """

    items: list[AdsSiteTag]
    suggested_hosts: list[str]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        items = []
        for items_item_data in self.items:
            items_item = items_item_data.to_dict()
            items.append(items_item)

        suggested_hosts = self.suggested_hosts

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "items": items,
                "suggested_hosts": suggested_hosts,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.ads_site_tag import AdsSiteTag  # noqa: PLC0415

        d = dict(src_dict)
        items = []
        _items = d.pop("items")
        for items_item_data in _items:
            items_item = AdsSiteTag.from_dict(items_item_data)

            items.append(items_item)

        suggested_hosts = cast(list[str], d.pop("suggested_hosts"))

        ads_site_tag_list = cls(
            items=items,
            suggested_hosts=suggested_hosts,
        )

        ads_site_tag_list.additional_properties = d
        return ads_site_tag_list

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
