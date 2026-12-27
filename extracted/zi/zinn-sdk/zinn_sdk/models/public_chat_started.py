from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.public_chat_thread_state import PublicChatThreadState

if TYPE_CHECKING:
    from ..models.chat_message import ChatMessage


T = TypeVar("T", bound="PublicChatStarted")


@_attrs_define
class PublicChatStarted:
    """
    Attributes:
        state (PublicChatThreadState):
        email_known (bool): True when the visitor's email address is already held for this conversation, so the widget
            does not ask for it again. The address itself is never returned.
        cursor (int):
        poll_after_ms (int): How long the widget should wait before asking again. Decided by the SERVER on every
            response, because a cadence baked into the widget is cached on somebody else's site behind somebody else's CDN
            and could never be changed.
        messages (list[ChatMessage]):
        conversation_id (UUID):
        visitor_token (str): Returned ONCE and never again. A bearer secret — the only thing between one visitor and
            another's transcript on the same site — presented afterwards in `X-Zinn-Chat-Token`, never in a query string.
    """

    state: PublicChatThreadState
    email_known: bool
    cursor: int
    poll_after_ms: int
    messages: list[ChatMessage]
    conversation_id: UUID
    visitor_token: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        state = self.state.value

        email_known = self.email_known

        cursor = self.cursor

        poll_after_ms = self.poll_after_ms

        messages = []
        for messages_item_data in self.messages:
            messages_item = messages_item_data.to_dict()
            messages.append(messages_item)

        conversation_id = str(self.conversation_id)

        visitor_token = self.visitor_token

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "state": state,
                "email_known": email_known,
                "cursor": cursor,
                "poll_after_ms": poll_after_ms,
                "messages": messages,
                "conversation_id": conversation_id,
                "visitor_token": visitor_token,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.chat_message import ChatMessage  # noqa: PLC0415

        d = dict(src_dict)
        state = PublicChatThreadState(d.pop("state"))

        email_known = d.pop("email_known")

        cursor = d.pop("cursor")

        poll_after_ms = d.pop("poll_after_ms")

        messages = []
        _messages = d.pop("messages")
        for messages_item_data in _messages:
            messages_item = ChatMessage.from_dict(messages_item_data)

            messages.append(messages_item)

        conversation_id = UUID(d.pop("conversation_id"))

        visitor_token = d.pop("visitor_token")

        public_chat_started = cls(
            state=state,
            email_known=email_known,
            cursor=cursor,
            poll_after_ms=poll_after_ms,
            messages=messages,
            conversation_id=conversation_id,
            visitor_token=visitor_token,
        )

        public_chat_started.additional_properties = d
        return public_chat_started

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
