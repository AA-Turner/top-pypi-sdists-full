from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.server_capacity_thresholds import ServerCapacityThresholds
    from ..models.server_usage import ServerUsage


T = TypeVar("T", bound="ServerCapacity")


@_attrs_define
class ServerCapacity:
    """
    Attributes:
        available (bool):
        unavailable_reason (str):
        thresholds (ServerCapacityThresholds):
        servers (list[ServerUsage]):
        silent_workers (list[str]):
        inventory_available (bool): False when the supplier inventory could not be read - then servers that push nothing
            may be missing.
        groups (list[str]): The display groups, in the order the console shows them.
        v1_capacity_url (str): V1's own capacity page, where V1 servers are monitored.
    """

    available: bool
    unavailable_reason: str
    thresholds: ServerCapacityThresholds
    servers: list[ServerUsage]
    silent_workers: list[str]
    inventory_available: bool
    groups: list[str]
    v1_capacity_url: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        available = self.available

        unavailable_reason = self.unavailable_reason

        thresholds = self.thresholds.to_dict()

        servers = []
        for servers_item_data in self.servers:
            servers_item = servers_item_data.to_dict()
            servers.append(servers_item)

        silent_workers = self.silent_workers

        inventory_available = self.inventory_available

        groups = self.groups

        v1_capacity_url = self.v1_capacity_url

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "available": available,
                "unavailable_reason": unavailable_reason,
                "thresholds": thresholds,
                "servers": servers,
                "silent_workers": silent_workers,
                "inventory_available": inventory_available,
                "groups": groups,
                "v1_capacity_url": v1_capacity_url,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.server_capacity_thresholds import ServerCapacityThresholds  # noqa: PLC0415
        from ..models.server_usage import ServerUsage  # noqa: PLC0415

        d = dict(src_dict)
        available = d.pop("available")

        unavailable_reason = d.pop("unavailable_reason")

        thresholds = ServerCapacityThresholds.from_dict(d.pop("thresholds"))

        servers = []
        _servers = d.pop("servers")
        for servers_item_data in _servers:
            servers_item = ServerUsage.from_dict(servers_item_data)

            servers.append(servers_item)

        silent_workers = cast(list[str], d.pop("silent_workers"))

        inventory_available = d.pop("inventory_available")

        groups = cast(list[str], d.pop("groups"))

        v1_capacity_url = d.pop("v1_capacity_url")

        server_capacity = cls(
            available=available,
            unavailable_reason=unavailable_reason,
            thresholds=thresholds,
            servers=servers,
            silent_workers=silent_workers,
            inventory_available=inventory_available,
            groups=groups,
            v1_capacity_url=v1_capacity_url,
        )

        server_capacity.additional_properties = d
        return server_capacity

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
