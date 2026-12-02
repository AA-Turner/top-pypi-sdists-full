from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="SiteProviderAccount")


@_attrs_define
class SiteProviderAccount:
    """
    Attributes:
        category (str): The driver category this placement is for (cdn, dns, edge_host, ...).
        account_id (UUID):
        account_label (str): Our own short name for the account, e.g. "cf-031".
        vendor (str):
        account_ref (str): What the VENDOR calls this account, e.g. "Cf31@pbn.ltd's Account" — the string an operator
            sees after logging in. Blank when the pool never recorded one.
    """

    category: str
    account_id: UUID
    account_label: str
    vendor: str
    account_ref: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        category = self.category

        account_id = str(self.account_id)

        account_label = self.account_label

        vendor = self.vendor

        account_ref = self.account_ref

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "category": category,
                "account_id": account_id,
                "account_label": account_label,
                "vendor": vendor,
                "account_ref": account_ref,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        category = d.pop("category")

        account_id = UUID(d.pop("account_id"))

        account_label = d.pop("account_label")

        vendor = d.pop("vendor")

        account_ref = d.pop("account_ref")

        site_provider_account = cls(
            category=category,
            account_id=account_id,
            account_label=account_label,
            vendor=vendor,
            account_ref=account_ref,
        )

        site_provider_account.additional_properties = d
        return site_provider_account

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
