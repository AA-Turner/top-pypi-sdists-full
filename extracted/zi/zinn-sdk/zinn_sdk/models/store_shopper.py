from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.store_shopper_consents_item import StoreShopperConsentsItem
    from ..models.store_shopper_messages_item import StoreShopperMessagesItem


T = TypeVar("T", bound="StoreShopper")


@_attrs_define
class StoreShopper:
    """
    Attributes:
        phone (str):
        consents (list[StoreShopperConsentsItem]):
        messages (list[StoreShopperMessagesItem]):
    """

    phone: str
    consents: list[StoreShopperConsentsItem]
    messages: list[StoreShopperMessagesItem]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        phone = self.phone

        consents = []
        for consents_item_data in self.consents:
            consents_item = consents_item_data.to_dict()
            consents.append(consents_item)

        messages = []
        for messages_item_data in self.messages:
            messages_item = messages_item_data.to_dict()
            messages.append(messages_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "phone": phone,
                "consents": consents,
                "messages": messages,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.store_shopper_consents_item import StoreShopperConsentsItem  # noqa: PLC0415
        from ..models.store_shopper_messages_item import StoreShopperMessagesItem  # noqa: PLC0415

        d = dict(src_dict)
        phone = d.pop("phone")

        consents = []
        _consents = d.pop("consents")
        for consents_item_data in _consents:
            consents_item = StoreShopperConsentsItem.from_dict(consents_item_data)

            consents.append(consents_item)

        messages = []
        _messages = d.pop("messages")
        for messages_item_data in _messages:
            messages_item = StoreShopperMessagesItem.from_dict(messages_item_data)

            messages.append(messages_item)

        store_shopper = cls(
            phone=phone,
            consents=consents,
            messages=messages,
        )

        store_shopper.additional_properties = d
        return store_shopper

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
