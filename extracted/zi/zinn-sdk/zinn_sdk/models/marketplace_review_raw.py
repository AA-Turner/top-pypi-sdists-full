from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.marketplace_review_raw_field_values import MarketplaceReviewRawFieldValues


T = TypeVar("T", bound="MarketplaceReviewRaw")


@_attrs_define
class MarketplaceReviewRaw:
    """What the Zinner® actually stored, envelope and all.

    Attributes:
        title (str):
        summary (str):
        slug (str):
        field_values (MarketplaceReviewRawFieldValues): `{field_key: {v, ver}}` — the docs/83 §5 envelope, unrendered.
        schema_version (int):
    """

    title: str
    summary: str
    slug: str
    field_values: MarketplaceReviewRawFieldValues
    schema_version: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        title = self.title

        summary = self.summary

        slug = self.slug

        field_values = self.field_values.to_dict()

        schema_version = self.schema_version

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "title": title,
                "summary": summary,
                "slug": slug,
                "field_values": field_values,
                "schema_version": schema_version,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.marketplace_review_raw_field_values import MarketplaceReviewRawFieldValues  # noqa: PLC0415

        d = dict(src_dict)
        title = d.pop("title")

        summary = d.pop("summary")

        slug = d.pop("slug")

        field_values = MarketplaceReviewRawFieldValues.from_dict(d.pop("field_values"))

        schema_version = d.pop("schema_version")

        marketplace_review_raw = cls(
            title=title,
            summary=summary,
            slug=slug,
            field_values=field_values,
            schema_version=schema_version,
        )

        marketplace_review_raw.additional_properties = d
        return marketplace_review_raw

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
