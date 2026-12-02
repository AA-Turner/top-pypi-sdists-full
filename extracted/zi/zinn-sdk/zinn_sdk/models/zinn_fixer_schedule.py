from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="ZinnFixerSchedule")


@_attrs_define
class ZinnFixerSchedule:
    """
    Attributes:
        schedule_id (str):
        cron_utc (str):
        description (str):
    """

    schedule_id: str
    cron_utc: str
    description: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        schedule_id = self.schedule_id

        cron_utc = self.cron_utc

        description = self.description

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "schedule_id": schedule_id,
                "cron_utc": cron_utc,
                "description": description,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        schedule_id = d.pop("schedule_id")

        cron_utc = d.pop("cron_utc")

        description = d.pop("description")

        zinn_fixer_schedule = cls(
            schedule_id=schedule_id,
            cron_utc=cron_utc,
            description=description,
        )

        zinn_fixer_schedule.additional_properties = d
        return zinn_fixer_schedule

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
