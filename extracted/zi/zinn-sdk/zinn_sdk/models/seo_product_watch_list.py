from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.seo_product_watch import SeoProductWatch


T = TypeVar("T", bound="SeoProductWatchList")


@_attrs_define
class SeoProductWatchList:
    """
    Attributes:
        watches (list[SeoProductWatch]):
    """

    watches: list[SeoProductWatch]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        watches = []
        for watches_item_data in self.watches:
            watches_item = watches_item_data.to_dict()
            watches.append(watches_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "watches": watches,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.seo_product_watch import SeoProductWatch  # noqa: PLC0415

        d = dict(src_dict)
        watches = []
        _watches = d.pop("watches")
        for watches_item_data in _watches:
            watches_item = SeoProductWatch.from_dict(watches_item_data)

            watches.append(watches_item)

        seo_product_watch_list = cls(
            watches=watches,
        )

        seo_product_watch_list.additional_properties = d
        return seo_product_watch_list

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
