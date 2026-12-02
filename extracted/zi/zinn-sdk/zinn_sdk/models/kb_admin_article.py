from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.kb_article_status import KbArticleStatus

if TYPE_CHECKING:
    from ..models.kb_coverage import KbCoverage


T = TypeVar("T", bound="KbAdminArticle")


@_attrs_define
class KbAdminArticle:
    """One article as its author sees it — the English source, plus what translation actually delivers.

    Attributes:
        id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        slug (str):
        title (str):
        summary (str):
        body (str):
        status (KbArticleStatus): Draft articles are invisible to the public surface entirely.
        category (str): The category slug, or empty when uncategorised.
        category_name (str): The category's display name: on the list, in the console's language (`Accept-Language`)
            when a served translation exists, else English; empty when uncategorised. ADMINWALK r128: the console used to
            print the slug.
        published_at (datetime.datetime | None):
        created_at (datetime.datetime):
        updated_at (datetime.datetime):
        coverage (KbCoverage): ⭐ Counted with the same predicate the public reader serves on, not from rows that exist.
            A dashboard counting rows reports coverage the reader does not deliver — which is the 537,214-row failure of
            `docs/72` restated as a percentage.
    """

    id: UUID
    slug: str
    title: str
    summary: str
    body: str
    status: KbArticleStatus
    category: str
    category_name: str
    published_at: datetime.datetime | None
    created_at: datetime.datetime
    updated_at: datetime.datetime
    coverage: KbCoverage
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        slug = self.slug

        title = self.title

        summary = self.summary

        body = self.body

        status = self.status.value

        category = self.category

        category_name = self.category_name

        published_at: None | str
        if isinstance(self.published_at, datetime.datetime):
            published_at = self.published_at.isoformat()
        else:
            published_at = self.published_at

        created_at = self.created_at.isoformat()

        updated_at = self.updated_at.isoformat()

        coverage = self.coverage.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "slug": slug,
                "title": title,
                "summary": summary,
                "body": body,
                "status": status,
                "category": category,
                "category_name": category_name,
                "published_at": published_at,
                "created_at": created_at,
                "updated_at": updated_at,
                "coverage": coverage,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.kb_coverage import KbCoverage  # noqa: PLC0415

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        slug = d.pop("slug")

        title = d.pop("title")

        summary = d.pop("summary")

        body = d.pop("body")

        status = KbArticleStatus(d.pop("status"))

        category = d.pop("category")

        category_name = d.pop("category_name")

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

        created_at = datetime.datetime.fromisoformat(d.pop("created_at"))

        updated_at = datetime.datetime.fromisoformat(d.pop("updated_at"))

        coverage = KbCoverage.from_dict(d.pop("coverage"))

        kb_admin_article = cls(
            id=id,
            slug=slug,
            title=title,
            summary=summary,
            body=body,
            status=status,
            category=category,
            category_name=category_name,
            published_at=published_at,
            created_at=created_at,
            updated_at=updated_at,
            coverage=coverage,
        )

        kb_admin_article.additional_properties = d
        return kb_admin_article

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
