from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.public_chat_thread_state import PublicChatThreadState

if TYPE_CHECKING:
    from ..models.chat_message import ChatMessage


T = TypeVar("T", bound="PublicChatTicketCreated")


@_attrs_define
class PublicChatTicketCreated:
    """
    Attributes:
        state (PublicChatThreadState):
        cursor (int):
        poll_after_ms (int): How long the widget should wait before asking again. Decided by the SERVER on every
            response, because a cadence baked into the widget is cached on somebody else's site behind somebody else's CDN
            and could never be changed.
        messages (list[ChatMessage]):
        reference (str): The ticket's public reference (`ZT-XXXXXX`), also e-mailed to the visitor.
    """

    state: PublicChatThreadState
    cursor: int
    poll_after_ms: int
    messages: list[ChatMessage]
    reference: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        state = self.state.value

        cursor = self.cursor

        poll_after_ms = self.poll_after_ms

        messages = []
        for messages_item_data in self.messages:
            messages_item = messages_item_data.to_dict()
            messages.append(messages_item)

        reference = self.reference

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "state": state,
                "cursor": cursor,
                "poll_after_ms": poll_after_ms,
                "messages": messages,
                "reference": reference,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.chat_message import ChatMessage  # noqa: PLC0415

        d = dict(src_dict)
        state = PublicChatThreadState(d.pop("state"))

        cursor = d.pop("cursor")

        poll_after_ms = d.pop("poll_after_ms")

        messages = []
        _messages = d.pop("messages")
        for messages_item_data in _messages:
            messages_item = ChatMessage.from_dict(messages_item_data)

            messages.append(messages_item)

        reference = d.pop("reference")

        public_chat_ticket_created = cls(
            state=state,
            cursor=cursor,
            poll_after_ms=poll_after_ms,
            messages=messages,
            reference=reference,
        )

        public_chat_ticket_created.additional_properties = d
        return public_chat_ticket_created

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
