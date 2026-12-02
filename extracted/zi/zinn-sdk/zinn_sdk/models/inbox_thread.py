from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define

from ..models.inbox_thread_kind import InboxThreadKind
from ..types import UNSET, Unset

T = TypeVar("T", bound="InboxThread")


@_attrs_define
class InboxThread:
    """
    Attributes:
        thread_key (str):
        kind (InboxThreadKind):
        subject (str):
        preview (str):
        message_count (int):
        unread_count (int):
        latest_at (datetime.datetime | None | Unset):
        link_url (str | Unset): ⛔ Always a RELATIVE dashboard route. An absolute URL is refused at write time — an in-
            app link is clicked by a signed-in customer, so accepting one would be an open redirect on a trusted surface.
    """

    thread_key: str
    kind: InboxThreadKind
    subject: str
    preview: str
    message_count: int
    unread_count: int
    latest_at: datetime.datetime | None | Unset = UNSET
    link_url: str | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        thread_key = self.thread_key

        kind = self.kind.value

        subject = self.subject

        preview = self.preview

        message_count = self.message_count

        unread_count = self.unread_count

        latest_at: None | str | Unset
        if isinstance(self.latest_at, Unset):
            latest_at = UNSET
        elif isinstance(self.latest_at, datetime.datetime):
            latest_at = self.latest_at.isoformat()
        else:
            latest_at = self.latest_at

        link_url = self.link_url

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "thread_key": thread_key,
                "kind": kind,
                "subject": subject,
                "preview": preview,
                "message_count": message_count,
                "unread_count": unread_count,
            }
        )
        if latest_at is not UNSET:
            field_dict["latest_at"] = latest_at
        if link_url is not UNSET:
            field_dict["link_url"] = link_url

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        thread_key = d.pop("thread_key")

        kind = InboxThreadKind(d.pop("kind"))

        subject = d.pop("subject")

        preview = d.pop("preview")

        message_count = d.pop("message_count")

        unread_count = d.pop("unread_count")

        def _parse_latest_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                latest_at_type_0 = datetime.datetime.fromisoformat(data)

                return latest_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        latest_at = _parse_latest_at(d.pop("latest_at", UNSET))

        link_url = d.pop("link_url", UNSET)

        inbox_thread = cls(
            thread_key=thread_key,
            kind=kind,
            subject=subject,
            preview=preview,
            message_count=message_count,
            unread_count=unread_count,
            latest_at=latest_at,
            link_url=link_url,
        )

        return inbox_thread
