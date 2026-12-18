from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.chat_message_author import ChatMessageAuthor
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.chat_file import ChatFile
    from ..models.chat_message_citations_item import ChatMessageCitationsItem
    from ..models.chat_message_note_type_0 import ChatMessageNoteType0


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
        translation (str | Unset): A visitor's words in the team's language (`team_language`) when chat translation is
            on and it has been translated, else empty. Made in the background after the turn is written, so it may be empty
            on the first read and present on the next.
        note (ChatMessageNoteType0 | None | Unset): For a system line written from the chat catalogue (a hand-over, an
            operator joining): its key and placeholder values, so each operator's dashboard shows it in their own language.
            `body` holds the same line in the conversation's (visitor's) language. Null on every other turn.
        files (list[ChatFile] | Unset): Files sent with this turn. Scanned on our platform before delivery: only a
            `ready` file carries a `url` (signed, bound to this file and widget, 24 h).
    """

    seq: int
    author: ChatMessageAuthor
    author_name: str
    body: str
    citations: list[ChatMessageCitationsItem]
    at: datetime.datetime
    translation: str | Unset = UNSET
    note: ChatMessageNoteType0 | None | Unset = UNSET
    files: list[ChatFile] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.chat_message_note_type_0 import ChatMessageNoteType0  # noqa: PLC0415

        seq = self.seq

        author = self.author.value

        author_name = self.author_name

        body = self.body

        citations = []
        for citations_item_data in self.citations:
            citations_item = citations_item_data.to_dict()
            citations.append(citations_item)

        at = self.at.isoformat()

        translation = self.translation

        note: dict[str, Any] | None | Unset
        if isinstance(self.note, Unset):
            note = UNSET
        elif isinstance(self.note, ChatMessageNoteType0):
            note = self.note.to_dict()
        else:
            note = self.note

        files: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.files, Unset):
            files = []
            for files_item_data in self.files:
                files_item = files_item_data.to_dict()
                files.append(files_item)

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
        if translation is not UNSET:
            field_dict["translation"] = translation
        if note is not UNSET:
            field_dict["note"] = note
        if files is not UNSET:
            field_dict["files"] = files

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.chat_file import ChatFile  # noqa: PLC0415
        from ..models.chat_message_citations_item import ChatMessageCitationsItem  # noqa: PLC0415
        from ..models.chat_message_note_type_0 import ChatMessageNoteType0  # noqa: PLC0415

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

        translation = d.pop("translation", UNSET)

        def _parse_note(data: object) -> ChatMessageNoteType0 | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                note_type_0 = ChatMessageNoteType0.from_dict(data)

                return note_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(ChatMessageNoteType0 | None | Unset, data)

        note = _parse_note(d.pop("note", UNSET))

        _files = d.pop("files", UNSET)
        files: list[ChatFile] | Unset = UNSET
        if _files is not UNSET:
            files = []
            for files_item_data in _files:
                files_item = ChatFile.from_dict(files_item_data)

                files.append(files_item)

        chat_message = cls(
            seq=seq,
            author=author,
            author_name=author_name,
            body=body,
            citations=citations,
            at=at,
            translation=translation,
            note=note,
            files=files,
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
