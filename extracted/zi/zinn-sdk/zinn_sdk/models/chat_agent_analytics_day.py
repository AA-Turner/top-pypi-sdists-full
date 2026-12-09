from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="ChatAgentAnalyticsDay")


@_attrs_define
class ChatAgentAnalyticsDay:
    """
    Attributes:
        date (datetime.date):
        questions (int):
        answered (int):
        declined (int):
        leads (int):
    """

    date: datetime.date
    questions: int
    answered: int
    declined: int
    leads: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        date = self.date.isoformat()

        questions = self.questions

        answered = self.answered

        declined = self.declined

        leads = self.leads

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "date": date,
                "questions": questions,
                "answered": answered,
                "declined": declined,
                "leads": leads,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        date = datetime.date.fromisoformat(d.pop("date"))

        questions = d.pop("questions")

        answered = d.pop("answered")

        declined = d.pop("declined")

        leads = d.pop("leads")

        chat_agent_analytics_day = cls(
            date=date,
            questions=questions,
            answered=answered,
            declined=declined,
            leads=leads,
        )

        chat_agent_analytics_day.additional_properties = d
        return chat_agent_analytics_day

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
