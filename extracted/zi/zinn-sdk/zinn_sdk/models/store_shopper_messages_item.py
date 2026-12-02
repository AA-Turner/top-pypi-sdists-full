from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.store_shopper_messages_item_channel import StoreShopperMessagesItemChannel

T = TypeVar("T", bound="StoreShopperMessagesItem")


@_attrs_define
class StoreShopperMessagesItem:
    """
    Attributes:
        kind (str): The event kind, e.g. order_received, order_shipped.
        ref (str):
        order_number (str):
        channel (StoreShopperMessagesItemChannel):
        locale (str): The language the text went out in.
        sent_at (datetime.datetime):
    """

    kind: str
    ref: str
    order_number: str
    channel: StoreShopperMessagesItemChannel
    locale: str
    sent_at: datetime.datetime
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        kind = self.kind

        ref = self.ref

        order_number = self.order_number

        channel = self.channel.value

        locale = self.locale

        sent_at = self.sent_at.isoformat()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "kind": kind,
                "ref": ref,
                "order_number": order_number,
                "channel": channel,
                "locale": locale,
                "sent_at": sent_at,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        kind = d.pop("kind")

        ref = d.pop("ref")

        order_number = d.pop("order_number")

        channel = StoreShopperMessagesItemChannel(d.pop("channel"))

        locale = d.pop("locale")

        sent_at = datetime.datetime.fromisoformat(d.pop("sent_at"))

        store_shopper_messages_item = cls(
            kind=kind,
            ref=ref,
            order_number=order_number,
            channel=channel,
            locale=locale,
            sent_at=sent_at,
        )

        store_shopper_messages_item.additional_properties = d
        return store_shopper_messages_item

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
