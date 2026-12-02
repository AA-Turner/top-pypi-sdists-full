from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="AdminSupportStatsPerDayItem")


@_attrs_define
class AdminSupportStatsPerDayItem:
    """
    Attributes:
        day (datetime.date):
        submitted (int):
        solved_by_ai (int):
        handed_to_staff (int):
        prevented (int):
    """

    day: datetime.date
    submitted: int
    solved_by_ai: int
    handed_to_staff: int
    prevented: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        day = self.day.isoformat()

        submitted = self.submitted

        solved_by_ai = self.solved_by_ai

        handed_to_staff = self.handed_to_staff

        prevented = self.prevented

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "day": day,
                "submitted": submitted,
                "solved_by_ai": solved_by_ai,
                "handed_to_staff": handed_to_staff,
                "prevented": prevented,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        day = datetime.date.fromisoformat(d.pop("day"))

        submitted = d.pop("submitted")

        solved_by_ai = d.pop("solved_by_ai")

        handed_to_staff = d.pop("handed_to_staff")

        prevented = d.pop("prevented")

        admin_support_stats_per_day_item = cls(
            day=day,
            submitted=submitted,
            solved_by_ai=solved_by_ai,
            handed_to_staff=handed_to_staff,
            prevented=prevented,
        )

        admin_support_stats_per_day_item.additional_properties = d
        return admin_support_stats_per_day_item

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
