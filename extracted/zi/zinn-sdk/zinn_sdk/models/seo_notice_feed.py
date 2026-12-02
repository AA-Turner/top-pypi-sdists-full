from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.seo_notice import SeoNotice


T = TypeVar("T", bound="SeoNoticeFeed")


@_attrs_define
class SeoNoticeFeed:
    """
    Attributes:
        locale (str): The language the copy is in.
        unread (int): Notices this site has not dismissed (the menu bubble).
        items (list[SeoNotice]):
    """

    locale: str
    unread: int
    items: list[SeoNotice]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        locale = self.locale

        unread = self.unread

        items = []
        for items_item_data in self.items:
            items_item = items_item_data.to_dict()
            items.append(items_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "locale": locale,
                "unread": unread,
                "items": items,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.seo_notice import SeoNotice  # noqa: PLC0415

        d = dict(src_dict)
        locale = d.pop("locale")

        unread = d.pop("unread")

        items = []
        _items = d.pop("items")
        for items_item_data in _items:
            items_item = SeoNotice.from_dict(items_item_data)

            items.append(items_item)

        seo_notice_feed = cls(
            locale=locale,
            unread=unread,
            items=items,
        )

        seo_notice_feed.additional_properties = d
        return seo_notice_feed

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
