from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.ads_next_country_reading_type_1_countries_item_tax_regime import (
    AdsNextCountryReadingType1CountriesItemTaxRegime,
)
from ..types import UNSET, Unset

T = TypeVar("T", bound="AdsNextCountryReadingType1CountriesItemTax")


@_attrs_define
class AdsNextCountryReadingType1CountriesItemTax:
    """
    Attributes:
        regime (AdsNextCountryReadingType1CountriesItemTaxRegime | Unset):
        rate_bps (int | Unset):
    """

    regime: AdsNextCountryReadingType1CountriesItemTaxRegime | Unset = UNSET
    rate_bps: int | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        regime: str | Unset = UNSET
        if not isinstance(self.regime, Unset):
            regime = self.regime.value

        rate_bps = self.rate_bps

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if regime is not UNSET:
            field_dict["regime"] = regime
        if rate_bps is not UNSET:
            field_dict["rate_bps"] = rate_bps

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        _regime = d.pop("regime", UNSET)
        regime: AdsNextCountryReadingType1CountriesItemTaxRegime | Unset
        if isinstance(_regime, Unset):
            regime = UNSET
        else:
            regime = AdsNextCountryReadingType1CountriesItemTaxRegime(_regime)

        rate_bps = d.pop("rate_bps", UNSET)

        ads_next_country_reading_type_1_countries_item_tax = cls(
            regime=regime,
            rate_bps=rate_bps,
        )

        ads_next_country_reading_type_1_countries_item_tax.additional_properties = d
        return ads_next_country_reading_type_1_countries_item_tax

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
