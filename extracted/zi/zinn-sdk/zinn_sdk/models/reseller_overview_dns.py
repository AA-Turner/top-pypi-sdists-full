from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="ResellerOverviewDns")


@_attrs_define
class ResellerOverviewDns:
    """
    Attributes:
        fleet_nameservers (list[str]):
        platform_nameservers (list[str]):
        own_nameservers (list[str]): The reseller's own nameservers when they are in force (the pair a client's domain
            is delegated to). Empty means clients get fleet_nameservers.
        own_manage_route (str):
        manage_route (str):
    """

    fleet_nameservers: list[str]
    platform_nameservers: list[str]
    own_nameservers: list[str]
    own_manage_route: str
    manage_route: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        fleet_nameservers = self.fleet_nameservers

        platform_nameservers = self.platform_nameservers

        own_nameservers = self.own_nameservers

        own_manage_route = self.own_manage_route

        manage_route = self.manage_route

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "fleet_nameservers": fleet_nameservers,
                "platform_nameservers": platform_nameservers,
                "own_nameservers": own_nameservers,
                "own_manage_route": own_manage_route,
                "manage_route": manage_route,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        fleet_nameservers = cast(list[str], d.pop("fleet_nameservers"))

        platform_nameservers = cast(list[str], d.pop("platform_nameservers"))

        own_nameservers = cast(list[str], d.pop("own_nameservers"))

        own_manage_route = d.pop("own_manage_route")

        manage_route = d.pop("manage_route")

        reseller_overview_dns = cls(
            fleet_nameservers=fleet_nameservers,
            platform_nameservers=platform_nameservers,
            own_nameservers=own_nameservers,
            own_manage_route=own_manage_route,
            manage_route=manage_route,
        )

        reseller_overview_dns.additional_properties = d
        return reseller_overview_dns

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
