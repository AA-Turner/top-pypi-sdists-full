from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="KbArticleUpdate")


@_attrs_define
class KbArticleUpdate:
    """Every field optional; absent means unchanged.

    Attributes:
        slug (str | Unset): ⚠️ Editable, and that is a considered risk: a typo in a slug is otherwise permanent.
            Changing it breaks existing links and any AI citation, so the console warns — but the platform should not make a
            mistake unfixable.
        title (str | Unset):
        summary (str | Unset):
        body (str | Unset):
        category (str | Unset):
    """

    slug: str | Unset = UNSET
    title: str | Unset = UNSET
    summary: str | Unset = UNSET
    body: str | Unset = UNSET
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
        field_dict.update({})
        if slug is not UNSET:
            field_dict["slug"] = slug
        if title is not UNSET:
            field_dict["title"] = title
        if summary is not UNSET:
            field_dict["summary"] = summary
        if body is not UNSET:
            field_dict["body"] = body
        if category is not UNSET:
            field_dict["category"] = category

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        slug = d.pop("slug", UNSET)

        title = d.pop("title", UNSET)

        summary = d.pop("summary", UNSET)

        body = d.pop("body", UNSET)

        category = d.pop("category", UNSET)

        kb_article_update = cls(
            slug=slug,
            title=title,
            summary=summary,
            body=body,
            category=category,
        )

        kb_article_update.additional_properties = d
        return kb_article_update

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
