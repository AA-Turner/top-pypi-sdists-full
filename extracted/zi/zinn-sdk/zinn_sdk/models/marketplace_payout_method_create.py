from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.marketplace_payout_method_create_rail import MarketplacePayoutMethodCreateRail
from ..types import UNSET, Unset

T = TypeVar("T", bound="MarketplacePayoutMethodCreate")


@_attrs_define
class MarketplacePayoutMethodCreate:
    """
    Attributes:
        rail (MarketplacePayoutMethodCreateRail): ⚖️ Owner, 2026-10-25: sellers are paid by PayPal, bank (Stripe) or
            crypto (NOWPayments) only. PayPal and crypto are added here with the account's e-mail; bank is set up with
            `startMarketplaceVendorBankOnboarding`. Anything else — Payoneer included — is refused
            (`PAYOUT_METHOD_NOT_OFFERED`).
        destination (str | Unset): The e-mail address of the PayPal account, or the e-mail the crypto payout is sent to
            (NOWPayments → ChangeNOW PRO).
        network (str | Unset): Historical. Crypto is now paid to an e-mail address through NOWPayments (ChangeNOW PRO),
            never to a wallet — a non-empty network is refused (`CRYPTO_IS_PAID_BY_EMAIL`).
        label (str | Unset):
    """

    rail: MarketplacePayoutMethodCreateRail
    destination: str | Unset = UNSET
    network: str | Unset = UNSET
    label: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        rail = self.rail.value

        destination = self.destination

        network = self.network

        label = self.label

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "rail": rail,
            }
        )
        if destination is not UNSET:
            field_dict["destination"] = destination
        if network is not UNSET:
            field_dict["network"] = network
        if label is not UNSET:
            field_dict["label"] = label

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        rail = MarketplacePayoutMethodCreateRail(d.pop("rail"))

        destination = d.pop("destination", UNSET)

        network = d.pop("network", UNSET)

        label = d.pop("label", UNSET)

        marketplace_payout_method_create = cls(
            rail=rail,
            destination=destination,
            network=network,
            label=label,
        )

        marketplace_payout_method_create.additional_properties = d
        return marketplace_payout_method_create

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
