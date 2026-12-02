from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="TldPrice")


@_attrs_define
class TldPrice:
    """Flat registrar pricing for one TLD in the caller's display currency. Integer minor units + ISO-4217 code (CLAUDE.md
    §2.8 — money is never a float). All four money fields share one currency by construction.

        Attributes:
            tld (str): The TLD without a leading dot (`com`, `co.uk`) — as `TldOffer` stores it.
            register_minor (int):
            renew_minor (int):
            transfer_minor (int):
            currency (str): ISO 4217 currency code (money is minor units + this code — CLAUDE.md §2.8). Example: USD.
    """

    tld: str
    register_minor: int
    renew_minor: int
    transfer_minor: int
    currency: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        tld = self.tld

        register_minor = self.register_minor

        renew_minor = self.renew_minor

        transfer_minor = self.transfer_minor

        currency = self.currency

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "tld": tld,
                "register_minor": register_minor,
                "renew_minor": renew_minor,
                "transfer_minor": transfer_minor,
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

        currency = d.pop("currency")

        tld_price = cls(
            tld=tld,
            register_minor=register_minor,
            renew_minor=renew_minor,
            transfer_minor=transfer_minor,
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
