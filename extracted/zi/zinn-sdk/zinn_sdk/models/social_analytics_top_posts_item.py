from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="SocialAnalyticsTopPostsItem")


@_attrs_define
class SocialAnalyticsTopPostsItem:
    """
    Attributes:
        likes (int | None):
        comments (int | None):
        shares (int | None):
        quotes (int | None):
        views (int | None):
        post_id (UUID):
        channel (str):
        text (str):
        remote_url (str):
        link (str): The post's own target URL, empty when it has none.
        posted_at (datetime.datetime | None):
        clicks (int):
        score (int):
    """

    likes: int | None
    comments: int | None
    shares: int | None
    quotes: int | None
    views: int | None
    post_id: UUID
    channel: str
    text: str
    remote_url: str
    link: str
    posted_at: datetime.datetime | None
    clicks: int
    score: int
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

        post_id = str(self.post_id)

        channel = self.channel

        text = self.text

        remote_url = self.remote_url

        link = self.link

        posted_at: None | str
        if isinstance(self.posted_at, datetime.datetime):
            posted_at = self.posted_at.isoformat()
        else:
            posted_at = self.posted_at

        clicks = self.clicks

        score = self.score

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "likes": likes,
                "comments": comments,
                "shares": shares,
                "quotes": quotes,
                "views": views,
                "post_id": post_id,
                "channel": channel,
                "text": text,
                "remote_url": remote_url,
                "link": link,
                "posted_at": posted_at,
                "clicks": clicks,
                "score": score,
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

        post_id = UUID(d.pop("post_id"))

        channel = d.pop("channel")

        text = d.pop("text")

        remote_url = d.pop("remote_url")

        link = d.pop("link")

        def _parse_posted_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                posted_at_type_0 = datetime.datetime.fromisoformat(data)

                return posted_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        posted_at = _parse_posted_at(d.pop("posted_at"))

        clicks = d.pop("clicks")

        score = d.pop("score")

        social_analytics_top_posts_item = cls(
            likes=likes,
            comments=comments,
            shares=shares,
            quotes=quotes,
            views=views,
            post_id=post_id,
            channel=channel,
            text=text,
            remote_url=remote_url,
            link=link,
            posted_at=posted_at,
            clicks=clicks,
            score=score,
        )

        social_analytics_top_posts_item.additional_properties = d
        return social_analytics_top_posts_item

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
