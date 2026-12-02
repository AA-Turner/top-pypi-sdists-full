from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.ads_rule_catalogue_metrics_item_unit import AdsRuleCatalogueMetricsItemUnit

T = TypeVar("T", bound="AdsRuleCatalogueMetricsItem")


@_attrs_define
class AdsRuleCatalogueMetricsItem:
    """
    Attributes:
        key (str):
        unit (AdsRuleCatalogueMetricsItemUnit):
    """

    key: str
    unit: AdsRuleCatalogueMetricsItemUnit
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        key = self.key

        unit = self.unit.value

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "key": key,
                "unit": unit,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        key = d.pop("key")

        unit = AdsRuleCatalogueMetricsItemUnit(d.pop("unit"))

        ads_rule_catalogue_metrics_item = cls(
            key=key,
            unit=unit,
        )

        ads_rule_catalogue_metrics_item.additional_properties = d
        return ads_rule_catalogue_metrics_item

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
