from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.seo_how_to_shot_caption import SeoHowToShotCaption

T = TypeVar("T", bound="SeoHowToShot")


@_attrs_define
class SeoHowToShot:
    """
    Attributes:
        id (UUID):
        caption (SeoHowToShotCaption): What the picture shows, as a code the dashboard renders in the customer's
            language: open = the page as it opens; fill_press = fill in your details, then press the button; press = press
            the button.
    """

    id: UUID
    caption: SeoHowToShotCaption
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        caption = self.caption.value

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "caption": caption,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        caption = SeoHowToShotCaption(d.pop("caption"))

        seo_how_to_shot = cls(
            id=id,
            caption=caption,
        )

        seo_how_to_shot.additional_properties = d
        return seo_how_to_shot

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
