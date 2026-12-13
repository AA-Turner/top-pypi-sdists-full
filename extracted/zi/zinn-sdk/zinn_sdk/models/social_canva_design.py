from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="SocialCanvaDesign")


@_attrs_define
class SocialCanvaDesign:
    """
    Attributes:
        id (str):
        title (str):
        thumbnail_url (str): Canva's short-lived thumbnail URL; empty when it has none.
        updated_at (int): Unix seconds.
    """

    id: str
    title: str
    thumbnail_url: str
    updated_at: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = self.id

        title = self.title

        thumbnail_url = self.thumbnail_url

        updated_at = self.updated_at

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "title": title,
                "thumbnail_url": thumbnail_url,
                "updated_at": updated_at,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = d.pop("id")

        title = d.pop("title")

        thumbnail_url = d.pop("thumbnail_url")

        updated_at = d.pop("updated_at")

        social_canva_design = cls(
            id=id,
            title=title,
            thumbnail_url=thumbnail_url,
            updated_at=updated_at,
        )

        social_canva_design.additional_properties = d
        return social_canva_design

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
