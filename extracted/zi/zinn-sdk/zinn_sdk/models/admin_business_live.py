from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.admin_business_live_item import AdminBusinessLiveItem
    from ..models.admin_business_live_summary import AdminBusinessLiveSummary


T = TypeVar("T", bound="AdminBusinessLive")


@_attrs_define
class AdminBusinessLive:
    """
    Attributes:
        cursor (datetime.datetime): Send back as `since` on the next poll.
        poll_seconds (int): How long the client waits between polls.
        feed (list[AdminBusinessLiveItem]):
        summary (AdminBusinessLiveSummary | Unset):
    """

    cursor: datetime.datetime
    poll_seconds: int
    feed: list[AdminBusinessLiveItem]
    summary: AdminBusinessLiveSummary | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        cursor = self.cursor.isoformat()

        poll_seconds = self.poll_seconds

        feed = []
        for feed_item_data in self.feed:
            feed_item = feed_item_data.to_dict()
            feed.append(feed_item)

        summary: dict[str, Any] | Unset = UNSET
        if not isinstance(self.summary, Unset):
            summary = self.summary.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "cursor": cursor,
                "poll_seconds": poll_seconds,
                "feed": feed,
            }
        )
        if summary is not UNSET:
            field_dict["summary"] = summary

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.admin_business_live_item import AdminBusinessLiveItem  # noqa: PLC0415
        from ..models.admin_business_live_summary import AdminBusinessLiveSummary  # noqa: PLC0415

        d = dict(src_dict)
        cursor = datetime.datetime.fromisoformat(d.pop("cursor"))

        poll_seconds = d.pop("poll_seconds")

        feed = []
        _feed = d.pop("feed")
        for feed_item_data in _feed:
            feed_item = AdminBusinessLiveItem.from_dict(feed_item_data)

            feed.append(feed_item)

        _summary = d.pop("summary", UNSET)
        summary: AdminBusinessLiveSummary | Unset
        if isinstance(_summary, Unset):
            summary = UNSET
        else:
            summary = AdminBusinessLiveSummary.from_dict(_summary)

        admin_business_live = cls(
            cursor=cursor,
            poll_seconds=poll_seconds,
            feed=feed,
            summary=summary,
        )

        admin_business_live.additional_properties = d
        return admin_business_live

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
