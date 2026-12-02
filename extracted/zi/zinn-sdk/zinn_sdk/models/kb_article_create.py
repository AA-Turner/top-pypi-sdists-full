from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="KbArticleCreate")


@_attrs_define
class KbArticleCreate:
    """
    Attributes:
        slug (str):
        title (str):
        summary (str): ⭐ Required, not optional. It is the meta description, the search snippet and the quotable
            sentence — an article without one is one nothing can cite, and "we will add it later" is how every article ends
            up without one.
        body (str):
        category (str | Unset):
    """

    slug: str
    title: str
    summary: str
    body: str
    category: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        slug = self.slug

        title = self.title

        summary = self.summary

        body = self.body

        category = self.category

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "slug": slug,
                "title": title,
                "summary": summary,
                "body": body,
            }
        )
        if category is not UNSET:
            field_dict["category"] = category

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        slug = d.pop("slug")

        title = d.pop("title")

        summary = d.pop("summary")

        body = d.pop("body")

        category = d.pop("category", UNSET)

        kb_article_create = cls(
            slug=slug,
            title=title,
            summary=summary,
            body=body,
            category=category,
        )

        kb_article_create.additional_properties = d
        return kb_article_create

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
