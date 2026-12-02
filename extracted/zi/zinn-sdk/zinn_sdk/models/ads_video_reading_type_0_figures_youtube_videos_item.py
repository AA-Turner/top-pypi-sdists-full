from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="AdsVideoReadingType0FiguresYoutubeVideosItem")


@_attrs_define
class AdsVideoReadingType0FiguresYoutubeVideosItem:
    """
    Attributes:
        video_id (str):
        title (str):
        channel_id (str):
        own (bool): The video is on the channel saved on the connection.
        link_status (str): Google's data link status (REQUESTED, PENDING_APPROVAL, ENABLED, …); empty when not linked.
    """

    video_id: str
    title: str
    channel_id: str
    own: bool
    link_status: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        video_id = self.video_id

        title = self.title

        channel_id = self.channel_id

        own = self.own

        link_status = self.link_status

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "video_id": video_id,
                "title": title,
                "channel_id": channel_id,
                "own": own,
                "link_status": link_status,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        video_id = d.pop("video_id")

        title = d.pop("title")

        channel_id = d.pop("channel_id")

        own = d.pop("own")

        link_status = d.pop("link_status")

        ads_video_reading_type_0_figures_youtube_videos_item = cls(
            video_id=video_id,
            title=title,
            channel_id=channel_id,
            own=own,
            link_status=link_status,
        )

        ads_video_reading_type_0_figures_youtube_videos_item.additional_properties = d
        return ads_video_reading_type_0_figures_youtube_videos_item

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
