from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="KbArticleSummary")


@_attrs_define
class KbArticleSummary:
    """One article **in a list** — every field of `KbArticle` except `body`.

    🔴 **The body is omitted deliberately and must not be added back** (D26800). A list of 200 articles carrying full
    Markdown reached 2,027,887 bytes in Burmese, past the ceiling Next.js puts on a data-cache entry, so the public
    `/kb` index in five locales was re-fetched and re-rendered on **every request** — uncached for ever, with nothing
    red anywhere.

    ⛔ The ceiling is **not** the "2MB" the Next.js warning names. Next stores a cached response base64-encoded and then
    measures the serialized entry, so a payload inflates by 4/3 before it is checked: the real limit on this list is
    **~1,572,864 bytes**. Read the body from `getPublicKbArticle`, which is the endpoint whose page renders it.

        Attributes:
            slug (str): The article's URL segment **in the requested locale**, exactly as `KbArticle.slug`. This is what
                every link on a list is built from.
            category (str): The category slug, or empty when the article is uncategorised.
            title (str):
            summary (str): The meta description and the search snippet — the sentence a list renders, and the one an AI
                answer engine is most likely to quote (§2.18).
            locale (str): The locale the reader is **actually** getting, as `KbArticle.locale`.
            published_at (datetime.datetime | None):
            updated_at (datetime.datetime):
    """

    slug: str
    category: str
    title: str
    summary: str
    locale: str
    published_at: datetime.datetime | None
    updated_at: datetime.datetime
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        slug = self.slug

        category = self.category

        title = self.title

        summary = self.summary

        locale = self.locale

        published_at: None | str
        if isinstance(self.published_at, datetime.datetime):
            published_at = self.published_at.isoformat()
        else:
            published_at = self.published_at

        updated_at = self.updated_at.isoformat()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "slug": slug,
                "category": category,
                "title": title,
                "summary": summary,
                "locale": locale,
                "published_at": published_at,
                "updated_at": updated_at,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        slug = d.pop("slug")

        category = d.pop("category")

        title = d.pop("title")

        summary = d.pop("summary")

        locale = d.pop("locale")

        def _parse_published_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                published_at_type_0 = datetime.datetime.fromisoformat(data)

                return published_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        published_at = _parse_published_at(d.pop("published_at"))

        updated_at = datetime.datetime.fromisoformat(d.pop("updated_at"))

        kb_article_summary = cls(
            slug=slug,
            category=category,
            title=title,
            summary=summary,
            locale=locale,
            published_at=published_at,
            updated_at=updated_at,
        )

        kb_article_summary.additional_properties = d
        return kb_article_summary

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
