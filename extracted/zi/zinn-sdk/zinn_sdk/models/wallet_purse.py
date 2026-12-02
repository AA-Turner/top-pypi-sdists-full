from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.wallet_purse_purpose import WalletPursePurpose

T = TypeVar("T", bound="WalletPurse")


@_attrs_define
class WalletPurse:
    """One named purse's balance.

    Attributes:
        purpose (WalletPursePurpose): `general` is hosting, deploys and domains. A restricted purse exists so a
            discounted bundle for one product cannot be spent at face value on another. `trial` holds the one-time Cloud
            trial credit, spendable only on the trial products (entry VPS, managed Redis, Kubernetes nodes; docs/1124).
        balance_minor (int):
    """

    purpose: WalletPursePurpose
    balance_minor: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        purpose = self.purpose.value

        balance_minor = self.balance_minor

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "purpose": purpose,
                "balance_minor": balance_minor,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        purpose = WalletPursePurpose(d.pop("purpose"))

        balance_minor = d.pop("balance_minor")

        wallet_purse = cls(
            purpose=purpose,
            balance_minor=balance_minor,
        )

        wallet_purse.additional_properties = d
        return wallet_purse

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
