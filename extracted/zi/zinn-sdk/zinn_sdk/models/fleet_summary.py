from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="FleetSummary")


@_attrs_define
class FleetSummary:
    """Fleet-wide counts that ride alongside **one page** of `listFleetServers`. They exist because the console's KPI tiles
    were computed in the browser by filtering the returned array — one cursor page of 50 — and presented as a fact about
    the fleet (docs/45 §3.8). The five status counts are mutually exclusive and exhaustive: one aggregate over disjoint
    predicates, summing to `total`. A client MUST render these rather than counting rows, and MUST NOT walk every page
    to compute them.

        Attributes:
            total (int):
            healthy (int):
            degraded (int):
            offline (int):
            never_connected (int):
            draining (int):
            capacity (int): Declared site capacity summed across every worker host.
            placed_sites (int): Sites currently placed across every worker host. Paired with `capacity` rather than pre-
                divided so the console can show the ratio and the operator can check it.
            placeable_capacity (int): `capacity` restricted to hosts placement would actually consider — active and
                accepting deploys. **Alert on this, not on `capacity`.** Summing the whole fleet counts capacity on offline,
                never-connected and drained boxes, so a fleet whose only live host is full can report ample headroom while every
                `POST /v1/sites` fails with no available worker.
            placeable_placed_sites (int): Sites placed on those same hosts.
            retired (int | Unset): Decommissioned (deleted) boxes left out of every count above. Present only when
                `include_retired` was not set; staff screens never count a deleted box (DAY-0884).
    """

    total: int
    healthy: int
    degraded: int
    offline: int
    never_connected: int
    draining: int
    capacity: int
    placed_sites: int
    placeable_capacity: int
    placeable_placed_sites: int
    retired: int | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        total = self.total

        healthy = self.healthy

        degraded = self.degraded

        offline = self.offline

        never_connected = self.never_connected

        draining = self.draining

        capacity = self.capacity

        placed_sites = self.placed_sites

        placeable_capacity = self.placeable_capacity

        placeable_placed_sites = self.placeable_placed_sites

        retired = self.retired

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
                "capacity": capacity,
                "placed_sites": placed_sites,
                "placeable_capacity": placeable_capacity,
                "placeable_placed_sites": placeable_placed_sites,
            }
        )
        if retired is not UNSET:
            field_dict["retired"] = retired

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

        capacity = d.pop("capacity")

        placed_sites = d.pop("placed_sites")

        placeable_capacity = d.pop("placeable_capacity")

        placeable_placed_sites = d.pop("placeable_placed_sites")

        retired = d.pop("retired", UNSET)

        fleet_summary = cls(
            total=total,
            healthy=healthy,
            degraded=degraded,
            offline=offline,
            never_connected=never_connected,
            draining=draining,
            capacity=capacity,
            placed_sites=placed_sites,
            placeable_capacity=placeable_capacity,
            placeable_placed_sites=placeable_placed_sites,
            retired=retired,
        )

        fleet_summary.additional_properties = d
        return fleet_summary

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
