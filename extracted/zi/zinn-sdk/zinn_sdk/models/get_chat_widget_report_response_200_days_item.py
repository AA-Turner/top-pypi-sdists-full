from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="GetChatWidgetReportResponse200DaysItem")


@_attrs_define
class GetChatWidgetReportResponse200DaysItem:
    """
    Attributes:
        day (datetime.date):
        chats (int):
        ai_resolved (int):
        missed (int):
        first_reply_avg_seconds (int | None):
        rated_good (int):
        rated_bad (int):
    """

    day: datetime.date
    chats: int
    ai_resolved: int
    missed: int
    first_reply_avg_seconds: int | None
    rated_good: int
    rated_bad: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        day = self.day.isoformat()

        chats = self.chats

        ai_resolved = self.ai_resolved

        missed = self.missed

        first_reply_avg_seconds: int | None
        first_reply_avg_seconds = self.first_reply_avg_seconds

        rated_good = self.rated_good

        rated_bad = self.rated_bad

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "day": day,
                "chats": chats,
                "ai_resolved": ai_resolved,
                "missed": missed,
                "first_reply_avg_seconds": first_reply_avg_seconds,
                "rated_good": rated_good,
                "rated_bad": rated_bad,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        day = datetime.date.fromisoformat(d.pop("day"))

        chats = d.pop("chats")

        ai_resolved = d.pop("ai_resolved")

        missed = d.pop("missed")

        def _parse_first_reply_avg_seconds(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        first_reply_avg_seconds = _parse_first_reply_avg_seconds(d.pop("first_reply_avg_seconds"))

        rated_good = d.pop("rated_good")

        rated_bad = d.pop("rated_bad")

        get_chat_widget_report_response_200_days_item = cls(
            day=day,
            chats=chats,
            ai_resolved=ai_resolved,
            missed=missed,
            first_reply_avg_seconds=first_reply_avg_seconds,
            rated_good=rated_good,
            rated_bad=rated_bad,
        )

        get_chat_widget_report_response_200_days_item.additional_properties = d
        return get_chat_widget_report_response_200_days_item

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
