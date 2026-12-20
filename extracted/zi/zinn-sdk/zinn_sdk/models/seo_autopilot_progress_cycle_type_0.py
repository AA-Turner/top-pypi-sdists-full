from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="SeoAutopilotProgressCycleType0")


@_attrs_define
class SeoAutopilotProgressCycleType0:
    """
    Attributes:
        plan_started_at (datetime.datetime):
        start (datetime.datetime):
        end (datetime.datetime):
        quota (int | None): New listings per period; null = uncapped.
        planned (int):
        done (int):
        completion_pct (int):
        trial (bool):
    """

    plan_started_at: datetime.datetime
    start: datetime.datetime
    end: datetime.datetime
    quota: int | None
    planned: int
    done: int
    completion_pct: int
    trial: bool
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        plan_started_at = self.plan_started_at.isoformat()

        start = self.start.isoformat()

        end = self.end.isoformat()

        quota: int | None
        quota = self.quota

        planned = self.planned

        done = self.done

        completion_pct = self.completion_pct

        trial = self.trial

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "plan_started_at": plan_started_at,
                "start": start,
                "end": end,
                "quota": quota,
                "planned": planned,
                "done": done,
                "completion_pct": completion_pct,
                "trial": trial,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        plan_started_at = datetime.datetime.fromisoformat(d.pop("plan_started_at"))

        start = datetime.datetime.fromisoformat(d.pop("start"))

        end = datetime.datetime.fromisoformat(d.pop("end"))

        def _parse_quota(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        quota = _parse_quota(d.pop("quota"))

        planned = d.pop("planned")

        done = d.pop("done")

        completion_pct = d.pop("completion_pct")

        trial = d.pop("trial")

        seo_autopilot_progress_cycle_type_0 = cls(
            plan_started_at=plan_started_at,
            start=start,
            end=end,
            quota=quota,
            planned=planned,
            done=done,
            completion_pct=completion_pct,
            trial=trial,
        )

        seo_autopilot_progress_cycle_type_0.additional_properties = d
        return seo_autopilot_progress_cycle_type_0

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
