from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.social_video_timeline_type_0_scenes_item import SocialVideoTimelineType0ScenesItem


T = TypeVar("T", bound="SocialVideoTimelineType0")


@_attrs_define
class SocialVideoTimelineType0:
    """The script as the timeline editor shows it, once written; null before.

    Attributes:
        title (str):
        cta (str):
        scenes (list[SocialVideoTimelineType0ScenesItem]):
    """

    title: str
    cta: str
    scenes: list[SocialVideoTimelineType0ScenesItem]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        title = self.title

        cta = self.cta

        scenes = []
        for scenes_item_data in self.scenes:
            scenes_item = scenes_item_data.to_dict()
            scenes.append(scenes_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "title": title,
                "cta": cta,
                "scenes": scenes,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.social_video_timeline_type_0_scenes_item import SocialVideoTimelineType0ScenesItem  # noqa: PLC0415

        d = dict(src_dict)
        title = d.pop("title")

        cta = d.pop("cta")

        scenes = []
        _scenes = d.pop("scenes")
        for scenes_item_data in _scenes:
            scenes_item = SocialVideoTimelineType0ScenesItem.from_dict(scenes_item_data)

            scenes.append(scenes_item)

        social_video_timeline_type_0 = cls(
            title=title,
            cta=cta,
            scenes=scenes,
        )

        social_video_timeline_type_0.additional_properties = d
        return social_video_timeline_type_0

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
