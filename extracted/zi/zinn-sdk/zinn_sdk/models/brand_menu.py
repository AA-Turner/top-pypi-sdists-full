from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.brand_menu_item import BrandMenuItem


T = TypeVar("T", bound="BrandMenu")


@_attrs_define
class BrandMenu:
    """
    Attributes:
        items (list[BrandMenuItem]):
        entitled (bool):
        max_items (int): How many links fit alongside the panel's own navigation. Served with the data so the app cannot
            hold a limit that disagrees with the engine.
        icons (list[str]):
        visibilities (list[str]):
    """

    items: list[BrandMenuItem]
    entitled: bool
    max_items: int
    icons: list[str]
    visibilities: list[str]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        items = []
        for items_item_data in self.items:
            items_item = items_item_data.to_dict()
            items.append(items_item)

        entitled = self.entitled

        max_items = self.max_items

        icons = self.icons

        visibilities = self.visibilities

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "items": items,
                "entitled": entitled,
                "max_items": max_items,
                "icons": icons,
                "visibilities": visibilities,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.brand_menu_item import BrandMenuItem  # noqa: PLC0415

        d = dict(src_dict)
        items = []
        _items = d.pop("items")
        for items_item_data in _items:
            items_item = BrandMenuItem.from_dict(items_item_data)

            items.append(items_item)

        entitled = d.pop("entitled")

        max_items = d.pop("max_items")

        icons = cast(list[str], d.pop("icons"))

        visibilities = cast(list[str], d.pop("visibilities"))

        brand_menu = cls(
            items=items,
            entitled=entitled,
            max_items=max_items,
            icons=icons,
            visibilities=visibilities,
        )

        brand_menu.additional_properties = d
        return brand_menu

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
