from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.ads_grow_plan_calendar_item import AdsGrowPlanCalendarItem
    from ..models.ads_grow_suggestion import AdsGrowSuggestion


T = TypeVar("T", bound="AdsGrowPlan")


@_attrs_define
class AdsGrowPlan:
    """
    Attributes:
        week (datetime.date):
        generated_at (datetime.datetime | None):
        data (list[AdsGrowSuggestion]):
        calendar (list[AdsGrowPlanCalendarItem]):
    """

    week: datetime.date
    generated_at: datetime.datetime | None
    data: list[AdsGrowSuggestion]
    calendar: list[AdsGrowPlanCalendarItem]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        week = self.week.isoformat()

        generated_at: None | str
        if isinstance(self.generated_at, datetime.datetime):
            generated_at = self.generated_at.isoformat()
        else:
            generated_at = self.generated_at

        data = []
        for data_item_data in self.data:
            data_item = data_item_data.to_dict()
            data.append(data_item)

        calendar = []
        for calendar_item_data in self.calendar:
            calendar_item = calendar_item_data.to_dict()
            calendar.append(calendar_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "week": week,
                "generated_at": generated_at,
                "data": data,
                "calendar": calendar,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.ads_grow_plan_calendar_item import AdsGrowPlanCalendarItem  # noqa: PLC0415
        from ..models.ads_grow_suggestion import AdsGrowSuggestion  # noqa: PLC0415

        d = dict(src_dict)
        week = datetime.date.fromisoformat(d.pop("week"))

        def _parse_generated_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                generated_at_type_0 = datetime.datetime.fromisoformat(data)

                return generated_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        generated_at = _parse_generated_at(d.pop("generated_at"))

        data = []
        _data = d.pop("data")
        for data_item_data in _data:
            data_item = AdsGrowSuggestion.from_dict(data_item_data)

            data.append(data_item)

        calendar = []
        _calendar = d.pop("calendar")
        for calendar_item_data in _calendar:
            calendar_item = AdsGrowPlanCalendarItem.from_dict(calendar_item_data)

            calendar.append(calendar_item)

        ads_grow_plan = cls(
            week=week,
            generated_at=generated_at,
            data=data,
            calendar=calendar,
        )

        ads_grow_plan.additional_properties = d
        return ads_grow_plan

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
