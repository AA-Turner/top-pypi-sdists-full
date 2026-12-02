from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.store_shopper_consents_item_channel import StoreShopperConsentsItemChannel
from ..models.store_shopper_consents_item_purpose import StoreShopperConsentsItemPurpose

T = TypeVar("T", bound="StoreShopperConsentsItem")


@_attrs_define
class StoreShopperConsentsItem:
    """
    Attributes:
        channel (StoreShopperConsentsItemChannel):
        purpose (StoreShopperConsentsItemPurpose):
        active (bool):
        changed_at (datetime.datetime):
    """

    channel: StoreShopperConsentsItemChannel
    purpose: StoreShopperConsentsItemPurpose
    active: bool
    changed_at: datetime.datetime
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        channel = self.channel.value

        purpose = self.purpose.value

        active = self.active

        changed_at = self.changed_at.isoformat()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "channel": channel,
                "purpose": purpose,
                "active": active,
                "changed_at": changed_at,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        channel = StoreShopperConsentsItemChannel(d.pop("channel"))

        purpose = StoreShopperConsentsItemPurpose(d.pop("purpose"))

        active = d.pop("active")

        changed_at = datetime.datetime.fromisoformat(d.pop("changed_at"))

        store_shopper_consents_item = cls(
            channel=channel,
            purpose=purpose,
            active=active,
            changed_at=changed_at,
        )

        store_shopper_consents_item.additional_properties = d
        return store_shopper_consents_item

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
