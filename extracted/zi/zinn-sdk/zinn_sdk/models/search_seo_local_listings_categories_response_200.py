from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.local_listings_category import LocalListingsCategory


T = TypeVar("T", bound="SearchSeoLocalListingsCategoriesResponse200")


@_attrs_define
class SearchSeoLocalListingsCategoriesResponse200:
    """
    Attributes:
        items (list[LocalListingsCategory]):
        suggested (LocalListingsCategory | None):
    """

    items: list[LocalListingsCategory]
    suggested: LocalListingsCategory | None
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.local_listings_category import LocalListingsCategory  # noqa: PLC0415

        items = []
        for items_item_data in self.items:
            items_item = items_item_data.to_dict()
            items.append(items_item)

        suggested: dict[str, Any] | None
        if isinstance(self.suggested, LocalListingsCategory):
            suggested = self.suggested.to_dict()
        else:
            suggested = self.suggested

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "items": items,
                "suggested": suggested,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.local_listings_category import LocalListingsCategory  # noqa: PLC0415

        d = dict(src_dict)
        items = []
        _items = d.pop("items")
        for items_item_data in _items:
            items_item = LocalListingsCategory.from_dict(items_item_data)

            items.append(items_item)

        def _parse_suggested(data: object) -> LocalListingsCategory | None:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                suggested_type_0 = LocalListingsCategory.from_dict(data)

                return suggested_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(LocalListingsCategory | None, data)

        suggested = _parse_suggested(d.pop("suggested"))

        search_seo_local_listings_categories_response_200 = cls(
            items=items,
            suggested=suggested,
        )

        search_seo_local_listings_categories_response_200.additional_properties = d
        return search_seo_local_listings_categories_response_200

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
