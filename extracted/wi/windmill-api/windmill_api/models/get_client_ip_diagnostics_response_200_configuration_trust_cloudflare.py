from typing import Any, Dict, List, Type, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="GetClientIpDiagnosticsResponse200ConfigurationTrustCloudflare")


@_attrs_define
class GetClientIpDiagnosticsResponse200ConfigurationTrustCloudflare:
    """
    Attributes:
        value (bool):
        from_env (bool):
    """

    value: bool
    from_env: bool
    additional_properties: Dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        value = self.value
        from_env = self.from_env

        field_dict: Dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "value": value,
                "from_env": from_env,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: Type[T], src_dict: Dict[str, Any]) -> T:
        d = src_dict.copy()
        value = d.pop("value")

        from_env = d.pop("from_env")

        get_client_ip_diagnostics_response_200_configuration_trust_cloudflare = cls(
            value=value,
            from_env=from_env,
        )

        get_client_ip_diagnostics_response_200_configuration_trust_cloudflare.additional_properties = d
        return get_client_ip_diagnostics_response_200_configuration_trust_cloudflare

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
