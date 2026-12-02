from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.seo_account_unit_prices_item_unit import SeoAccountUnitPricesItemUnit

T = TypeVar("T", bound="SeoAccountUnitPricesItem")


@_attrs_define
class SeoAccountUnitPricesItem:
    """
    Attributes:
        unit (SeoAccountUnitPricesItemUnit):
        price_micros (int):
    """

    unit: SeoAccountUnitPricesItemUnit
    price_micros: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        unit = self.unit.value

        price_micros = self.price_micros

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "unit": unit,
                "price_micros": price_micros,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        unit = SeoAccountUnitPricesItemUnit(d.pop("unit"))

        price_micros = d.pop("price_micros")

        seo_account_unit_prices_item = cls(
            unit=unit,
            price_micros=price_micros,
        )

        seo_account_unit_prices_item.additional_properties = d
        return seo_account_unit_prices_item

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
