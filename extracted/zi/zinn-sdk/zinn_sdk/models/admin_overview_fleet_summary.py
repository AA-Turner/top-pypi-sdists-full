from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="AdminOverviewFleetSummary")


@_attrs_define
class AdminOverviewFleetSummary:
    """The same disjoint status counts `/v1/admin/fleet/servers` returns as `summary` (DAY-0024), so the Overview and the
    Fleet page can never disagree about a box.

        Attributes:
            total (int):
            healthy (int):
            degraded (int):
            offline (int):
            never_connected (int):
            draining (int):
    """

    total: int
    healthy: int
    degraded: int
    offline: int
    never_connected: int
    draining: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        total = self.total

        healthy = self.healthy

        degraded = self.degraded

        offline = self.offline

        never_connected = self.never_connected

        draining = self.draining

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "total": total,
                "healthy": healthy,
                "degraded": degraded,
                "offline": offline,
                "never_connected": never_connected,
                "draining": draining,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        total = d.pop("total")

        healthy = d.pop("healthy")

        degraded = d.pop("degraded")

        offline = d.pop("offline")

        never_connected = d.pop("never_connected")

        draining = d.pop("draining")

        admin_overview_fleet_summary = cls(
            total=total,
            healthy=healthy,
            degraded=degraded,
            offline=offline,
            never_connected=never_connected,
            draining=draining,
        )

        admin_overview_fleet_summary.additional_properties = d
        return admin_overview_fleet_summary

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
