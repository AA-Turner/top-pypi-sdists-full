from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define

T = TypeVar("T", bound="SiteSmartUpdateScheduleInput")


@_attrs_define
class SiteSmartUpdateScheduleInput:
    """
    Attributes:
        enabled (bool):
        window_weekday (int | None): 0 = Monday … 6 = Sunday; null = every day.
        window_hour (int):
        timezone (str): An IANA time zone name.
    """

    enabled: bool
    window_weekday: int | None
    window_hour: int
    timezone: str

    def to_dict(self) -> dict[str, Any]:
        enabled = self.enabled

        window_weekday: int | None
        window_weekday = self.window_weekday

        window_hour = self.window_hour

        timezone = self.timezone

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "enabled": enabled,
                "window_weekday": window_weekday,
                "window_hour": window_hour,
                "timezone": timezone,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        enabled = d.pop("enabled")

        def _parse_window_weekday(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        window_weekday = _parse_window_weekday(d.pop("window_weekday"))

        window_hour = d.pop("window_hour")

        timezone = d.pop("timezone")

        site_smart_update_schedule_input = cls(
            enabled=enabled,
            window_weekday=window_weekday,
            window_hour=window_hour,
            timezone=timezone,
        )

        return site_smart_update_schedule_input
