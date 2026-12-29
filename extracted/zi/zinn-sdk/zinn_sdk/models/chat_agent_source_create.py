from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.chat_agent_source_create_kind import ChatAgentSourceCreateKind
from ..types import UNSET, Unset

T = TypeVar("T", bound="ChatAgentSourceCreate")


@_attrs_define
class ChatAgentSourceCreate:
    """
    Attributes:
        kind (ChatAgentSourceCreateKind):
        url (str | Unset): Required for `crawl` — the address to start from. Same-site links are followed.
        text (str | Unset): Required for `manual`, and for `qa`: the answer.
        question (str | Unset): Required for `qa`.
        title (str | Unset): A label you will recognise on the screen.
    """

    kind: ChatAgentSourceCreateKind
    url: str | Unset = UNSET
    text: str | Unset = UNSET
    question: str | Unset = UNSET
    title: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        kind = self.kind.value

        url = self.url

        text = self.text

        question = self.question

        title = self.title

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "kind": kind,
            }
        )
        if url is not UNSET:
            field_dict["url"] = url
        if text is not UNSET:
            field_dict["text"] = text
        if question is not UNSET:
            field_dict["question"] = question
        if title is not UNSET:
            field_dict["title"] = title

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        kind = ChatAgentSourceCreateKind(d.pop("kind"))

        url = d.pop("url", UNSET)

        text = d.pop("text", UNSET)

        question = d.pop("question", UNSET)

        title = d.pop("title", UNSET)

        chat_agent_source_create = cls(
            kind=kind,
            url=url,
            text=text,
            question=question,
            title=title,
        )

        chat_agent_source_create.additional_properties = d
        return chat_agent_source_create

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
