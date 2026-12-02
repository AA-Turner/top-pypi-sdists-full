from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define

from ..models.inbox_message_kind import InboxMessageKind
from ..types import UNSET, Unset

T = TypeVar("T", bound="InboxMessage")


@_attrs_define
class InboxMessage:
    """
    Attributes:
        id (UUID):
        kind (InboxMessageKind):
        thread_key (str):
        subject (str):
        body (str):
        locale (str):
        created_at (datetime.datetime):
        read (bool):
        body_html (str | Unset):
        link_url (str | Unset):
    """

    id: UUID
    kind: InboxMessageKind
    thread_key: str
    subject: str
    body: str
    locale: str
    created_at: datetime.datetime
    read: bool
    body_html: str | Unset = UNSET
    link_url: str | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        kind = self.kind.value

        thread_key = self.thread_key

        subject = self.subject

        body = self.body

        locale = self.locale

        created_at = self.created_at.isoformat()

        read = self.read

        body_html = self.body_html

        link_url = self.link_url

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "id": id,
                "kind": kind,
                "thread_key": thread_key,
                "subject": subject,
                "body": body,
                "locale": locale,
                "created_at": created_at,
                "read": read,
            }
        )
        if body_html is not UNSET:
            field_dict["body_html"] = body_html
        if link_url is not UNSET:
            field_dict["link_url"] = link_url

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        kind = InboxMessageKind(d.pop("kind"))

        thread_key = d.pop("thread_key")

        subject = d.pop("subject")

        body = d.pop("body")

        locale = d.pop("locale")

        created_at = datetime.datetime.fromisoformat(d.pop("created_at"))

        read = d.pop("read")

        body_html = d.pop("body_html", UNSET)

        link_url = d.pop("link_url", UNSET)

        inbox_message = cls(
            id=id,
            kind=kind,
            thread_key=thread_key,
            subject=subject,
            body=body,
            locale=locale,
            created_at=created_at,
            read=read,
            body_html=body_html,
            link_url=link_url,
        )

        return inbox_message
