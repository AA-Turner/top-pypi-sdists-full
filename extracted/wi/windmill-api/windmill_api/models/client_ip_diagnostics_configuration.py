from typing import TYPE_CHECKING, Any, Dict, List, Type, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.client_ip_diagnostics_configuration_client_ip_header import (
        ClientIpDiagnosticsConfigurationClientIpHeader,
    )
    from ..models.client_ip_diagnostics_configuration_trust_cloudflare import (
        ClientIpDiagnosticsConfigurationTrustCloudflare,
    )
    from ..models.client_ip_diagnostics_configuration_trusted_proxies import (
        ClientIpDiagnosticsConfigurationTrustedProxies,
    )


T = TypeVar("T", bound="ClientIpDiagnosticsConfiguration")


@_attrs_define
class ClientIpDiagnosticsConfiguration:
    """what the trust is built from; a value whose environment variable is set cannot be changed from the settings

    Attributes:
        trusted_proxies (ClientIpDiagnosticsConfigurationTrustedProxies):
        trust_cloudflare (ClientIpDiagnosticsConfigurationTrustCloudflare):
        client_ip_header (ClientIpDiagnosticsConfigurationClientIpHeader):
    """

    trusted_proxies: "ClientIpDiagnosticsConfigurationTrustedProxies"
    trust_cloudflare: "ClientIpDiagnosticsConfigurationTrustCloudflare"
    client_ip_header: "ClientIpDiagnosticsConfigurationClientIpHeader"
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
        from ..models.client_ip_diagnostics_configuration_client_ip_header import (
            ClientIpDiagnosticsConfigurationClientIpHeader,
        )
        from ..models.client_ip_diagnostics_configuration_trust_cloudflare import (
            ClientIpDiagnosticsConfigurationTrustCloudflare,
        )
        from ..models.client_ip_diagnostics_configuration_trusted_proxies import (
            ClientIpDiagnosticsConfigurationTrustedProxies,
        )

        d = src_dict.copy()
        trusted_proxies = ClientIpDiagnosticsConfigurationTrustedProxies.from_dict(d.pop("trusted_proxies"))

        trust_cloudflare = ClientIpDiagnosticsConfigurationTrustCloudflare.from_dict(d.pop("trust_cloudflare"))

        client_ip_header = ClientIpDiagnosticsConfigurationClientIpHeader.from_dict(d.pop("client_ip_header"))

        client_ip_diagnostics_configuration = cls(
            trusted_proxies=trusted_proxies,
            trust_cloudflare=trust_cloudflare,
            client_ip_header=client_ip_header,
        )

        client_ip_diagnostics_configuration.additional_properties = d
        return client_ip_diagnostics_configuration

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
