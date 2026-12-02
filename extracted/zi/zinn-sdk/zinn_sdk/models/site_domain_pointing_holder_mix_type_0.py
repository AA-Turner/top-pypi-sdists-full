from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.dns_holder_mix_hostname import DnsHolderMixHostname


T = TypeVar("T", bound="SiteDomainPointingHolderMixType0")


@_attrs_define
class SiteDomainPointingHolderMixType0:
    """Hostnames that publish the parking holder's addresses AND the site's own target, so some visitors get the holder
    page (s1014 DNSSTATE). Null when none. `POST /v1/domains/{domainId}/dns/holder-rows/remove` deletes the holder rows.

        Attributes:
            domain_id (UUID):
            hostnames (list[DnsHolderMixHostname]):
    """

    domain_id: UUID
    hostnames: list[DnsHolderMixHostname]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        domain_id = str(self.domain_id)

        hostnames = []
        for hostnames_item_data in self.hostnames:
            hostnames_item = hostnames_item_data.to_dict()
            hostnames.append(hostnames_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "domain_id": domain_id,
                "hostnames": hostnames,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.dns_holder_mix_hostname import DnsHolderMixHostname  # noqa: PLC0415

        d = dict(src_dict)
        domain_id = UUID(d.pop("domain_id"))

        hostnames = []
        _hostnames = d.pop("hostnames")
        for hostnames_item_data in _hostnames:
            hostnames_item = DnsHolderMixHostname.from_dict(hostnames_item_data)

            hostnames.append(hostnames_item)

        site_domain_pointing_holder_mix_type_0 = cls(
            domain_id=domain_id,
            hostnames=hostnames,
        )

        site_domain_pointing_holder_mix_type_0.additional_properties = d
        return site_domain_pointing_holder_mix_type_0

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
