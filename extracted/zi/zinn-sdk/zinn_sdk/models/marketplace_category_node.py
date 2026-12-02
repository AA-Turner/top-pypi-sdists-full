from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="MarketplaceCategoryNode")


@_attrs_define
class MarketplaceCategoryNode:
    """
    Attributes:
        path (str): Materialised path, e.g. `web_design/landing_pages`.
        key (str):
        name (str): Translated into the requested locale.
        depth (int):
        parent_path (None | str):
        listing_count (int): Live listings in this category and every category under it.
    """

    path: str
    key: str
    name: str
    depth: int
    parent_path: None | str
    listing_count: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        path = self.path

        key = self.key

        name = self.name

        depth = self.depth

        parent_path: None | str
        parent_path = self.parent_path

        listing_count = self.listing_count

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "path": path,
                "key": key,
                "name": name,
                "depth": depth,
                "parent_path": parent_path,
                "listing_count": listing_count,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        path = d.pop("path")

        key = d.pop("key")

        name = d.pop("name")

        depth = d.pop("depth")

        def _parse_parent_path(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        parent_path = _parse_parent_path(d.pop("parent_path"))

        listing_count = d.pop("listing_count")

        marketplace_category_node = cls(
            path=path,
            key=key,
            name=name,
            depth=depth,
            parent_path=parent_path,
            listing_count=listing_count,
        )

        marketplace_category_node.additional_properties = d
        return marketplace_category_node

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
