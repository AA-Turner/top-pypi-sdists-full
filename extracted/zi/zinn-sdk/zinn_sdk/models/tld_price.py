from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="TldPrice")


@_attrs_define
class TldPrice:
    """Flat registrar pricing for one TLD in the caller's display currency. Integer minor units + ISO-4217 code (— money is
    never a float). All four money fields share one currency by construction.

        Attributes:
            tld (str): The TLD without a leading dot (`com`, `co.uk`) — as `TldOffer` stores it.
            register_minor (int):
            renew_minor (int):
            transfer_minor (int):
            transfer_payable_minor (int | None): What a transfer-in of this extension costs under the live free-transfer
                offer, in the same currency: `0` = free; above the offer's ceiling, the difference the customer pays. `null`
                when the offer does not reach this extension (excluded, or no live offer). `transfer_minor` stays the list
                price.
            transfer_supported (bool): Whether this extension can be transferred in at all, by the rule the transfer pre-
                flight applies. When `false` the transfer amounts mean nothing (they may be `0`).
            currency (str): ISO 4217 currency code (money is minor units + this code). Example: USD.
    """

    tld: str
    register_minor: int
    renew_minor: int
    transfer_minor: int
    transfer_payable_minor: int | None
    transfer_supported: bool
    currency: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        tld = self.tld

        register_minor = self.register_minor

        renew_minor = self.renew_minor

        transfer_minor = self.transfer_minor

        transfer_payable_minor: int | None
        transfer_payable_minor = self.transfer_payable_minor

        transfer_supported = self.transfer_supported

        currency = self.currency

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "tld": tld,
                "register_minor": register_minor,
                "renew_minor": renew_minor,
                "transfer_minor": transfer_minor,
                "transfer_payable_minor": transfer_payable_minor,
                "transfer_supported": transfer_supported,
                "currency": currency,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        tld = d.pop("tld")

        register_minor = d.pop("register_minor")

        renew_minor = d.pop("renew_minor")

        transfer_minor = d.pop("transfer_minor")

        def _parse_transfer_payable_minor(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        transfer_payable_minor = _parse_transfer_payable_minor(d.pop("transfer_payable_minor"))

        transfer_supported = d.pop("transfer_supported")

        currency = d.pop("currency")

        tld_price = cls(
            tld=tld,
            register_minor=register_minor,
            renew_minor=renew_minor,
            transfer_minor=transfer_minor,
            transfer_payable_minor=transfer_payable_minor,
            transfer_supported=transfer_supported,
            currency=currency,
        )

        tld_price.additional_properties = d
        return tld_price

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
