from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.public_chat_desk_links_item_key import PublicChatDeskLinksItemKey

T = TypeVar("T", bound="PublicChatDeskLinksItem")


@_attrs_define
class PublicChatDeskLinksItem:
    """
    Attributes:
        key (PublicChatDeskLinksItemKey):
        url (str):
    """

    key: PublicChatDeskLinksItemKey
    url: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        key = self.key.value

        url = self.url

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "key": key,
                "url": url,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        key = PublicChatDeskLinksItemKey(d.pop("key"))

        url = d.pop("url")

        public_chat_desk_links_item = cls(
            key=key,
            url=url,
        )

        public_chat_desk_links_item.additional_properties = d
        return public_chat_desk_links_item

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
