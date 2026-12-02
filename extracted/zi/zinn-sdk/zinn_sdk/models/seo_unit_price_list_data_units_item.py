from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="SeoUnitPriceListDataUnitsItem")


@_attrs_define
class SeoUnitPriceListDataUnitsItem:
    """
    Attributes:
        unit (str): The unit code (`rank_check`, `audit_page`, `geo_point` ...).
        price_micros (int): One unit's price in micro-dollars.
    """

    unit: str
    price_micros: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        unit = self.unit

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
        unit = d.pop("unit")

        price_micros = d.pop("price_micros")

        seo_unit_price_list_data_units_item = cls(
            unit=unit,
            price_micros=price_micros,
        )

        seo_unit_price_list_data_units_item.additional_properties = d
        return seo_unit_price_list_data_units_item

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
