from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.admin_overview_fleet_hosts_item_status import AdminOverviewFleetHostsItemStatus

T = TypeVar("T", bound="AdminOverviewFleetHostsItem")


@_attrs_define
class AdminOverviewFleetHostsItem:
    """
    Attributes:
        id (UUID):
        hostname (str):
        region (str):
        status (AdminOverviewFleetHostsItemStatus):
        cpu_pct (int | None):
        drain (bool):
    """

    id: UUID
    hostname: str
    region: str
    status: AdminOverviewFleetHostsItemStatus
    cpu_pct: int | None
    drain: bool
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        hostname = self.hostname

        region = self.region

        status = self.status.value

        cpu_pct: int | None
        cpu_pct = self.cpu_pct

        drain = self.drain

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "hostname": hostname,
                "region": region,
                "status": status,
                "cpu_pct": cpu_pct,
                "drain": drain,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        hostname = d.pop("hostname")

        region = d.pop("region")

        status = AdminOverviewFleetHostsItemStatus(d.pop("status"))

        def _parse_cpu_pct(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        cpu_pct = _parse_cpu_pct(d.pop("cpu_pct"))

        drain = d.pop("drain")

        admin_overview_fleet_hosts_item = cls(
            id=id,
            hostname=hostname,
            region=region,
            status=status,
            cpu_pct=cpu_pct,
            drain=drain,
        )

        admin_overview_fleet_hosts_item.additional_properties = d
        return admin_overview_fleet_hosts_item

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
