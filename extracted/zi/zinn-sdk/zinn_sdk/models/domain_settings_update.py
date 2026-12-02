from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="DomainSettingsUpdate")


@_attrs_define
class DomainSettingsUpdate:
    """A partial change. An omitted field is left as it is — it is never treated as `false`, so a client sending one toggle
    cannot silently clear another.

        Attributes:
            auto_renew (bool | Unset):
            transfer_lock (bool | Unset):
            dnssec_enabled (bool | Unset):
            privacy_enabled (bool | Unset):
    """

    auto_renew: bool | Unset = UNSET
    transfer_lock: bool | Unset = UNSET
    dnssec_enabled: bool | Unset = UNSET
    privacy_enabled: bool | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        auto_renew = self.auto_renew

        transfer_lock = self.transfer_lock

        dnssec_enabled = self.dnssec_enabled

        privacy_enabled = self.privacy_enabled

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if auto_renew is not UNSET:
            field_dict["auto_renew"] = auto_renew
        if transfer_lock is not UNSET:
            field_dict["transfer_lock"] = transfer_lock
        if dnssec_enabled is not UNSET:
            field_dict["dnssec_enabled"] = dnssec_enabled
        if privacy_enabled is not UNSET:
            field_dict["privacy_enabled"] = privacy_enabled

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        auto_renew = d.pop("auto_renew", UNSET)

        transfer_lock = d.pop("transfer_lock", UNSET)

        dnssec_enabled = d.pop("dnssec_enabled", UNSET)

        privacy_enabled = d.pop("privacy_enabled", UNSET)

        domain_settings_update = cls(
            auto_renew=auto_renew,
            transfer_lock=transfer_lock,
            dnssec_enabled=dnssec_enabled,
            privacy_enabled=privacy_enabled,
        )

        domain_settings_update.additional_properties = d
        return domain_settings_update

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
