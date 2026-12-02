from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="FleetUpdateSummary")


@_attrs_define
class FleetUpdateSummary:
    """The tiles above the timeline. No count here is a bare zero.

    Attributes:
        applied_24h (int):
        refused_24h (int):
        pending_updates (int): Components across the estate whose own repositories offer something other than what is
            installed. Counted from the boxes, not from what the wave believes about itself.
        hosts (int):
        hosts_never_reported (int): Boxes that have never been read successfully. A box that stopped answering shows no
            pending updates and no refusals, and renders identically to one that is current.
        hosts_cannot_roll_back (int): Boxes with no recorded restore point. They are refused for upgrades by design, and
            an operator who cannot see the count reads their stillness as health.
    """

    applied_24h: int
    refused_24h: int
    pending_updates: int
    hosts: int
    hosts_never_reported: int
    hosts_cannot_roll_back: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        applied_24h = self.applied_24h

        refused_24h = self.refused_24h

        pending_updates = self.pending_updates

        hosts = self.hosts

        hosts_never_reported = self.hosts_never_reported

        hosts_cannot_roll_back = self.hosts_cannot_roll_back

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "applied_24h": applied_24h,
                "refused_24h": refused_24h,
                "pending_updates": pending_updates,
                "hosts": hosts,
                "hosts_never_reported": hosts_never_reported,
                "hosts_cannot_roll_back": hosts_cannot_roll_back,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        applied_24h = d.pop("applied_24h")

        refused_24h = d.pop("refused_24h")

        pending_updates = d.pop("pending_updates")

        hosts = d.pop("hosts")

        hosts_never_reported = d.pop("hosts_never_reported")

        hosts_cannot_roll_back = d.pop("hosts_cannot_roll_back")

        fleet_update_summary = cls(
            applied_24h=applied_24h,
            refused_24h=refused_24h,
            pending_updates=pending_updates,
            hosts=hosts,
            hosts_never_reported=hosts_never_reported,
            hosts_cannot_roll_back=hosts_cannot_roll_back,
        )

        fleet_update_summary.additional_properties = d
        return fleet_update_summary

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
