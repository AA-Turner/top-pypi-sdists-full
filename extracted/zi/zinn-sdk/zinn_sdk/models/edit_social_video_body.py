from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.edit_social_video_body_scenes_item import EditSocialVideoBodyScenesItem


T = TypeVar("T", bound="EditSocialVideoBody")


@_attrs_define
class EditSocialVideoBody:
    """
    Attributes:
        title (str):
        scenes (list[EditSocialVideoBodyScenesItem]):
        org_id (UUID | Unset):
        cta (str | Unset):
        subtitles (str | Unset): Absent = keep the clip's subtitles; blank = none; else another shipped language
            (`SUBTITLES_LOCALE`, `SUBTITLES_SAME_LANGUAGE`).
    """

    title: str
    scenes: list[EditSocialVideoBodyScenesItem]
    org_id: UUID | Unset = UNSET
    cta: str | Unset = UNSET
    subtitles: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        title = self.title

        scenes = []
        for scenes_item_data in self.scenes:
            scenes_item = scenes_item_data.to_dict()
            scenes.append(scenes_item)

        org_id: str | Unset = UNSET
        if not isinstance(self.org_id, Unset):
            org_id = str(self.org_id)

        cta = self.cta

        subtitles = self.subtitles

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "title": title,
                "scenes": scenes,
            }
        )
        if org_id is not UNSET:
            field_dict["org_id"] = org_id
        if cta is not UNSET:
            field_dict["cta"] = cta
        if subtitles is not UNSET:
            field_dict["subtitles"] = subtitles

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.edit_social_video_body_scenes_item import EditSocialVideoBodyScenesItem  # noqa: PLC0415

        d = dict(src_dict)
        title = d.pop("title")

        scenes = []
        _scenes = d.pop("scenes")
        for scenes_item_data in _scenes:
            scenes_item = EditSocialVideoBodyScenesItem.from_dict(scenes_item_data)

            scenes.append(scenes_item)

        _org_id = d.pop("org_id", UNSET)
        org_id: UUID | Unset
        if isinstance(_org_id, Unset):
            org_id = UNSET
        else:
            org_id = UUID(_org_id)

        cta = d.pop("cta", UNSET)

        subtitles = d.pop("subtitles", UNSET)

        edit_social_video_body = cls(
            title=title,
            scenes=scenes,
            org_id=org_id,
            cta=cta,
            subtitles=subtitles,
        )

        edit_social_video_body.additional_properties = d
        return edit_social_video_body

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
