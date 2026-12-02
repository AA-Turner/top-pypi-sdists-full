from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="BillingCurrencyChange")


@_attrs_define
class BillingCurrencyChange:
    """
    Attributes:
        currency (str): ISO-4217, the currency to invoice this organization in from now on. Must be one we can actually
            charge — enabled in the registry, not policy-blocked, and presentable by at least one gateway. Anything else is
            refused with a 422 telling the customer to pick from the list. Example: EUR.
        dry_run (bool | Unset): Compute the change and report it **without applying it**. ⭐ The preview runs the real
            conversion in a transaction it rolls back, so the figures a customer confirms are the figures they get. Default:
            False.
    """

    currency: str
    dry_run: bool | Unset = False
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        currency = self.currency

        dry_run = self.dry_run

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "currency": currency,
            }
        )
        if dry_run is not UNSET:
            field_dict["dry_run"] = dry_run

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        currency = d.pop("currency")

        dry_run = d.pop("dry_run", UNSET)

        billing_currency_change = cls(
            currency=currency,
            dry_run=dry_run,
        )

        billing_currency_change.additional_properties = d
        return billing_currency_change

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
