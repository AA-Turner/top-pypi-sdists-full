from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.social_bio_analytics_blocks_item import SocialBioAnalyticsBlocksItem


T = TypeVar("T", bound="SocialBioAnalytics")


@_attrs_define
class SocialBioAnalytics:
    """
    Attributes:
        days (int):
        total (int):
        blocks (list[SocialBioAnalyticsBlocksItem]):
    """

    days: int
    total: int
    blocks: list[SocialBioAnalyticsBlocksItem]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        days = self.days

        total = self.total

        blocks = []
        for blocks_item_data in self.blocks:
            blocks_item = blocks_item_data.to_dict()
            blocks.append(blocks_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "days": days,
                "total": total,
                "blocks": blocks,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.social_bio_analytics_blocks_item import SocialBioAnalyticsBlocksItem  # noqa: PLC0415

        d = dict(src_dict)
        days = d.pop("days")

        total = d.pop("total")

        blocks = []
        _blocks = d.pop("blocks")
        for blocks_item_data in _blocks:
            blocks_item = SocialBioAnalyticsBlocksItem.from_dict(blocks_item_data)

            blocks.append(blocks_item)

        social_bio_analytics = cls(
            days=days,
            total=total,
            blocks=blocks,
        )

        social_bio_analytics.additional_properties = d
        return social_bio_analytics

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
