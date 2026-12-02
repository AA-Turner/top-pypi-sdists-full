from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.catalog_plan_price_map_additional_property import CatalogPlanPriceMapAdditionalProperty


T = TypeVar("T", bound="CatalogPlanPriceMap")


@_attrs_define
class CatalogPlanPriceMap:
    """Present only with `?price_format=map`: the same prices as `prices` would carry, keyed `interval -> ISO currency ->
    amount_minor` (integer minor units, CLAUDE.md §2.8). Lossless: one (interval, currency) pair is one entry.

        Example:
            {'monthly': {'USD': 3000, 'EUR': 2799}, 'annual': {'USD': 30000, 'EUR': 27990}}

    """

    additional_properties: dict[str, CatalogPlanPriceMapAdditionalProperty] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:

        field_dict: dict[str, Any] = {}
        for prop_name, prop in self.additional_properties.items():
            field_dict[prop_name] = prop.to_dict()

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.catalog_plan_price_map_additional_property import CatalogPlanPriceMapAdditionalProperty  # noqa: PLC0415

        d = dict(src_dict)
        catalog_plan_price_map = cls()

        additional_properties = {}
        for prop_name, prop_dict in d.items():
            additional_property = CatalogPlanPriceMapAdditionalProperty.from_dict(prop_dict)

            additional_properties[prop_name] = additional_property

        catalog_plan_price_map.additional_properties = additional_properties
        return catalog_plan_price_map

    @property
    def additional_keys(self) -> list[str]:
        return list(self.additional_properties.keys())

    def __getitem__(self, key: str) -> CatalogPlanPriceMapAdditionalProperty:
        return self.additional_properties[key]

    def __setitem__(self, key: str, value: CatalogPlanPriceMapAdditionalProperty) -> None:
        self.additional_properties[key] = value

    def __delitem__(self, key: str) -> None:
        del self.additional_properties[key]

    def __contains__(self, key: str) -> bool:
        return key in self.additional_properties
