from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="FleetAgentEstateSummary")


@_attrs_define
class FleetAgentEstateSummary:
    """Estate-wide counts of **our own** agent processes, alongside one page of them. `total` minus `live` is not an error
    state: the reaper deletes on a timer, so it is the backlog of processes that have stopped speaking and are about to
    be removed.

        Attributes:
            total (int):
            live (int):
            control_plane (int):
            control_plane_live (int):
            worker_host (int):
            worker_host_live (int):
    """

    total: int
    live: int
    control_plane: int
    control_plane_live: int
    worker_host: int
    worker_host_live: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        total = self.total

        live = self.live

        control_plane = self.control_plane

        control_plane_live = self.control_plane_live

        worker_host = self.worker_host

        worker_host_live = self.worker_host_live

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "total": total,
                "live": live,
                "control_plane": control_plane,
                "control_plane_live": control_plane_live,
                "worker_host": worker_host,
                "worker_host_live": worker_host_live,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        total = d.pop("total")

        live = d.pop("live")

        control_plane = d.pop("control_plane")

        control_plane_live = d.pop("control_plane_live")

        worker_host = d.pop("worker_host")

        worker_host_live = d.pop("worker_host_live")

        fleet_agent_estate_summary = cls(
            total=total,
            live=live,
            control_plane=control_plane,
            control_plane_live=control_plane_live,
            worker_host=worker_host,
            worker_host_live=worker_host_live,
        )

        fleet_agent_estate_summary.additional_properties = d
        return fleet_agent_estate_summary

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
