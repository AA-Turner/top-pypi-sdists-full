from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="CryptoAutoRenewSettings")


@_attrs_define
class CryptoAutoRenewSettings:
    """
    Attributes:
        enabled (bool):
        configured (bool): NOWPayments is configured at all.
        login_configured (bool): The NOWPayments account login (needed to create plans) is in Vault.
        available (bool):
    """

    enabled: bool
    configured: bool
    login_configured: bool
    available: bool
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        enabled = self.enabled

        configured = self.configured

        login_configured = self.login_configured

        available = self.available

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "enabled": enabled,
                "configured": configured,
                "login_configured": login_configured,
                "available": available,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        enabled = d.pop("enabled")

        configured = d.pop("configured")

        login_configured = d.pop("login_configured")

        available = d.pop("available")

        crypto_auto_renew_settings = cls(
            enabled=enabled,
            configured=configured,
            login_configured=login_configured,
            available=available,
        )

        crypto_auto_renew_settings.additional_properties = d
        return crypto_auto_renew_settings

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
