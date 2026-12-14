from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.social_analytics_by_channel_item import SocialAnalyticsByChannelItem
    from ..models.social_analytics_top_posts_item import SocialAnalyticsTopPostsItem
    from ..models.social_analytics_totals import SocialAnalyticsTotals


T = TypeVar("T", bound="SocialAnalytics")


@_attrs_define
class SocialAnalytics:
    """
    Attributes:
        days (int):
        totals (SocialAnalyticsTotals):
        by_channel (list[SocialAnalyticsByChannelItem]):
        top_posts (list[SocialAnalyticsTopPostsItem]):
    """

    days: int
    totals: SocialAnalyticsTotals
    by_channel: list[SocialAnalyticsByChannelItem]
    top_posts: list[SocialAnalyticsTopPostsItem]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        days = self.days

        totals = self.totals.to_dict()

        by_channel = []
        for by_channel_item_data in self.by_channel:
            by_channel_item = by_channel_item_data.to_dict()
            by_channel.append(by_channel_item)

        top_posts = []
        for top_posts_item_data in self.top_posts:
            top_posts_item = top_posts_item_data.to_dict()
            top_posts.append(top_posts_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "days": days,
                "totals": totals,
                "by_channel": by_channel,
                "top_posts": top_posts,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.social_analytics_by_channel_item import SocialAnalyticsByChannelItem  # noqa: PLC0415
        from ..models.social_analytics_top_posts_item import SocialAnalyticsTopPostsItem  # noqa: PLC0415
        from ..models.social_analytics_totals import SocialAnalyticsTotals  # noqa: PLC0415

        d = dict(src_dict)
        days = d.pop("days")

        totals = SocialAnalyticsTotals.from_dict(d.pop("totals"))

        by_channel = []
        _by_channel = d.pop("by_channel")
        for by_channel_item_data in _by_channel:
            by_channel_item = SocialAnalyticsByChannelItem.from_dict(by_channel_item_data)

            by_channel.append(by_channel_item)

        top_posts = []
        _top_posts = d.pop("top_posts")
        for top_posts_item_data in _top_posts:
            top_posts_item = SocialAnalyticsTopPostsItem.from_dict(top_posts_item_data)

            top_posts.append(top_posts_item)

        social_analytics = cls(
            days=days,
            totals=totals,
            by_channel=by_channel,
            top_posts=top_posts,
        )

        social_analytics.additional_properties = d
        return social_analytics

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
