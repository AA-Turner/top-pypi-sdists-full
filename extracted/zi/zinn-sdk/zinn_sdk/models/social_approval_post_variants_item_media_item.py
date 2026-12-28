from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="SocialApprovalPostVariantsItemMediaItem")


@_attrs_define
class SocialApprovalPostVariantsItemMediaItem:
    """
    Attributes:
        id (UUID):
        content_type (str):
        alt_text (str):
        url (str):
    """

    id: UUID
    content_type: str
    alt_text: str
    url: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        content_type = self.content_type

        alt_text = self.alt_text

        url = self.url

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "content_type": content_type,
                "alt_text": alt_text,
                "url": url,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        content_type = d.pop("content_type")

        alt_text = d.pop("alt_text")

        url = d.pop("url")

        social_approval_post_variants_item_media_item = cls(
            id=id,
            content_type=content_type,
            alt_text=alt_text,
            url=url,
        )

        social_approval_post_variants_item_media_item.additional_properties = d
        return social_approval_post_variants_item_media_item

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
