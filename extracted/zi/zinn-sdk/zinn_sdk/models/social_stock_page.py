from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.social_stock_page_sources_item import SocialStockPageSourcesItem

if TYPE_CHECKING:
    from ..models.social_stock_item import SocialStockItem


T = TypeVar("T", bound="SocialStockPage")


@_attrs_define
class SocialStockPage:
    """
    Attributes:
        source (str):
        sources (list[SocialStockPageSourcesItem]): The sources this engine can search now (Pixabay only once keyed).
        query (str):
        page (int):
        has_more (bool):
        items (list[SocialStockItem]):
    """

    source: str
    sources: list[SocialStockPageSourcesItem]
    query: str
    page: int
    has_more: bool
    items: list[SocialStockItem]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        source = self.source

        sources = []
        for sources_item_data in self.sources:
            sources_item = sources_item_data.value
            sources.append(sources_item)

        query = self.query

        page = self.page

        has_more = self.has_more

        items = []
        for items_item_data in self.items:
            items_item = items_item_data.to_dict()
            items.append(items_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "source": source,
                "sources": sources,
                "query": query,
                "page": page,
                "has_more": has_more,
                "items": items,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.social_stock_item import SocialStockItem  # noqa: PLC0415

        d = dict(src_dict)
        source = d.pop("source")

        sources = []
        _sources = d.pop("sources")
        for sources_item_data in _sources:
            sources_item = SocialStockPageSourcesItem(sources_item_data)

            sources.append(sources_item)

        query = d.pop("query")

        page = d.pop("page")

        has_more = d.pop("has_more")

        items = []
        _items = d.pop("items")
        for items_item_data in _items:
            items_item = SocialStockItem.from_dict(items_item_data)

            items.append(items_item)

        social_stock_page = cls(
            source=source,
            sources=sources,
            query=query,
            page=page,
            has_more=has_more,
            items=items,
        )

        social_stock_page.additional_properties = d
        return social_stock_page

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
