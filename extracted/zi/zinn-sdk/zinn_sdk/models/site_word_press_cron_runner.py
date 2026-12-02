from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define

T = TypeVar("T", bound="SiteWordPressCronRunner")


@_attrs_define
class SiteWordPressCronRunner:
    """Whether our real cron runs this site's WordPress tasks. `zinn_runs` is true only when our managed crontab block
    carries a `wp-cron.php` line, so a quiet site never falls behind; false means WordPress runs them when someone
    visits.

        Attributes:
            zinn_runs (bool):
            every_minutes (int | None): The interval of our cron line in minutes, or null when it is not a plain interval.
                Example: 5.
    """

    zinn_runs: bool
    every_minutes: int | None

    def to_dict(self) -> dict[str, Any]:
        zinn_runs = self.zinn_runs

        every_minutes: int | None
        every_minutes = self.every_minutes

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "zinn_runs": zinn_runs,
                "every_minutes": every_minutes,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        zinn_runs = d.pop("zinn_runs")

        def _parse_every_minutes(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        every_minutes = _parse_every_minutes(d.pop("every_minutes"))

        site_word_press_cron_runner = cls(
            zinn_runs=zinn_runs,
            every_minutes=every_minutes,
        )

        return site_word_press_cron_runner
