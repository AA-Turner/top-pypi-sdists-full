from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.chat_agent_source_kind import ChatAgentSourceKind
from ..models.chat_agent_source_state import ChatAgentSourceState
from ..types import UNSET, Unset

T = TypeVar("T", bound="ChatAgentSource")


@_attrs_define
class ChatAgentSource:
    """One place the agent's knowledge comes from, and how that last went.

    Attributes:
        id (UUID):
        kind (ChatAgentSourceKind): `hosted_files` reads the site's own files off the box we host it on — available only
            on our own fleet, and the reason this product knows pages a crawler cannot reach. `crawl` fetches over HTTP and
            works anywhere. `manual` is text you typed. `qa` is one question and your answer to it.
        state (ChatAgentSourceState): ⛔ `pending` and `failed` are different facts. A source that was tried and could
            not be read says `failed` and carries `last_error`, so nobody waits for something that already stopped.
        title (str | Unset):
        question (str | Unset): The question of a `qa` source, else empty.
        text (str | Unset): The answer of a `qa` source, else empty.
        url (str | Unset):
        chunk_count (int | Unset):
        last_indexed_at (datetime.datetime | None | Unset): Null means never attempted — not the same as attempted and
            found nothing.
        last_error (str | Unset):
    """

    id: UUID
    kind: ChatAgentSourceKind
    state: ChatAgentSourceState
    title: str | Unset = UNSET
    question: str | Unset = UNSET
    text: str | Unset = UNSET
    url: str | Unset = UNSET
    chunk_count: int | Unset = UNSET
    last_indexed_at: datetime.datetime | None | Unset = UNSET
    last_error: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        kind = self.kind.value

        state = self.state.value

        title = self.title

        question = self.question

        text = self.text

        url = self.url

        chunk_count = self.chunk_count

        last_indexed_at: None | str | Unset
        if isinstance(self.last_indexed_at, Unset):
            last_indexed_at = UNSET
        elif isinstance(self.last_indexed_at, datetime.datetime):
            last_indexed_at = self.last_indexed_at.isoformat()
        else:
            last_indexed_at = self.last_indexed_at

        last_error = self.last_error

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "kind": kind,
                "state": state,
            }
        )
        if title is not UNSET:
            field_dict["title"] = title
        if question is not UNSET:
            field_dict["question"] = question
        if text is not UNSET:
            field_dict["text"] = text
        if url is not UNSET:
            field_dict["url"] = url
        if chunk_count is not UNSET:
            field_dict["chunk_count"] = chunk_count
        if last_indexed_at is not UNSET:
            field_dict["last_indexed_at"] = last_indexed_at
        if last_error is not UNSET:
            field_dict["last_error"] = last_error

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        kind = ChatAgentSourceKind(d.pop("kind"))

        state = ChatAgentSourceState(d.pop("state"))

        title = d.pop("title", UNSET)

        question = d.pop("question", UNSET)

        text = d.pop("text", UNSET)

        url = d.pop("url", UNSET)

        chunk_count = d.pop("chunk_count", UNSET)

        def _parse_last_indexed_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                last_indexed_at_type_0 = datetime.datetime.fromisoformat(data)

                return last_indexed_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        last_indexed_at = _parse_last_indexed_at(d.pop("last_indexed_at", UNSET))

        last_error = d.pop("last_error", UNSET)

        chat_agent_source = cls(
            id=id,
            kind=kind,
            state=state,
            title=title,
            question=question,
            text=text,
            url=url,
            chunk_count=chunk_count,
            last_indexed_at=last_indexed_at,
            last_error=last_error,
        )

        chat_agent_source.additional_properties = d
        return chat_agent_source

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
