from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="SocialAnalyticsByChannelItem")


@_attrs_define
class SocialAnalyticsByChannelItem:
    """
    Attributes:
        likes (int | None):
        comments (int | None):
        shares (int | None):
        quotes (int | None):
        views (int | None):
        channel (str):
        published (int):
        failed (int):
        clicks (int):
    """

    likes: int | None
    comments: int | None
    shares: int | None
    quotes: int | None
    views: int | None
    channel: str
    published: int
    failed: int
    clicks: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        likes: int | None
        likes = self.likes

        comments: int | None
        comments = self.comments

        shares: int | None
        shares = self.shares

        quotes: int | None
        quotes = self.quotes

        views: int | None
        views = self.views

        channel = self.channel

        published = self.published

        failed = self.failed

        clicks = self.clicks

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "likes": likes,
                "comments": comments,
                "shares": shares,
                "quotes": quotes,
                "views": views,
                "channel": channel,
                "published": published,
                "failed": failed,
                "clicks": clicks,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)

        def _parse_likes(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        likes = _parse_likes(d.pop("likes"))

        def _parse_comments(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        comments = _parse_comments(d.pop("comments"))

        def _parse_shares(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        shares = _parse_shares(d.pop("shares"))

        def _parse_quotes(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        quotes = _parse_quotes(d.pop("quotes"))

        def _parse_views(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        views = _parse_views(d.pop("views"))

        channel = d.pop("channel")

        published = d.pop("published")

        failed = d.pop("failed")

        clicks = d.pop("clicks")

        social_analytics_by_channel_item = cls(
            likes=likes,
            comments=comments,
            shares=shares,
            quotes=quotes,
            views=views,
            channel=channel,
            published=published,
            failed=failed,
            clicks=clicks,
        )

        social_analytics_by_channel_item.additional_properties = d
        return social_analytics_by_channel_item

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
