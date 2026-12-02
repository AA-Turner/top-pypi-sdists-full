from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.chat_conversation_with_messages import ChatConversationWithMessages


T = TypeVar("T", bound="ChatInbox")


@_attrs_define
class ChatInbox:
    """
    Attributes:
        items (list[ChatConversationWithMessages]):
        waiting (int): How many are waiting for a human right now.
        has_more (bool): Whether more conversations exist than this page carries. Reported rather than silently
            truncated: "50 conversations" and "50 of 84" are different facts and only one of them tells the operator to go
            looking.
        poll_after_ms (int):
    """

    items: list[ChatConversationWithMessages]
    waiting: int
    has_more: bool
    poll_after_ms: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        items = []
        for items_item_data in self.items:
            items_item = items_item_data.to_dict()
            items.append(items_item)

        waiting = self.waiting

        has_more = self.has_more

        poll_after_ms = self.poll_after_ms

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "items": items,
                "waiting": waiting,
                "has_more": has_more,
                "poll_after_ms": poll_after_ms,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.chat_conversation_with_messages import ChatConversationWithMessages  # noqa: PLC0415

        d = dict(src_dict)
        items = []
        _items = d.pop("items")
        for items_item_data in _items:
            items_item = ChatConversationWithMessages.from_dict(items_item_data)

            items.append(items_item)

        waiting = d.pop("waiting")

        has_more = d.pop("has_more")

        poll_after_ms = d.pop("poll_after_ms")

        chat_inbox = cls(
            items=items,
            waiting=waiting,
            has_more=has_more,
            poll_after_ms=poll_after_ms,
        )

        chat_inbox.additional_properties = d
        return chat_inbox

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
