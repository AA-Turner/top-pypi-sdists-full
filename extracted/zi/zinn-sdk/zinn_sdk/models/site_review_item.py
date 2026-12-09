from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="SiteReviewItem")


@_attrs_define
class SiteReviewItem:
    """
    Attributes:
        id (str | Unset):
        site (str | Unset):
        author (str | Unset):
        excerpt (str | Unset):
        rating (int | Unset):
        reviewed_at (datetime.date | Unset):
        source (str | Unset):
        source_url (str | Unset):
        product (str | Unset):
        locale (str | Unset):
        published (bool | Unset):
    """

    id: str | Unset = UNSET
    site: str | Unset = UNSET
    author: str | Unset = UNSET
    excerpt: str | Unset = UNSET
    rating: int | Unset = UNSET
    reviewed_at: datetime.date | Unset = UNSET
    source: str | Unset = UNSET
    source_url: str | Unset = UNSET
    product: str | Unset = UNSET
    locale: str | Unset = UNSET
    published: bool | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = self.id

        site = self.site

        author = self.author

        excerpt = self.excerpt

        rating = self.rating

        reviewed_at: str | Unset = UNSET
        if not isinstance(self.reviewed_at, Unset):
            reviewed_at = self.reviewed_at.isoformat()

        source = self.source

        source_url = self.source_url

        product = self.product

        locale = self.locale

        published = self.published

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if id is not UNSET:
            field_dict["id"] = id
        if site is not UNSET:
            field_dict["site"] = site
        if author is not UNSET:
            field_dict["author"] = author
        if excerpt is not UNSET:
            field_dict["excerpt"] = excerpt
        if rating is not UNSET:
            field_dict["rating"] = rating
        if reviewed_at is not UNSET:
            field_dict["reviewed_at"] = reviewed_at
        if source is not UNSET:
            field_dict["source"] = source
        if source_url is not UNSET:
            field_dict["source_url"] = source_url
        if product is not UNSET:
            field_dict["product"] = product
        if locale is not UNSET:
            field_dict["locale"] = locale
        if published is not UNSET:
            field_dict["published"] = published

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = d.pop("id", UNSET)

        site = d.pop("site", UNSET)

        author = d.pop("author", UNSET)

        excerpt = d.pop("excerpt", UNSET)

        rating = d.pop("rating", UNSET)

        _reviewed_at = d.pop("reviewed_at", UNSET)
        reviewed_at: datetime.date | Unset
        if isinstance(_reviewed_at, Unset):
            reviewed_at = UNSET
        else:
            reviewed_at = datetime.date.fromisoformat(_reviewed_at)

        source = d.pop("source", UNSET)

        source_url = d.pop("source_url", UNSET)

        product = d.pop("product", UNSET)

        locale = d.pop("locale", UNSET)

        published = d.pop("published", UNSET)

        site_review_item = cls(
            id=id,
            site=site,
            author=author,
            excerpt=excerpt,
            rating=rating,
            reviewed_at=reviewed_at,
            source=source,
            source_url=source_url,
            product=product,
            locale=locale,
            published=published,
        )

        site_review_item.additional_properties = d
        return site_review_item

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
