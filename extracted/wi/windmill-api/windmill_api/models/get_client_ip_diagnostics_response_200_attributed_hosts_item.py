from typing import Any, Dict, List, Type, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="GetClientIpDiagnosticsResponse200AttributedHostsItem")


@_attrs_define
class GetClientIpDiagnosticsResponse200AttributedHostsItem:
    """
    Attributes:
        name (str):
        addresses (List[str]):
    """

    name: str
    addresses: List[str]
    additional_properties: Dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        name = self.name
        addresses = self.addresses

        field_dict: Dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "name": name,
                "addresses": addresses,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: Type[T], src_dict: Dict[str, Any]) -> T:
        d = src_dict.copy()
        name = d.pop("name")

        addresses = cast(List[str], d.pop("addresses"))

        get_client_ip_diagnostics_response_200_attributed_hosts_item = cls(
            name=name,
            addresses=addresses,
        )

        get_client_ip_diagnostics_response_200_attributed_hosts_item.additional_properties = d
        return get_client_ip_diagnostics_response_200_attributed_hosts_item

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
