from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="AdsAnalyticsImpactEffect")


@_attrs_define
class AdsAnalyticsImpactEffect:
    """
    Attributes:
        better (int):
        same (int):
        worse (int):
        no_data (int):
        conversions_gained_milli (int):
    """

    better: int
    same: int
    worse: int
    no_data: int
    conversions_gained_milli: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        better = self.better

        same = self.same

        worse = self.worse

        no_data = self.no_data

        conversions_gained_milli = self.conversions_gained_milli

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "better": better,
                "same": same,
                "worse": worse,
                "no_data": no_data,
                "conversions_gained_milli": conversions_gained_milli,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        better = d.pop("better")

        same = d.pop("same")

        worse = d.pop("worse")

        no_data = d.pop("no_data")

        conversions_gained_milli = d.pop("conversions_gained_milli")

        ads_analytics_impact_effect = cls(
            better=better,
            same=same,
            worse=worse,
            no_data=no_data,
            conversions_gained_milli=conversions_gained_milli,
        )

        ads_analytics_impact_effect.additional_properties = d
        return ads_analytics_impact_effect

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
