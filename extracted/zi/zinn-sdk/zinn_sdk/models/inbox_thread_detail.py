from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define

from ..models.inbox_thread_detail_kind import InboxThreadDetailKind
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.inbox_message import InboxMessage


T = TypeVar("T", bound="InboxThreadDetail")


@_attrs_define
class InboxThreadDetail:
    """
    Attributes:
        thread_key (str):
        messages (list[InboxMessage]):
        subject (str | Unset):
        kind (InboxThreadDetailKind | Unset):
    """

    thread_key: str
    messages: list[InboxMessage]
    subject: str | Unset = UNSET
    kind: InboxThreadDetailKind | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        thread_key = self.thread_key

        messages = []
        for messages_item_data in self.messages:
            messages_item = messages_item_data.to_dict()
            messages.append(messages_item)

        subject = self.subject

        kind: str | Unset = UNSET
        if not isinstance(self.kind, Unset):
            kind = self.kind.value

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "thread_key": thread_key,
                "messages": messages,
            }
        )
        if subject is not UNSET:
            field_dict["subject"] = subject
        if kind is not UNSET:
            field_dict["kind"] = kind

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.inbox_message import InboxMessage  # noqa: PLC0415

        d = dict(src_dict)
        thread_key = d.pop("thread_key")

        messages = []
        _messages = d.pop("messages")
        for messages_item_data in _messages:
            messages_item = InboxMessage.from_dict(messages_item_data)

            messages.append(messages_item)

        subject = d.pop("subject", UNSET)

        _kind = d.pop("kind", UNSET)
        kind: InboxThreadDetailKind | Unset
        if isinstance(_kind, Unset):
            kind = UNSET
        else:
            kind = InboxThreadDetailKind(_kind)

        inbox_thread_detail = cls(
            thread_key=thread_key,
            messages=messages,
            subject=subject,
            kind=kind,
        )

        return inbox_thread_detail
