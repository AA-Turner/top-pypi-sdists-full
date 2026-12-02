from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.stored_video import StoredVideo


T = TypeVar("T", bound="StoredVideoList")


@_attrs_define
class StoredVideoList:
    """
    Attributes:
        videos (list[StoredVideo]):
        connected (bool): `false` when the organisation has no account connected for this service: the list is then
            empty and the remedy is the Connections screen. `true` when an account is connected, so an empty list really
            means nothing is there (P6e-076; a 200, never a 503, because nothing is unavailable).
    """

    videos: list[StoredVideo]
    connected: bool
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        videos = []
        for videos_item_data in self.videos:
            videos_item = videos_item_data.to_dict()
            videos.append(videos_item)

        connected = self.connected

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "videos": videos,
                "connected": connected,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.stored_video import StoredVideo  # noqa: PLC0415

        d = dict(src_dict)
        videos = []
        _videos = d.pop("videos")
        for videos_item_data in _videos:
            videos_item = StoredVideo.from_dict(videos_item_data)

            videos.append(videos_item)

        connected = d.pop("connected")

        stored_video_list = cls(
            videos=videos,
            connected=connected,
        )

        stored_video_list.additional_properties = d
        return stored_video_list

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
