from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define

from ..types import UNSET, Unset

T = TypeVar("T", bound="UpdateSiteMoodleAutoUpdateBody")


@_attrs_define
class UpdateSiteMoodleAutoUpdateBody:
    """
    Attributes:
        enabled (bool):
        window_hour (int):
        timezone (str):
        window_weekday (int | None | Unset):
    """

    enabled: bool
    window_hour: int
    timezone: str
    window_weekday: int | None | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        enabled = self.enabled

        window_hour = self.window_hour

        timezone = self.timezone

        window_weekday: int | None | Unset
        if isinstance(self.window_weekday, Unset):
            window_weekday = UNSET
        else:
            window_weekday = self.window_weekday

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "enabled": enabled,
                "window_hour": window_hour,
                "timezone": timezone,
            }
        )
        if window_weekday is not UNSET:
            field_dict["window_weekday"] = window_weekday

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        enabled = d.pop("enabled")

        window_hour = d.pop("window_hour")

        timezone = d.pop("timezone")

        def _parse_window_weekday(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        window_weekday = _parse_window_weekday(d.pop("window_weekday", UNSET))

        update_site_moodle_auto_update_body = cls(
            enabled=enabled,
            window_hour=window_hour,
            timezone=timezone,
            window_weekday=window_weekday,
        )

        return update_site_moodle_auto_update_body
