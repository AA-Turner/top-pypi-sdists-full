from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.brand_serp_quote_currency import BrandSerpQuoteCurrency
from ..models.brand_serp_quote_unit import BrandSerpQuoteUnit

T = TypeVar("T", bound="BrandSerpQuote")


@_attrs_define
class BrandSerpQuote:
    """What brand page 1 costs, read from the live per-check Zinn® credit price row — the same product the run debits, so
    the quote is the charge. USD micros (a check is under two cents, which minor units cannot express).

        Attributes:
            unit (BrandSerpQuoteUnit):
            price_micros (int): One check of one search.
            units_per_run (int): Searches checked each run.
            per_run_micros (int):
            cadence_days (int):
            monthly_micros (int): A month of runs at this cadence (365/12 days).
            currency (BrandSerpQuoteCurrency):
    """

    unit: BrandSerpQuoteUnit
    price_micros: int
    units_per_run: int
    per_run_micros: int
    cadence_days: int
    monthly_micros: int
    currency: BrandSerpQuoteCurrency
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        unit = self.unit.value

        price_micros = self.price_micros

        units_per_run = self.units_per_run

        per_run_micros = self.per_run_micros

        cadence_days = self.cadence_days

        monthly_micros = self.monthly_micros

        currency = self.currency.value

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "unit": unit,
                "price_micros": price_micros,
                "units_per_run": units_per_run,
                "per_run_micros": per_run_micros,
                "cadence_days": cadence_days,
                "monthly_micros": monthly_micros,
                "currency": currency,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        unit = BrandSerpQuoteUnit(d.pop("unit"))

        price_micros = d.pop("price_micros")

        units_per_run = d.pop("units_per_run")

        per_run_micros = d.pop("per_run_micros")

        cadence_days = d.pop("cadence_days")

        monthly_micros = d.pop("monthly_micros")

        currency = BrandSerpQuoteCurrency(d.pop("currency"))

        brand_serp_quote = cls(
            unit=unit,
            price_micros=price_micros,
            units_per_run=units_per_run,
            per_run_micros=per_run_micros,
            cadence_days=cadence_days,
            monthly_micros=monthly_micros,
            currency=currency,
        )

        brand_serp_quote.additional_properties = d
        return brand_serp_quote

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
