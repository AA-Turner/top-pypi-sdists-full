from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.store_order_messages_templates_item import StoreOrderMessagesTemplatesItem

if TYPE_CHECKING:
    from ..models.store_order_message import StoreOrderMessage


T = TypeVar("T", bound="StoreOrderMessages")


@_attrs_define
class StoreOrderMessages:
    """
    Attributes:
        ref (str):
        templates (list[StoreOrderMessagesTemplatesItem]): The approved kinds `sendStoreOrderUpdate` accepts.
        messages (list[StoreOrderMessage]):
    """

    ref: str
    templates: list[StoreOrderMessagesTemplatesItem]
    messages: list[StoreOrderMessage]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        ref = self.ref

        templates = []
        for templates_item_data in self.templates:
            templates_item = templates_item_data.value
            templates.append(templates_item)

        messages = []
        for messages_item_data in self.messages:
            messages_item = messages_item_data.to_dict()
            messages.append(messages_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "ref": ref,
                "templates": templates,
                "messages": messages,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.store_order_message import StoreOrderMessage  # noqa: PLC0415

        d = dict(src_dict)
        ref = d.pop("ref")

        templates = []
        _templates = d.pop("templates")
        for templates_item_data in _templates:
            templates_item = StoreOrderMessagesTemplatesItem(templates_item_data)

            templates.append(templates_item)

        messages = []
        _messages = d.pop("messages")
        for messages_item_data in _messages:
            messages_item = StoreOrderMessage.from_dict(messages_item_data)

            messages.append(messages_item)

        store_order_messages = cls(
            ref=ref,
            templates=templates,
            messages=messages,
        )

        store_order_messages.additional_properties = d
        return store_order_messages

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
