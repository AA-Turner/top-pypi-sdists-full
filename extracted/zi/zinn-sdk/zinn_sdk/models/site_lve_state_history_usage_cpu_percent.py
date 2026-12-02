from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

T = TypeVar("T", bound="SiteLveStateHistoryUsageCpuPercent")


@_attrs_define
class SiteLveStateHistoryUsageCpuPercent:
    """
    Attributes:
        peak (float):
        latest (float):
    """

    peak: float
    latest: float

    def to_dict(self) -> dict[str, Any]:
        peak = self.peak

        latest = self.latest

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "peak": peak,
                "latest": latest,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        peak = d.pop("peak")

        latest = d.pop("latest")

        site_lve_state_history_usage_cpu_percent = cls(
            peak=peak,
            latest=latest,
        )

        return site_lve_state_history_usage_cpu_percent
