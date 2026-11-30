from typing import TYPE_CHECKING, Any, Dict, List, Type, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.get_client_ip_diagnostics_response_200_configuration_client_ip_header import (
        GetClientIpDiagnosticsResponse200ConfigurationClientIpHeader,
    )
    from ..models.get_client_ip_diagnostics_response_200_configuration_trust_cloudflare import (
        GetClientIpDiagnosticsResponse200ConfigurationTrustCloudflare,
    )
    from ..models.get_client_ip_diagnostics_response_200_configuration_trusted_proxies import (
        GetClientIpDiagnosticsResponse200ConfigurationTrustedProxies,
    )


T = TypeVar("T", bound="GetClientIpDiagnosticsResponse200Configuration")


@_attrs_define
class GetClientIpDiagnosticsResponse200Configuration:
    """what the trust is built from; a value whose environment variable is set cannot be changed from the settings

    Attributes:
        trusted_proxies (GetClientIpDiagnosticsResponse200ConfigurationTrustedProxies):
        trust_cloudflare (GetClientIpDiagnosticsResponse200ConfigurationTrustCloudflare):
        client_ip_header (GetClientIpDiagnosticsResponse200ConfigurationClientIpHeader):
    """

    trusted_proxies: "GetClientIpDiagnosticsResponse200ConfigurationTrustedProxies"
    trust_cloudflare: "GetClientIpDiagnosticsResponse200ConfigurationTrustCloudflare"
    client_ip_header: "GetClientIpDiagnosticsResponse200ConfigurationClientIpHeader"
    additional_properties: Dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        trusted_proxies = self.trusted_proxies.to_dict()

        trust_cloudflare = self.trust_cloudflare.to_dict()

        client_ip_header = self.client_ip_header.to_dict()

        field_dict: Dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "trusted_proxies": trusted_proxies,
                "trust_cloudflare": trust_cloudflare,
                "client_ip_header": client_ip_header,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: Type[T], src_dict: Dict[str, Any]) -> T:
        from ..models.get_client_ip_diagnostics_response_200_configuration_client_ip_header import (
            GetClientIpDiagnosticsResponse200ConfigurationClientIpHeader,
        )
        from ..models.get_client_ip_diagnostics_response_200_configuration_trust_cloudflare import (
            GetClientIpDiagnosticsResponse200ConfigurationTrustCloudflare,
        )
        from ..models.get_client_ip_diagnostics_response_200_configuration_trusted_proxies import (
            GetClientIpDiagnosticsResponse200ConfigurationTrustedProxies,
        )

        d = src_dict.copy()
        trusted_proxies = GetClientIpDiagnosticsResponse200ConfigurationTrustedProxies.from_dict(
            d.pop("trusted_proxies")
        )

        trust_cloudflare = GetClientIpDiagnosticsResponse200ConfigurationTrustCloudflare.from_dict(
            d.pop("trust_cloudflare")
        )

        client_ip_header = GetClientIpDiagnosticsResponse200ConfigurationClientIpHeader.from_dict(
            d.pop("client_ip_header")
        )

        get_client_ip_diagnostics_response_200_configuration = cls(
            trusted_proxies=trusted_proxies,
            trust_cloudflare=trust_cloudflare,
            client_ip_header=client_ip_header,
        )

        get_client_ip_diagnostics_response_200_configuration.additional_properties = d
        return get_client_ip_diagnostics_response_200_configuration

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
