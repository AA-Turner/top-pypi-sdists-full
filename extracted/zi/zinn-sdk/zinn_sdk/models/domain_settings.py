from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="DomainSettings")


@_attrs_define
class DomainSettings:
    """
    Attributes:
        registrar (str): The registrar driver holding this domain (a driver name, never a vendor id).
        auto_renew (bool): Whether we renew it before expiry. Ours, not the registrar's.
        transfer_lock (bool): Registrar transfer lock (`clientTransferProhibited`) — blocks an outbound transfer.
        dnssec_enabled (bool):
        privacy_enabled (bool): WHOIS privacy / registrant redaction, where the TLD supports it.
    """

    registrar: str
    auto_renew: bool
    transfer_lock: bool
    dnssec_enabled: bool
    privacy_enabled: bool
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        registrar = self.registrar

        auto_renew = self.auto_renew

        transfer_lock = self.transfer_lock

        dnssec_enabled = self.dnssec_enabled

        privacy_enabled = self.privacy_enabled

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "registrar": registrar,
                "auto_renew": auto_renew,
                "transfer_lock": transfer_lock,
                "dnssec_enabled": dnssec_enabled,
                "privacy_enabled": privacy_enabled,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        registrar = d.pop("registrar")

        auto_renew = d.pop("auto_renew")

        transfer_lock = d.pop("transfer_lock")

        dnssec_enabled = d.pop("dnssec_enabled")

        privacy_enabled = d.pop("privacy_enabled")

        domain_settings = cls(
            registrar=registrar,
            auto_renew=auto_renew,
            transfer_lock=transfer_lock,
            dnssec_enabled=dnssec_enabled,
            privacy_enabled=privacy_enabled,
        )

        domain_settings.additional_properties = d
        return domain_settings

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
