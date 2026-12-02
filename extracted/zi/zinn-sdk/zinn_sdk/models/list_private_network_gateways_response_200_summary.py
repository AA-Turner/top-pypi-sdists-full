from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="ListPrivateNetworkGatewaysResponse200Summary")


@_attrs_define
class ListPrivateNetworkGatewaysResponse200Summary:
    """
    Attributes:
        gateways (int):
        healthy (int):
        needs_attention (int):
        active_devices (int):
        orgs (int):
    """

    gateways: int
    healthy: int
    needs_attention: int
    active_devices: int
    orgs: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        gateways = self.gateways

        healthy = self.healthy

        needs_attention = self.needs_attention

        active_devices = self.active_devices

        orgs = self.orgs

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "gateways": gateways,
                "healthy": healthy,
                "needs_attention": needs_attention,
                "active_devices": active_devices,
                "orgs": orgs,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        gateways = d.pop("gateways")

        healthy = d.pop("healthy")

        needs_attention = d.pop("needs_attention")

        active_devices = d.pop("active_devices")

        orgs = d.pop("orgs")

        list_private_network_gateways_response_200_summary = cls(
            gateways=gateways,
            healthy=healthy,
            needs_attention=needs_attention,
            active_devices=active_devices,
            orgs=orgs,
        )

        list_private_network_gateways_response_200_summary.additional_properties = d
        return list_private_network_gateways_response_200_summary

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
