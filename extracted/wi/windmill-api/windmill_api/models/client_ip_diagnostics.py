from typing import TYPE_CHECKING, Any, Dict, List, Type, TypeVar, Union

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.client_ip_diagnostics_attributed import ClientIpDiagnosticsAttributed
    from ..models.client_ip_diagnostics_configuration import ClientIpDiagnosticsConfiguration
    from ..models.client_ip_diagnostics_enforced import ClientIpDiagnosticsEnforced
    from ..models.client_ip_diagnostics_forwarders_item import ClientIpDiagnosticsForwardersItem


T = TypeVar("T", bound="ClientIpDiagnostics")


@_attrs_define
class ClientIpDiagnostics:
    """
    Attributes:
        trusted_proxies_set (bool):
        private_ranges_trusted (bool): a whole private range is trusted, so any host on the private network can name its
            own client address
        enforced (ClientIpDiagnosticsEnforced):
        configuration (ClientIpDiagnosticsConfiguration): what the trust is built from; a value whose environment
            variable is set cannot be changed from the settings
        forwarders (List['ClientIpDiagnosticsForwardersItem']):
        peer (Union[Unset, None, str]):
        forwarding_header (Union[Unset, None, str]):
        client_ip (Union[Unset, None, str]): as audit entries and the login rate limit record it
        enforced_client_ip (Union[Unset, None, str]): as token IP allowlists see it
        client_ip_header (Union[Unset, None, str]):
        attributed (Union[Unset, None, ClientIpDiagnosticsAttributed]): absent when it is the enforced view, which it
            differs from only by Cloudflare
    """

    trusted_proxies_set: bool
    private_ranges_trusted: bool
    enforced: "ClientIpDiagnosticsEnforced"
    configuration: "ClientIpDiagnosticsConfiguration"
    forwarders: List["ClientIpDiagnosticsForwardersItem"]
    peer: Union[Unset, None, str] = UNSET
    forwarding_header: Union[Unset, None, str] = UNSET
    client_ip: Union[Unset, None, str] = UNSET
    enforced_client_ip: Union[Unset, None, str] = UNSET
    client_ip_header: Union[Unset, None, str] = UNSET
    attributed: Union[Unset, None, "ClientIpDiagnosticsAttributed"] = UNSET
    additional_properties: Dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        trusted_proxies_set = self.trusted_proxies_set
        private_ranges_trusted = self.private_ranges_trusted
        enforced = self.enforced.to_dict()

        configuration = self.configuration.to_dict()

        forwarders = []
        for forwarders_item_data in self.forwarders:
            forwarders_item = forwarders_item_data.to_dict()

            forwarders.append(forwarders_item)

        peer = self.peer
        forwarding_header = self.forwarding_header
        client_ip = self.client_ip
        enforced_client_ip = self.enforced_client_ip
        client_ip_header = self.client_ip_header
        attributed: Union[Unset, None, Dict[str, Any]] = UNSET
        if not isinstance(self.attributed, Unset):
            attributed = self.attributed.to_dict() if self.attributed else None

        field_dict: Dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "trusted_proxies_set": trusted_proxies_set,
                "private_ranges_trusted": private_ranges_trusted,
                "enforced": enforced,
                "configuration": configuration,
                "forwarders": forwarders,
            }
        )
        if peer is not UNSET:
            field_dict["peer"] = peer
        if forwarding_header is not UNSET:
            field_dict["forwarding_header"] = forwarding_header
        if client_ip is not UNSET:
            field_dict["client_ip"] = client_ip
        if enforced_client_ip is not UNSET:
            field_dict["enforced_client_ip"] = enforced_client_ip
        if client_ip_header is not UNSET:
            field_dict["client_ip_header"] = client_ip_header
        if attributed is not UNSET:
            field_dict["attributed"] = attributed

        return field_dict

    @classmethod
    def from_dict(cls: Type[T], src_dict: Dict[str, Any]) -> T:
        from ..models.client_ip_diagnostics_attributed import ClientIpDiagnosticsAttributed
        from ..models.client_ip_diagnostics_configuration import ClientIpDiagnosticsConfiguration
        from ..models.client_ip_diagnostics_enforced import ClientIpDiagnosticsEnforced
        from ..models.client_ip_diagnostics_forwarders_item import ClientIpDiagnosticsForwardersItem

        d = src_dict.copy()
        trusted_proxies_set = d.pop("trusted_proxies_set")

        private_ranges_trusted = d.pop("private_ranges_trusted")

        enforced = ClientIpDiagnosticsEnforced.from_dict(d.pop("enforced"))

        configuration = ClientIpDiagnosticsConfiguration.from_dict(d.pop("configuration"))

        forwarders = []
        _forwarders = d.pop("forwarders")
        for forwarders_item_data in _forwarders:
            forwarders_item = ClientIpDiagnosticsForwardersItem.from_dict(forwarders_item_data)

            forwarders.append(forwarders_item)

        peer = d.pop("peer", UNSET)

        forwarding_header = d.pop("forwarding_header", UNSET)

        client_ip = d.pop("client_ip", UNSET)

        enforced_client_ip = d.pop("enforced_client_ip", UNSET)

        client_ip_header = d.pop("client_ip_header", UNSET)

        _attributed = d.pop("attributed", UNSET)
        attributed: Union[Unset, None, ClientIpDiagnosticsAttributed]
        if _attributed is None:
            attributed = None
        elif isinstance(_attributed, Unset):
            attributed = UNSET
        else:
            attributed = ClientIpDiagnosticsAttributed.from_dict(_attributed)

        client_ip_diagnostics = cls(
            trusted_proxies_set=trusted_proxies_set,
            private_ranges_trusted=private_ranges_trusted,
            enforced=enforced,
            configuration=configuration,
            forwarders=forwarders,
            peer=peer,
            forwarding_header=forwarding_header,
            client_ip=client_ip,
            enforced_client_ip=enforced_client_ip,
            client_ip_header=client_ip_header,
            attributed=attributed,
        )

        client_ip_diagnostics.additional_properties = d
        return client_ip_diagnostics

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
