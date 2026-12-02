from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="RevenueSummaryByMonthItem")


@_attrs_define
class RevenueSummaryByMonthItem:
    """
    Attributes:
        month (datetime.date): First day of the calendar month.
        recognised_usd_minor (int):
    """

    month: datetime.date
    recognised_usd_minor: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        month = self.month.isoformat()

        recognised_usd_minor = self.recognised_usd_minor

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "month": month,
                "recognised_usd_minor": recognised_usd_minor,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        month = datetime.date.fromisoformat(d.pop("month"))

        recognised_usd_minor = d.pop("recognised_usd_minor")

        revenue_summary_by_month_item = cls(
            month=month,
            recognised_usd_minor=recognised_usd_minor,
        )

        revenue_summary_by_month_item.additional_properties = d
        return revenue_summary_by_month_item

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
