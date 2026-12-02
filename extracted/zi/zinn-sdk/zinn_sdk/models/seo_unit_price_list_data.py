from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.seo_unit_price_list_data_currency import SeoUnitPriceListDataCurrency

if TYPE_CHECKING:
    from ..models.seo_unit_price_list_data_units_item import SeoUnitPriceListDataUnitsItem


T = TypeVar("T", bound="SeoUnitPriceListData")


@_attrs_define
class SeoUnitPriceListData:
    """
    Attributes:
        currency (SeoUnitPriceListDataCurrency): Every price is in US dollars; the site converts for display only.
        run_minimum_micros (int): The least one run is ever charged, in micro-dollars (20000 = USD 0.02).
        units (list[SeoUnitPriceListDataUnitsItem]):
    """

    currency: SeoUnitPriceListDataCurrency
    run_minimum_micros: int
    units: list[SeoUnitPriceListDataUnitsItem]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        currency = self.currency.value

        run_minimum_micros = self.run_minimum_micros

        units = []
        for units_item_data in self.units:
            units_item = units_item_data.to_dict()
            units.append(units_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "currency": currency,
                "run_minimum_micros": run_minimum_micros,
                "units": units,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.seo_unit_price_list_data_units_item import SeoUnitPriceListDataUnitsItem  # noqa: PLC0415

        d = dict(src_dict)
        currency = SeoUnitPriceListDataCurrency(d.pop("currency"))

        run_minimum_micros = d.pop("run_minimum_micros")

        units = []
        _units = d.pop("units")
        for units_item_data in _units:
            units_item = SeoUnitPriceListDataUnitsItem.from_dict(units_item_data)

            units.append(units_item)

        seo_unit_price_list_data = cls(
            currency=currency,
            run_minimum_micros=run_minimum_micros,
            units=units,
        )

        seo_unit_price_list_data.additional_properties = d
        return seo_unit_price_list_data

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
