from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

T = TypeVar("T", bound="SiteWordPressCronSchedule")


@_attrs_define
class SiteWordPressCronSchedule:
    """One schedule WordPress offers on this site (core's plus any a plugin registers).

    Attributes:
        name (str):  Example: hourly.
        display (str): WordPress's own label for it, carried through (plugins register these in English). Example: Once
            Hourly.
        interval_seconds (int):  Example: 3600.
    """

    name: str
    display: str
    interval_seconds: int

    def to_dict(self) -> dict[str, Any]:
        name = self.name

        display = self.display

        interval_seconds = self.interval_seconds

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "name": name,
                "display": display,
                "interval_seconds": interval_seconds,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        name = d.pop("name")

        display = d.pop("display")

        interval_seconds = d.pop("interval_seconds")

        site_word_press_cron_schedule = cls(
            name=name,
            display=display,
            interval_seconds=interval_seconds,
        )

        return site_word_press_cron_schedule
