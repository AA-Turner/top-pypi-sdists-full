from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="SocialCalendarItemCoverType0")


@_attrs_define
class SocialCalendarItemCoverType0:
    """The first image or video the channel shows, for the feed preview (row 10); null with no media.

    Attributes:
        url (str):
        content_type (str):
        alt_text (str):
    """

    url: str
    content_type: str
    alt_text: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        url = self.url

        content_type = self.content_type

        alt_text = self.alt_text

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "url": url,
                "content_type": content_type,
                "alt_text": alt_text,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        url = d.pop("url")

        content_type = d.pop("content_type")

        alt_text = d.pop("alt_text")

        social_calendar_item_cover_type_0 = cls(
            url=url,
            content_type=content_type,
            alt_text=alt_text,
        )

        social_calendar_item_cover_type_0.additional_properties = d
        return social_calendar_item_cover_type_0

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
