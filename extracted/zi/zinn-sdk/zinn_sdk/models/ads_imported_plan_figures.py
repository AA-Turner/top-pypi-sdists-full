from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="AdsImportedPlanFigures")


@_attrs_define
class AdsImportedPlanFigures:
    """
    Attributes:
        cost_micros (int | Unset):
        clicks (int | Unset):
        conversions_milli (int | Unset):
    """

    cost_micros: int | Unset = UNSET
    clicks: int | Unset = UNSET
    conversions_milli: int | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        cost_micros = self.cost_micros

        clicks = self.clicks

        conversions_milli = self.conversions_milli

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if cost_micros is not UNSET:
            field_dict["cost_micros"] = cost_micros
        if clicks is not UNSET:
            field_dict["clicks"] = clicks
        if conversions_milli is not UNSET:
            field_dict["conversions_milli"] = conversions_milli

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        cost_micros = d.pop("cost_micros", UNSET)

        clicks = d.pop("clicks", UNSET)

        conversions_milli = d.pop("conversions_milli", UNSET)

        ads_imported_plan_figures = cls(
            cost_micros=cost_micros,
            clicks=clicks,
            conversions_milli=conversions_milli,
        )

        ads_imported_plan_figures.additional_properties = d
        return ads_imported_plan_figures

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
