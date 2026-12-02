from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define

from ..models.set_site_cleaner_schedule_body_schedule import SetSiteCleanerScheduleBodySchedule
from ..types import UNSET, Unset

T = TypeVar("T", bound="SetSiteCleanerScheduleBody")


@_attrs_define
class SetSiteCleanerScheduleBody:
    """
    Attributes:
        schedule (SetSiteCleanerScheduleBodySchedule):
        skip (list[str] | Unset): Item ids a scheduled clean never removes.
    """

    schedule: SetSiteCleanerScheduleBodySchedule
    skip: list[str] | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        schedule = self.schedule.value

        skip: list[str] | Unset = UNSET
        if not isinstance(self.skip, Unset):
            skip = self.skip

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "schedule": schedule,
            }
        )
        if skip is not UNSET:
            field_dict["skip"] = skip

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        schedule = SetSiteCleanerScheduleBodySchedule(d.pop("schedule"))

        skip = cast(list[str], d.pop("skip", UNSET))

        set_site_cleaner_schedule_body = cls(
            schedule=schedule,
            skip=skip,
        )

        return set_site_cleaner_schedule_body
