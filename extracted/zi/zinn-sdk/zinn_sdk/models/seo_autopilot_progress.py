from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.seo_autopilot_progress_cycle_type_0 import SeoAutopilotProgressCycleType0
    from ..models.seo_autopilot_progress_day import SeoAutopilotProgressDay
    from ..models.seo_autopilot_progress_totals import SeoAutopilotProgressTotals


T = TypeVar("T", bound="SeoAutopilotProgress")


@_attrs_define
class SeoAutopilotProgress:
    """
    Attributes:
        days (list[SeoAutopilotProgressDay]):
        totals (SeoAutopilotProgressTotals):
        cycle (None | SeoAutopilotProgressCycleType0):
        next_report_on (datetime.date):
    """

    days: list[SeoAutopilotProgressDay]
    totals: SeoAutopilotProgressTotals
    cycle: None | SeoAutopilotProgressCycleType0
    next_report_on: datetime.date
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.seo_autopilot_progress_cycle_type_0 import SeoAutopilotProgressCycleType0  # noqa: PLC0415

        days = []
        for days_item_data in self.days:
            days_item = days_item_data.to_dict()
            days.append(days_item)

        totals = self.totals.to_dict()

        cycle: dict[str, Any] | None
        if isinstance(self.cycle, SeoAutopilotProgressCycleType0):
            cycle = self.cycle.to_dict()
        else:
            cycle = self.cycle

        next_report_on = self.next_report_on.isoformat()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "days": days,
                "totals": totals,
                "cycle": cycle,
                "next_report_on": next_report_on,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.seo_autopilot_progress_cycle_type_0 import SeoAutopilotProgressCycleType0  # noqa: PLC0415
        from ..models.seo_autopilot_progress_day import SeoAutopilotProgressDay  # noqa: PLC0415
        from ..models.seo_autopilot_progress_totals import SeoAutopilotProgressTotals  # noqa: PLC0415

        d = dict(src_dict)
        days = []
        _days = d.pop("days")
        for days_item_data in _days:
            days_item = SeoAutopilotProgressDay.from_dict(days_item_data)

            days.append(days_item)

        totals = SeoAutopilotProgressTotals.from_dict(d.pop("totals"))

        def _parse_cycle(data: object) -> None | SeoAutopilotProgressCycleType0:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                cycle_type_0 = SeoAutopilotProgressCycleType0.from_dict(data)

                return cycle_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | SeoAutopilotProgressCycleType0, data)

        cycle = _parse_cycle(d.pop("cycle"))

        next_report_on = datetime.date.fromisoformat(d.pop("next_report_on"))

        seo_autopilot_progress = cls(
            days=days,
            totals=totals,
            cycle=cycle,
            next_report_on=next_report_on,
        )

        seo_autopilot_progress.additional_properties = d
        return seo_autopilot_progress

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
