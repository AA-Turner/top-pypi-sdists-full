from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.chat_conversation_state import ChatConversationState

if TYPE_CHECKING:
    from ..models.admin_live_chat_ad_source import AdminLiveChatAdSource
    from ..models.admin_live_chat_detail_visitor import AdminLiveChatDetailVisitor
    from ..models.admin_live_chat_ticket import AdminLiveChatTicket
    from ..models.chat_message import ChatMessage


T = TypeVar("T", bound="AdminLiveChatDetail")


@_attrs_define
class AdminLiveChatDetail:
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
        ai_answering (bool): True while the AI assistant is still answering — state `ai`, or `waiting` (a person was
            asked and none has replied or taken the chat yet).
        ticket (AdminLiveChatTicket | None): The support ticket this chat filed ("Submit a ticket"), or `null`. While it
            is set, every later visitor message is also a customer message on the ticket (docs/595 §11b).
        ad_source (AdminLiveChatAdSource): Where the visitor came from, derived once
            (`tenancy.attribution.derive_channel`): a utm source wins; a Google/Microsoft/Meta/TikTok click id alone means
            that network's paid traffic; else the referring host; empty strings when nothing was captured.
        last_message (ChatMessage | None):
        messages (list[ChatMessage]):
        visitor (AdminLiveChatDetailVisitor): What we already know about the visitor by the e-mail they gave (V1's
            identity line): a platform account (a hint for staff, it grants nothing) and earlier support tickets, newest
            first.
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
    ai_answering: bool
    ticket: AdminLiveChatTicket | None
    ad_source: AdminLiveChatAdSource
    last_message: ChatMessage | None
    messages: list[ChatMessage]
    visitor: AdminLiveChatDetailVisitor
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.admin_live_chat_ticket import AdminLiveChatTicket  # noqa: PLC0415
        from ..models.chat_message import ChatMessage  # noqa: PLC0415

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

        ai_answering = self.ai_answering

        ticket: dict[str, Any] | None
        if isinstance(self.ticket, AdminLiveChatTicket):
            ticket = self.ticket.to_dict()
        else:
            ticket = self.ticket

        ad_source = self.ad_source.to_dict()

        last_message: dict[str, Any] | None
        if isinstance(self.last_message, ChatMessage):
            last_message = self.last_message.to_dict()
        else:
            last_message = self.last_message

        messages = []
        for messages_item_data in self.messages:
            messages_item = messages_item_data.to_dict()
            messages.append(messages_item)

        visitor = self.visitor.to_dict()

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
                "ai_answering": ai_answering,
                "ticket": ticket,
                "ad_source": ad_source,
                "last_message": last_message,
                "messages": messages,
                "visitor": visitor,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.admin_live_chat_ad_source import AdminLiveChatAdSource  # noqa: PLC0415
        from ..models.admin_live_chat_detail_visitor import AdminLiveChatDetailVisitor  # noqa: PLC0415
        from ..models.admin_live_chat_ticket import AdminLiveChatTicket  # noqa: PLC0415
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

        ai_answering = d.pop("ai_answering")

        def _parse_ticket(data: object) -> AdminLiveChatTicket | None:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                ticket_type_0 = AdminLiveChatTicket.from_dict(data)

                return ticket_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(AdminLiveChatTicket | None, data)

        ticket = _parse_ticket(d.pop("ticket"))

        ad_source = AdminLiveChatAdSource.from_dict(d.pop("ad_source"))

        def _parse_last_message(data: object) -> ChatMessage | None:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                last_message_type_1 = ChatMessage.from_dict(data)

                return last_message_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(ChatMessage | None, data)

        last_message = _parse_last_message(d.pop("last_message"))

        messages = []
        _messages = d.pop("messages")
        for messages_item_data in _messages:
            messages_item = ChatMessage.from_dict(messages_item_data)

            messages.append(messages_item)

        visitor = AdminLiveChatDetailVisitor.from_dict(d.pop("visitor"))

        admin_live_chat_detail = cls(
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
            ai_answering=ai_answering,
            ticket=ticket,
            ad_source=ad_source,
            last_message=last_message,
            messages=messages,
            visitor=visitor,
        )

        admin_live_chat_detail.additional_properties = d
        return admin_live_chat_detail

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
