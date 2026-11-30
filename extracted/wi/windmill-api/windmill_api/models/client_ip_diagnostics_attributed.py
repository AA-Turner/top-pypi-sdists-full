from typing import TYPE_CHECKING, Any, Dict, List, Type, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.client_ip_diagnostics_attributed_hosts_item import ClientIpDiagnosticsAttributedHostsItem


T = TypeVar("T", bound="ClientIpDiagnosticsAttributed")


@_attrs_define
class ClientIpDiagnosticsAttributed:
    """absent when it is the enforced view, which it differs from only by Cloudflare

    Attributes:
        networks (List[str]):
        hosts (List['ClientIpDiagnosticsAttributedHostsItem']):
        cloudflare (bool):
    """

    networks: List[str]
    hosts: List["ClientIpDiagnosticsAttributedHostsItem"]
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
        from ..models.client_ip_diagnostics_attributed_hosts_item import ClientIpDiagnosticsAttributedHostsItem

        d = src_dict.copy()
        networks = cast(List[str], d.pop("networks"))

        hosts = []
        _hosts = d.pop("hosts")
        for hosts_item_data in _hosts:
            hosts_item = ClientIpDiagnosticsAttributedHostsItem.from_dict(hosts_item_data)

            hosts.append(hosts_item)

        cloudflare = d.pop("cloudflare")

        client_ip_diagnostics_attributed = cls(
            networks=networks,
            hosts=hosts,
            cloudflare=cloudflare,
        )

        client_ip_diagnostics_attributed.additional_properties = d
        return client_ip_diagnostics_attributed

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
