from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.brand_mention import BrandMention


T = TypeVar("T", bound="BrandMentionPage")


@_attrs_define
class BrandMentionPage:
    """
    Attributes:
        mentions (list[BrandMention]):
        total (int): How many stored mentions match, of which `mentions` is one page. A page alone reads as complete;
            `total` is what lets a screen say "showing 50 of 312".
        limit (int):
        offset (int):
    """

    mentions: list[BrandMention]
    total: int
    limit: int
    offset: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        mentions = []
        for mentions_item_data in self.mentions:
            mentions_item = mentions_item_data.to_dict()
            mentions.append(mentions_item)

        total = self.total

        limit = self.limit

        offset = self.offset

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "mentions": mentions,
                "total": total,
                "limit": limit,
                "offset": offset,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.brand_mention import BrandMention  # noqa: PLC0415

        d = dict(src_dict)
        mentions = []
        _mentions = d.pop("mentions")
        for mentions_item_data in _mentions:
            mentions_item = BrandMention.from_dict(mentions_item_data)

            mentions.append(mentions_item)

        total = d.pop("total")

        limit = d.pop("limit")

        offset = d.pop("offset")

        brand_mention_page = cls(
            mentions=mentions,
            total=total,
            limit=limit,
            offset=offset,
        )

        brand_mention_page.additional_properties = d
        return brand_mention_page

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
