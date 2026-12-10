from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

T = TypeVar("T", bound="SetSiteWordPressCronRunnerBody")


@_attrs_define
class SetSiteWordPressCronRunnerBody:
    """
    Attributes:
        zinn_runs (bool):
    """

    zinn_runs: bool

    def to_dict(self) -> dict[str, Any]:
        zinn_runs = self.zinn_runs

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "zinn_runs": zinn_runs,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        zinn_runs = d.pop("zinn_runs")

        set_site_word_press_cron_runner_body = cls(
            zinn_runs=zinn_runs,
        )

        return set_site_word_press_cron_runner_body
