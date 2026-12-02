from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.kb_article_locales import KbArticleLocales


T = TypeVar("T", bound="KbArticle")


@_attrs_define
class KbArticle:
    """One article as an anonymous reader receives it.

    Attributes:
        slug (str): The article's URL segment **in the requested locale** — the translated slug where one has been
            published, the English slug otherwise (#2595, §2.19). ⛔ Link to this value rather than to the slug you
            requested: a caller that arrived on a **retired** slug receives the current one here, which is the signal a
            canonical tag or a 301 is built from.
        category (str): The category slug, or empty when the article is uncategorised.
        title (str):
        summary (str): The meta description, the search snippet and the sentence an AI answer engine is most likely to
            quote (§2.18).
        body (str): Markdown.
        locale (str): ⛔ The locale the reader is **actually** getting, decided by whether the copy differs from the
            English rather than by what was asked for. A payload claiming `es` while carrying English is what makes a
            dashboard and a visitor disagree.
        published_at (datetime.datetime | None):
        updated_at (datetime.datetime):
        locales (KbArticleLocales): This article's URL segment in every locale that has one, English included (`en`). On
            the detail response only; the list omits it. It is what an article page builds its hreflang alternates from, so
            a page render does not have to download the whole `/v1/public/kb/slugs` grid (D40432). A locale that is absent
            has no published segment: use the `en` value.
    """

    slug: str
    category: str
    title: str
    summary: str
    body: str
    locale: str
    published_at: datetime.datetime | None
    updated_at: datetime.datetime
    locales: KbArticleLocales
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        slug = self.slug

        category = self.category

        title = self.title

        summary = self.summary

        body = self.body

        locale = self.locale

        published_at: None | str
        if isinstance(self.published_at, datetime.datetime):
            published_at = self.published_at.isoformat()
        else:
            published_at = self.published_at

        updated_at = self.updated_at.isoformat()

        locales = self.locales.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "slug": slug,
                "category": category,
                "title": title,
                "summary": summary,
                "body": body,
                "locale": locale,
                "published_at": published_at,
                "updated_at": updated_at,
                "locales": locales,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.kb_article_locales import KbArticleLocales  # noqa: PLC0415

        d = dict(src_dict)
        slug = d.pop("slug")

        category = d.pop("category")

        title = d.pop("title")

        summary = d.pop("summary")

        body = d.pop("body")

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

        locales = KbArticleLocales.from_dict(d.pop("locales"))

        kb_article = cls(
            slug=slug,
            category=category,
            title=title,
            summary=summary,
            body=body,
            locale=locale,
            published_at=published_at,
            updated_at=updated_at,
            locales=locales,
        )

        kb_article.additional_properties = d
        return kb_article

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
