from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="GetChatWidgetReportResponse200Totals")


@_attrs_define
class GetChatWidgetReportResponse200Totals:
    """
    Attributes:
        chats (int):
        ai_resolved (int):
        missed (int):
        first_reply_avg_seconds (int | None):
        rated_good (int):
        rated_bad (int):
        satisfaction_percent (int | None):
    """

    chats: int
    ai_resolved: int
    missed: int
    first_reply_avg_seconds: int | None
    rated_good: int
    rated_bad: int
    satisfaction_percent: int | None
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        chats = self.chats

        ai_resolved = self.ai_resolved

        missed = self.missed

        first_reply_avg_seconds: int | None
        first_reply_avg_seconds = self.first_reply_avg_seconds

        rated_good = self.rated_good

        rated_bad = self.rated_bad

        satisfaction_percent: int | None
        satisfaction_percent = self.satisfaction_percent

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "chats": chats,
                "ai_resolved": ai_resolved,
                "missed": missed,
                "first_reply_avg_seconds": first_reply_avg_seconds,
                "rated_good": rated_good,
                "rated_bad": rated_bad,
                "satisfaction_percent": satisfaction_percent,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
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

        def _parse_satisfaction_percent(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        satisfaction_percent = _parse_satisfaction_percent(d.pop("satisfaction_percent"))

        get_chat_widget_report_response_200_totals = cls(
            chats=chats,
            ai_resolved=ai_resolved,
            missed=missed,
            first_reply_avg_seconds=first_reply_avg_seconds,
            rated_good=rated_good,
            rated_bad=rated_bad,
            satisfaction_percent=satisfaction_percent,
        )

        get_chat_widget_report_response_200_totals.additional_properties = d
        return get_chat_widget_report_response_200_totals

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
