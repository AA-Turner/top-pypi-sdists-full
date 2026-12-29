from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="ChatAgentUnansweredQuestionsItem")


@_attrs_define
class ChatAgentUnansweredQuestionsItem:
    """
    Attributes:
        question (str):
        times (int):
        last_asked_at (datetime.datetime):
        has_answer (bool): You answered this once, and visitors were still not helped after that.
    """

    question: str
    times: int
    last_asked_at: datetime.datetime
    has_answer: bool
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        question = self.question

        times = self.times

        last_asked_at = self.last_asked_at.isoformat()

        has_answer = self.has_answer

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "question": question,
                "times": times,
                "last_asked_at": last_asked_at,
                "has_answer": has_answer,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        question = d.pop("question")

        times = d.pop("times")

        last_asked_at = datetime.datetime.fromisoformat(d.pop("last_asked_at"))

        has_answer = d.pop("has_answer")

        chat_agent_unanswered_questions_item = cls(
            question=question,
            times=times,
            last_asked_at=last_asked_at,
            has_answer=has_answer,
        )

        chat_agent_unanswered_questions_item.additional_properties = d
        return chat_agent_unanswered_questions_item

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
