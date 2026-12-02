from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.billing_interval import BillingInterval

T = TypeVar("T", bound="CatalogPrice")


@_attrs_define
class CatalogPrice:
    """One list price for a plan, in a single interval + currency. A plan carries one entry per (interval, currency): the
    authored **USD base** plus a derived, charm-rounded price for each enabled currency once the FX refresh has run
    (docs/29 §2). Before the first refresh only the USD entry appears (the frontend falls back to USD, never an error).
    The derived prices are stable between refreshes. A derived `annual` price for a plan whose USD annual follows the
    multi-month term ruling (12 months at 20% off) is derived from that currency's own `monthly` price and rounded DOWN,
    so it is always at least 20% below twelve local months and is exactly what an annual or 12-month purchase in that
    currency is charged.

        Attributes:
            interval (BillingInterval): The recurrence a price is quoted for.
            currency (str): ISO 4217 currency code (money is minor units + this code — CLAUDE.md §2.8). Example: USD.
            amount_minor (int): The price in integer minor units of `currency` (CLAUDE.md §2.8). Example: 3000.
    """

    interval: BillingInterval
    currency: str
    amount_minor: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        interval = self.interval.value

        currency = self.currency

        amount_minor = self.amount_minor

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "interval": interval,
                "currency": currency,
                "amount_minor": amount_minor,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        interval = BillingInterval(d.pop("interval"))

        currency = d.pop("currency")

        amount_minor = d.pop("amount_minor")

        catalog_price = cls(
            interval=interval,
            currency=currency,
            amount_minor=amount_minor,
        )

        catalog_price.additional_properties = d
        return catalog_price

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
