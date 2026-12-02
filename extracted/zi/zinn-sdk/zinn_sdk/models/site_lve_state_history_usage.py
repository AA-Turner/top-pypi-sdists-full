from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.site_lve_state_history_usage_cpu_percent import SiteLveStateHistoryUsageCpuPercent
    from ..models.site_lve_state_history_usage_memory_mb import SiteLveStateHistoryUsageMemoryMb


T = TypeVar("T", bound="SiteLveStateHistoryUsage")


@_attrs_define
class SiteLveStateHistoryUsage:
    """What the site actually USED over the window, beside what it may use — the "you are at X of Y" line. Peak and latest
    per resource; absent when the exporter published no usage series for this account.

        Attributes:
            cpu_percent (SiteLveStateHistoryUsageCpuPercent | Unset):
            memory_mb (SiteLveStateHistoryUsageMemoryMb | Unset):
    """

    cpu_percent: SiteLveStateHistoryUsageCpuPercent | Unset = UNSET
    memory_mb: SiteLveStateHistoryUsageMemoryMb | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        cpu_percent: dict[str, Any] | Unset = UNSET
        if not isinstance(self.cpu_percent, Unset):
            cpu_percent = self.cpu_percent.to_dict()

        memory_mb: dict[str, Any] | Unset = UNSET
        if not isinstance(self.memory_mb, Unset):
            memory_mb = self.memory_mb.to_dict()

        field_dict: dict[str, Any] = {}

        field_dict.update({})
        if cpu_percent is not UNSET:
            field_dict["cpu_percent"] = cpu_percent
        if memory_mb is not UNSET:
            field_dict["memory_mb"] = memory_mb

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.site_lve_state_history_usage_cpu_percent import SiteLveStateHistoryUsageCpuPercent  # noqa: PLC0415
        from ..models.site_lve_state_history_usage_memory_mb import SiteLveStateHistoryUsageMemoryMb  # noqa: PLC0415

        d = dict(src_dict)
        _cpu_percent = d.pop("cpu_percent", UNSET)
        cpu_percent: SiteLveStateHistoryUsageCpuPercent | Unset
        if isinstance(_cpu_percent, Unset):
            cpu_percent = UNSET
        else:
            cpu_percent = SiteLveStateHistoryUsageCpuPercent.from_dict(_cpu_percent)

        _memory_mb = d.pop("memory_mb", UNSET)
        memory_mb: SiteLveStateHistoryUsageMemoryMb | Unset
        if isinstance(_memory_mb, Unset):
            memory_mb = UNSET
        else:
            memory_mb = SiteLveStateHistoryUsageMemoryMb.from_dict(_memory_mb)

        site_lve_state_history_usage = cls(
            cpu_percent=cpu_percent,
            memory_mb=memory_mb,
        )

        return site_lve_state_history_usage
