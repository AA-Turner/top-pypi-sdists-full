from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.social_video import SocialVideo


T = TypeVar("T", bound="SocialVideos")


@_attrs_define
class SocialVideos:
    """
    Attributes:
        allowed (bool):
        credits_quote (int): Credits per video now; 0 when it runs on their own live AI key.
        credits_if_key_fails (int): Credits per video taken only if their own key fails and they chose to continue on
            credits in AI models; 0 = a failed key stops the video and nothing is charged.
        videos (list[SocialVideo]):
    """

    allowed: bool
    credits_quote: int
    credits_if_key_fails: int
    videos: list[SocialVideo]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        allowed = self.allowed

        credits_quote = self.credits_quote

        credits_if_key_fails = self.credits_if_key_fails

        videos = []
        for videos_item_data in self.videos:
            videos_item = videos_item_data.to_dict()
            videos.append(videos_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "allowed": allowed,
                "credits_quote": credits_quote,
                "credits_if_key_fails": credits_if_key_fails,
                "videos": videos,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.social_video import SocialVideo  # noqa: PLC0415

        d = dict(src_dict)
        allowed = d.pop("allowed")

        credits_quote = d.pop("credits_quote")

        credits_if_key_fails = d.pop("credits_if_key_fails")

        videos = []
        _videos = d.pop("videos")
        for videos_item_data in _videos:
            videos_item = SocialVideo.from_dict(videos_item_data)

            videos.append(videos_item)

        social_videos = cls(
            allowed=allowed,
            credits_quote=credits_quote,
            credits_if_key_fails=credits_if_key_fails,
            videos=videos,
        )

        social_videos.additional_properties = d
        return social_videos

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
