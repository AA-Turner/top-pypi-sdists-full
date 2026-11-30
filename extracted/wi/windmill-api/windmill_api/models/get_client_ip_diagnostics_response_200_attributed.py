from typing import TYPE_CHECKING, Any, Dict, List, Type, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.get_client_ip_diagnostics_response_200_attributed_hosts_item import (
        GetClientIpDiagnosticsResponse200AttributedHostsItem,
    )


T = TypeVar("T", bound="GetClientIpDiagnosticsResponse200Attributed")


@_attrs_define
class GetClientIpDiagnosticsResponse200Attributed:
    """absent when it is the enforced view, which it differs from only by Cloudflare

    Attributes:
        networks (List[str]):
        hosts (List['GetClientIpDiagnosticsResponse200AttributedHostsItem']):
        cloudflare (bool):
    """

    networks: List[str]
    hosts: List["GetClientIpDiagnosticsResponse200AttributedHostsItem"]
    cloudflare: bool
    additional_properties: Dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        networks = self.networks

        hosts = []
        for hosts_item_data in self.hosts:
            hosts_item = hosts_item_data.to_dict()

            hosts.append(hosts_item)

        cloudflare = self.cloudflare

        field_dict: Dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "networks": networks,
                "hosts": hosts,
                "cloudflare": cloudflare,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: Type[T], src_dict: Dict[str, Any]) -> T:
        from ..models.get_client_ip_diagnostics_response_200_attributed_hosts_item import (
            GetClientIpDiagnosticsResponse200AttributedHostsItem,
        )

        d = src_dict.copy()
        networks = cast(List[str], d.pop("networks"))

        hosts = []
        _hosts = d.pop("hosts")
        for hosts_item_data in _hosts:
            hosts_item = GetClientIpDiagnosticsResponse200AttributedHostsItem.from_dict(hosts_item_data)

            hosts.append(hosts_item)

        cloudflare = d.pop("cloudflare")

        get_client_ip_diagnostics_response_200_attributed = cls(
            networks=networks,
            hosts=hosts,
            cloudflare=cloudflare,
        )

        get_client_ip_diagnostics_response_200_attributed.additional_properties = d
        return get_client_ip_diagnostics_response_200_attributed

    @property
    def additional_keys(self) -> List[str]:
        return list(self.additional_properties.keys())

    def __getitem__(self, key: str) -> Any:
        return self.additional_properties[key]

    def __setitem__(self, key: str, value: Any) -> None:
        self.additional_properties[key] = value

    def __delitem__(self, key: str) -> None:
        del self.additional_properties[key]

    def __contains__(self, key: str) -> bool:
        return key in self.additional_properties
