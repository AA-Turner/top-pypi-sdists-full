from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.kb_article_summary import KbArticleSummary


T = TypeVar("T", bound="KbRelatedListDataItem")


@_attrs_define
class KbRelatedListDataItem:
    """
    Attributes:
        query (str): The fixed English phrase a product page asks about. Example: my site is slow.
        articles (list[KbArticleSummary]):
    """

    query: str
    articles: list[KbArticleSummary]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        query = self.query

        articles = []
        for articles_item_data in self.articles:
            articles_item = articles_item_data.to_dict()
            articles.append(articles_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "query": query,
                "articles": articles,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.kb_article_summary import KbArticleSummary  # noqa: PLC0415

        d = dict(src_dict)
        query = d.pop("query")

        articles = []
        _articles = d.pop("articles")
        for articles_item_data in _articles:
            articles_item = KbArticleSummary.from_dict(articles_item_data)

            articles.append(articles_item)

        kb_related_list_data_item = cls(
            query=query,
            articles=articles,
        )

        kb_related_list_data_item.additional_properties = d
        return kb_related_list_data_item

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
