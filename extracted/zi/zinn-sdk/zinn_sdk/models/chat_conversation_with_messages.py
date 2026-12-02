from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.chat_conversation_state import ChatConversationState

if TYPE_CHECKING:
    from ..models.chat_message import ChatMessage


T = TypeVar("T", bound="ChatConversationWithMessages")


@_attrs_define
class ChatConversationWithMessages:
    """
    Attributes:
        id (UUID):
        widget_id (UUID):
        state (ChatConversationState):
        visitor_name (str):
        visitor_email (str):
        page_url (str):
        page_title (str):
        referrer (str):
        country (str): Two-letter country, resolved at our edge from the connection. The visitor's IP address itself is
            never stored.
        locale (str):
        assigned_operator (str):
        cursor (int):
        started_at (datetime.datetime):
        last_message_at (datetime.datetime):
        messages (list[ChatMessage]):
    """

    id: UUID
    widget_id: UUID
    state: ChatConversationState
    visitor_name: str
    visitor_email: str
    page_url: str
    page_title: str
    referrer: str
    country: str
    locale: str
    assigned_operator: str
    cursor: int
    started_at: datetime.datetime
    last_message_at: datetime.datetime
    messages: list[ChatMessage]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        widget_id = str(self.widget_id)

        state = self.state.value

        visitor_name = self.visitor_name

        visitor_email = self.visitor_email

        page_url = self.page_url

        page_title = self.page_title

        referrer = self.referrer

        country = self.country

        locale = self.locale

        assigned_operator = self.assigned_operator

        cursor = self.cursor

        started_at = self.started_at.isoformat()

        last_message_at = self.last_message_at.isoformat()

        messages = []
        for messages_item_data in self.messages:
            messages_item = messages_item_data.to_dict()
            messages.append(messages_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "widget_id": widget_id,
                "state": state,
                "visitor_name": visitor_name,
                "visitor_email": visitor_email,
                "page_url": page_url,
                "page_title": page_title,
                "referrer": referrer,
                "country": country,
                "locale": locale,
                "assigned_operator": assigned_operator,
                "cursor": cursor,
                "started_at": started_at,
                "last_message_at": last_message_at,
                "messages": messages,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.chat_message import ChatMessage  # noqa: PLC0415

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        widget_id = UUID(d.pop("widget_id"))

        state = ChatConversationState(d.pop("state"))

        visitor_name = d.pop("visitor_name")

        visitor_email = d.pop("visitor_email")

        page_url = d.pop("page_url")

        page_title = d.pop("page_title")

        referrer = d.pop("referrer")

        country = d.pop("country")

        locale = d.pop("locale")

        assigned_operator = d.pop("assigned_operator")

        cursor = d.pop("cursor")

        started_at = datetime.datetime.fromisoformat(d.pop("started_at"))

        last_message_at = datetime.datetime.fromisoformat(d.pop("last_message_at"))

        messages = []
        _messages = d.pop("messages")
        for messages_item_data in _messages:
            messages_item = ChatMessage.from_dict(messages_item_data)

            messages.append(messages_item)

        chat_conversation_with_messages = cls(
            id=id,
            widget_id=widget_id,
            state=state,
            visitor_name=visitor_name,
            visitor_email=visitor_email,
            page_url=page_url,
            page_title=page_title,
            referrer=referrer,
            country=country,
            locale=locale,
            assigned_operator=assigned_operator,
            cursor=cursor,
            started_at=started_at,
            last_message_at=last_message_at,
            messages=messages,
        )

        chat_conversation_with_messages.additional_properties = d
        return chat_conversation_with_messages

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
