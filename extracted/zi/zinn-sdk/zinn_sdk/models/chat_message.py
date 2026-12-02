from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.chat_message_author import ChatMessageAuthor

if TYPE_CHECKING:
    from ..models.chat_message_citations_item import ChatMessageCitationsItem


T = TypeVar("T", bound="ChatMessage")


@_attrs_define
class ChatMessage:
    """
    Attributes:
        seq (int): Monotonic within the conversation. The poll cursor, and deliberately not a timestamp: two turns
            written in the same millisecond are indistinguishable by clock, so a time cursor either repeats one or loses
            one.
        author (ChatMessageAuthor):
        author_name (str):
        body (str):
        citations (list[ChatMessageCitationsItem]): For an assistant turn, the pages it answered from.
        at (datetime.datetime):
    """

    seq: int
    author: ChatMessageAuthor
    author_name: str
    body: str
    citations: list[ChatMessageCitationsItem]
    at: datetime.datetime
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        seq = self.seq

        author = self.author.value

        author_name = self.author_name

        body = self.body

        citations = []
        for citations_item_data in self.citations:
            citations_item = citations_item_data.to_dict()
            citations.append(citations_item)

        at = self.at.isoformat()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "seq": seq,
                "author": author,
                "author_name": author_name,
                "body": body,
                "citations": citations,
                "at": at,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.chat_message_citations_item import ChatMessageCitationsItem  # noqa: PLC0415

        d = dict(src_dict)
        seq = d.pop("seq")

        author = ChatMessageAuthor(d.pop("author"))

        author_name = d.pop("author_name")

        body = d.pop("body")

        citations = []
        _citations = d.pop("citations")
        for citations_item_data in _citations:
            citations_item = ChatMessageCitationsItem.from_dict(citations_item_data)

            citations.append(citations_item)

        at = datetime.datetime.fromisoformat(d.pop("at"))

        chat_message = cls(
            seq=seq,
            author=author,
            author_name=author_name,
            body=body,
            citations=citations,
            at=at,
        )

        chat_message.additional_properties = d
        return chat_message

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
