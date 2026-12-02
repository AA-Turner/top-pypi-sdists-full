from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.marketplace_category_node import MarketplaceCategoryNode


T = TypeVar("T", bound="MarketplaceCategoryTree")


@_attrs_define
class MarketplaceCategoryTree:
    """
    Attributes:
        vertical (str):
        categories (list[MarketplaceCategoryNode]):
    """

    vertical: str
    categories: list[MarketplaceCategoryNode]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        vertical = self.vertical

        categories = []
        for categories_item_data in self.categories:
            categories_item = categories_item_data.to_dict()
            categories.append(categories_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "vertical": vertical,
                "categories": categories,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.marketplace_category_node import MarketplaceCategoryNode  # noqa: PLC0415

        d = dict(src_dict)
        vertical = d.pop("vertical")

        categories = []
        _categories = d.pop("categories")
        for categories_item_data in _categories:
            categories_item = MarketplaceCategoryNode.from_dict(categories_item_data)

            categories.append(categories_item)

        marketplace_category_tree = cls(
            vertical=vertical,
            categories=categories,
        )

        marketplace_category_tree.additional_properties = d
        return marketplace_category_tree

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
