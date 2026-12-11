from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="ZinnHubDirectPublishOrderRequestLinksItem")


@_attrs_define
class ZinnHubDirectPublishOrderRequestLinksItem:
    """
    Attributes:
        url (str):
        anchor (str):
    """

    url: str
    anchor: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        url = self.url

        anchor = self.anchor

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "url": url,
                "anchor": anchor,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        url = d.pop("url")

        anchor = d.pop("anchor")

        zinn_hub_direct_publish_order_request_links_item = cls(
            url=url,
            anchor=anchor,
        )

        zinn_hub_direct_publish_order_request_links_item.additional_properties = d
        return zinn_hub_direct_publish_order_request_links_item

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
