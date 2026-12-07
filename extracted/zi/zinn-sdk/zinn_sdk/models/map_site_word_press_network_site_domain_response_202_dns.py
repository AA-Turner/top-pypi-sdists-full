from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.map_site_word_press_network_site_domain_response_202_dns_status import (
    MapSiteWordPressNetworkSiteDomainResponse202DnsStatus,
)
from ..models.map_site_word_press_network_site_domain_response_202_dns_type import (
    MapSiteWordPressNetworkSiteDomainResponse202DnsType,
)

T = TypeVar("T", bound="MapSiteWordPressNetworkSiteDomainResponse202Dns")


@_attrs_define
class MapSiteWordPressNetworkSiteDomainResponse202Dns:
    """
    Attributes:
        status (MapSiteWordPressNetworkSiteDomainResponse202DnsStatus):
        name (str):  Example: shop.example.com.
        type_ (MapSiteWordPressNetworkSiteDomainResponse202DnsType):
        value (str): The address the name must point at. Example: 203.0.113.7.
    """

    status: MapSiteWordPressNetworkSiteDomainResponse202DnsStatus
    name: str
    type_: MapSiteWordPressNetworkSiteDomainResponse202DnsType
    value: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        status = self.status.value

        name = self.name

        type_ = self.type_.value

        value = self.value

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "status": status,
                "name": name,
                "type": type_,
                "value": value,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        status = MapSiteWordPressNetworkSiteDomainResponse202DnsStatus(d.pop("status"))

        name = d.pop("name")

        type_ = MapSiteWordPressNetworkSiteDomainResponse202DnsType(d.pop("type"))

        value = d.pop("value")

        map_site_word_press_network_site_domain_response_202_dns = cls(
            status=status,
            name=name,
            type_=type_,
            value=value,
        )

        map_site_word_press_network_site_domain_response_202_dns.additional_properties = d
        return map_site_word_press_network_site_domain_response_202_dns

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
