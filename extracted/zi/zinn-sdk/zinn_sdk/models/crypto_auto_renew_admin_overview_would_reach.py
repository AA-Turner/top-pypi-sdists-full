from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="CryptoAutoRenewAdminOverviewWouldReach")


@_attrs_define
class CryptoAutoRenewAdminOverviewWouldReach:
    """
    Attributes:
        orgs (int):
        subscriptions (int):
    """

    orgs: int
    subscriptions: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        orgs = self.orgs

        subscriptions = self.subscriptions

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "orgs": orgs,
                "subscriptions": subscriptions,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        orgs = d.pop("orgs")

        subscriptions = d.pop("subscriptions")

        crypto_auto_renew_admin_overview_would_reach = cls(
            orgs=orgs,
            subscriptions=subscriptions,
        )

        crypto_auto_renew_admin_overview_would_reach.additional_properties = d
        return crypto_auto_renew_admin_overview_would_reach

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
