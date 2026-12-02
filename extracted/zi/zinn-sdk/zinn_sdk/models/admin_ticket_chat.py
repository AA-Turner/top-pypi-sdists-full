from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.admin_ticket_chat_state import AdminTicketChatState

T = TypeVar("T", bound="AdminTicketChat")


@_attrs_define
class AdminTicketChat:
    """The website chat that filed this ticket (L38, docs/595 §11b).

    Attributes:
        conversation_id (UUID):
        state (AdminTicketChatState):
        site (str): The host the chat was on.
        page_url (str):
        visitor_name (str):
        visitor_email (str):
        country (str):
        started_at (datetime.datetime | None):
        last_message_at (datetime.datetime | None):
        admin_path (str): `#/live-chats?c=<id>` in the admin console.
    """

    conversation_id: UUID
    state: AdminTicketChatState
    site: str
    page_url: str
    visitor_name: str
    visitor_email: str
    country: str
    started_at: datetime.datetime | None
    last_message_at: datetime.datetime | None
    admin_path: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        conversation_id = str(self.conversation_id)

        state = self.state.value

        site = self.site

        page_url = self.page_url

        visitor_name = self.visitor_name

        visitor_email = self.visitor_email

        country = self.country

        started_at: None | str
        if isinstance(self.started_at, datetime.datetime):
            started_at = self.started_at.isoformat()
        else:
            started_at = self.started_at

        last_message_at: None | str
        if isinstance(self.last_message_at, datetime.datetime):
            last_message_at = self.last_message_at.isoformat()
        else:
            last_message_at = self.last_message_at

        admin_path = self.admin_path

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "conversation_id": conversation_id,
                "state": state,
                "site": site,
                "page_url": page_url,
                "visitor_name": visitor_name,
                "visitor_email": visitor_email,
                "country": country,
                "started_at": started_at,
                "last_message_at": last_message_at,
                "admin_path": admin_path,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        conversation_id = UUID(d.pop("conversation_id"))

        state = AdminTicketChatState(d.pop("state"))

        site = d.pop("site")

        page_url = d.pop("page_url")

        visitor_name = d.pop("visitor_name")

        visitor_email = d.pop("visitor_email")

        country = d.pop("country")

        def _parse_started_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                started_at_type_0 = datetime.datetime.fromisoformat(data)

                return started_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        started_at = _parse_started_at(d.pop("started_at"))

        def _parse_last_message_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                last_message_at_type_0 = datetime.datetime.fromisoformat(data)

                return last_message_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        last_message_at = _parse_last_message_at(d.pop("last_message_at"))

        admin_path = d.pop("admin_path")

        admin_ticket_chat = cls(
            conversation_id=conversation_id,
            state=state,
            site=site,
            page_url=page_url,
            visitor_name=visitor_name,
            visitor_email=visitor_email,
            country=country,
            started_at=started_at,
            last_message_at=last_message_at,
            admin_path=admin_path,
        )

        admin_ticket_chat.additional_properties = d
        return admin_ticket_chat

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
