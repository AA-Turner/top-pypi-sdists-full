from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.get_chat_widget_report_response_200_days_item import GetChatWidgetReportResponse200DaysItem
    from ..models.get_chat_widget_report_response_200_totals import GetChatWidgetReportResponse200Totals


T = TypeVar("T", bound="GetChatWidgetReportResponse200")


@_attrs_define
class GetChatWidgetReportResponse200:
    """
    Attributes:
        from_ (datetime.date):
        to (datetime.date):
        days (list[GetChatWidgetReportResponse200DaysItem]):
        totals (GetChatWidgetReportResponse200Totals):
    """

    from_: datetime.date
    to: datetime.date
    days: list[GetChatWidgetReportResponse200DaysItem]
    totals: GetChatWidgetReportResponse200Totals
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from_ = self.from_.isoformat()

        to = self.to.isoformat()

        days = []
        for days_item_data in self.days:
            days_item = days_item_data.to_dict()
            days.append(days_item)

        totals = self.totals.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "from": from_,
                "to": to,
                "days": days,
                "totals": totals,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.get_chat_widget_report_response_200_days_item import GetChatWidgetReportResponse200DaysItem  # noqa: PLC0415
        from ..models.get_chat_widget_report_response_200_totals import GetChatWidgetReportResponse200Totals  # noqa: PLC0415

        d = dict(src_dict)
        from_ = datetime.date.fromisoformat(d.pop("from"))

        to = datetime.date.fromisoformat(d.pop("to"))

        days = []
        _days = d.pop("days")
        for days_item_data in _days:
            days_item = GetChatWidgetReportResponse200DaysItem.from_dict(days_item_data)

            days.append(days_item)

        totals = GetChatWidgetReportResponse200Totals.from_dict(d.pop("totals"))

        get_chat_widget_report_response_200 = cls(
            from_=from_,
            to=to,
            days=days,
            totals=totals,
        )

        get_chat_widget_report_response_200.additional_properties = d
        return get_chat_widget_report_response_200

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
