from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="MigrationDiscoveryRoute")


@_attrs_define
class MigrationDiscoveryRoute:
    """One way in, and whether it answered. ⛔ Tri-state: `checked: false` means we never got to try (the hostname was
    refused, or the budget was spent), which is **not** `open: false`.

        Attributes:
            route (str): The `MigrationSource` this port is a way in for.
            port (int):
            open_ (bool):
            checked (bool):
    """

    route: str
    port: int
    open_: bool
    checked: bool
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        route = self.route

        port = self.port

        open_ = self.open_

        checked = self.checked

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "route": route,
                "port": port,
                "open": open_,
                "checked": checked,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        route = d.pop("route")

        port = d.pop("port")

        open_ = d.pop("open")

        checked = d.pop("checked")

        migration_discovery_route = cls(
            route=route,
            port=port,
            open_=open_,
            checked=checked,
        )

        migration_discovery_route.additional_properties = d
        return migration_discovery_route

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
