from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="SeoOriginalityQuote")


@_attrs_define
class SeoOriginalityQuote:
    """
    Attributes:
        unit (str):  Example: originality_phrase.
        units (int):
        price_micros (int): One sentence, USD micros.
        cost_micros (int): The whole check, USD micros.
        currency (str):  Example: USD.
    """

    unit: str
    units: int
    price_micros: int
    cost_micros: int
    currency: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        unit = self.unit

        units = self.units

        price_micros = self.price_micros

        cost_micros = self.cost_micros

        currency = self.currency

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "unit": unit,
                "units": units,
                "price_micros": price_micros,
                "cost_micros": cost_micros,
                "currency": currency,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        unit = d.pop("unit")

        units = d.pop("units")

        price_micros = d.pop("price_micros")

        cost_micros = d.pop("cost_micros")

        currency = d.pop("currency")

        seo_originality_quote = cls(
            unit=unit,
            units=units,
            price_micros=price_micros,
            cost_micros=cost_micros,
            currency=currency,
        )

        seo_originality_quote.additional_properties = d
        return seo_originality_quote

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
