from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.social_competitor_series_item import SocialCompetitorSeriesItem


T = TypeVar("T", bound="SocialCompetitor")


@_attrs_define
class SocialCompetitor:
    """
    Attributes:
        id (UUID):
        channel (str): bluesky or mastodon.
        handle (str):
        own (bool): The workspace's own account.
        display_name (str):
        url (str):
        followers (int | None):
        following (int | None):
        posts (int | None):
        growth_7d (int | None): Followers gained over 7 days; null until two readings exist.
        growth_30d (int | None):
        posts_per_week (float | None):
        series (list[SocialCompetitorSeriesItem]):
        fetched_at (datetime.datetime | None):
        error (None | str): The last read's failure code, or null.
    """

    id: UUID
    channel: str
    handle: str
    own: bool
    display_name: str
    url: str
    followers: int | None
    following: int | None
    posts: int | None
    growth_7d: int | None
    growth_30d: int | None
    posts_per_week: float | None
    series: list[SocialCompetitorSeriesItem]
    fetched_at: datetime.datetime | None
    error: None | str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        channel = self.channel

        handle = self.handle

        own = self.own

        display_name = self.display_name

        url = self.url

        followers: int | None
        followers = self.followers

        following: int | None
        following = self.following

        posts: int | None
        posts = self.posts

        growth_7d: int | None
        growth_7d = self.growth_7d

        growth_30d: int | None
        growth_30d = self.growth_30d

        posts_per_week: float | None
        posts_per_week = self.posts_per_week

        series = []
        for series_item_data in self.series:
            series_item = series_item_data.to_dict()
            series.append(series_item)

        fetched_at: None | str
        if isinstance(self.fetched_at, datetime.datetime):
            fetched_at = self.fetched_at.isoformat()
        else:
            fetched_at = self.fetched_at

        error: None | str
        error = self.error

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "channel": channel,
                "handle": handle,
                "own": own,
                "display_name": display_name,
                "url": url,
                "followers": followers,
                "following": following,
                "posts": posts,
                "growth_7d": growth_7d,
                "growth_30d": growth_30d,
                "posts_per_week": posts_per_week,
                "series": series,
                "fetched_at": fetched_at,
                "error": error,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.social_competitor_series_item import SocialCompetitorSeriesItem  # noqa: PLC0415

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        channel = d.pop("channel")

        handle = d.pop("handle")

        own = d.pop("own")

        display_name = d.pop("display_name")

        url = d.pop("url")

        def _parse_followers(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        followers = _parse_followers(d.pop("followers"))

        def _parse_following(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        following = _parse_following(d.pop("following"))

        def _parse_posts(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        posts = _parse_posts(d.pop("posts"))

        def _parse_growth_7d(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        growth_7d = _parse_growth_7d(d.pop("growth_7d"))

        def _parse_growth_30d(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        growth_30d = _parse_growth_30d(d.pop("growth_30d"))

        def _parse_posts_per_week(data: object) -> float | None:
            if data is None:
                return data
            return cast(float | None, data)

        posts_per_week = _parse_posts_per_week(d.pop("posts_per_week"))

        series = []
        _series = d.pop("series")
        for series_item_data in _series:
            series_item = SocialCompetitorSeriesItem.from_dict(series_item_data)

            series.append(series_item)

        def _parse_fetched_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                fetched_at_type_0 = datetime.datetime.fromisoformat(data)

                return fetched_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        fetched_at = _parse_fetched_at(d.pop("fetched_at"))

        def _parse_error(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        error = _parse_error(d.pop("error"))

        social_competitor = cls(
            id=id,
            channel=channel,
            handle=handle,
            own=own,
            display_name=display_name,
            url=url,
            followers=followers,
            following=following,
            posts=posts,
            growth_7d=growth_7d,
            growth_30d=growth_30d,
            posts_per_week=posts_per_week,
            series=series,
            fetched_at=fetched_at,
            error=error,
        )

        social_competitor.additional_properties = d
        return social_competitor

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
