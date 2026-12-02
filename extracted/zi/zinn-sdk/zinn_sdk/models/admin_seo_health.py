from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.admin_seo_health_connections import AdminSeoHealthConnections
    from ..models.admin_seo_health_guard import AdminSeoHealthGuard
    from ..models.admin_seo_health_held_orgs_item import AdminSeoHealthHeldOrgsItem


T = TypeVar("T", bound="AdminSeoHealth")


@_attrs_define
class AdminSeoHealth:
    """
    Attributes:
        held_orgs (list[AdminSeoHealthHeldOrgsItem]):
        held_orgs_total (int):
        guard (AdminSeoHealthGuard):
        connections (AdminSeoHealthConnections):
        measured_at (datetime.datetime):
    """

    held_orgs: list[AdminSeoHealthHeldOrgsItem]
    held_orgs_total: int
    guard: AdminSeoHealthGuard
    connections: AdminSeoHealthConnections
    measured_at: datetime.datetime
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        held_orgs = []
        for held_orgs_item_data in self.held_orgs:
            held_orgs_item = held_orgs_item_data.to_dict()
            held_orgs.append(held_orgs_item)

        held_orgs_total = self.held_orgs_total

        guard = self.guard.to_dict()

        connections = self.connections.to_dict()

        measured_at = self.measured_at.isoformat()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "held_orgs": held_orgs,
                "held_orgs_total": held_orgs_total,
                "guard": guard,
                "connections": connections,
                "measured_at": measured_at,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.admin_seo_health_connections import AdminSeoHealthConnections  # noqa: PLC0415
        from ..models.admin_seo_health_guard import AdminSeoHealthGuard  # noqa: PLC0415
        from ..models.admin_seo_health_held_orgs_item import AdminSeoHealthHeldOrgsItem  # noqa: PLC0415

        d = dict(src_dict)
        held_orgs = []
        _held_orgs = d.pop("held_orgs")
        for held_orgs_item_data in _held_orgs:
            held_orgs_item = AdminSeoHealthHeldOrgsItem.from_dict(held_orgs_item_data)

            held_orgs.append(held_orgs_item)

        held_orgs_total = d.pop("held_orgs_total")

        guard = AdminSeoHealthGuard.from_dict(d.pop("guard"))

        connections = AdminSeoHealthConnections.from_dict(d.pop("connections"))

        measured_at = datetime.datetime.fromisoformat(d.pop("measured_at"))

        admin_seo_health = cls(
            held_orgs=held_orgs,
            held_orgs_total=held_orgs_total,
            guard=guard,
            connections=connections,
            measured_at=measured_at,
        )

        admin_seo_health.additional_properties = d
        return admin_seo_health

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
