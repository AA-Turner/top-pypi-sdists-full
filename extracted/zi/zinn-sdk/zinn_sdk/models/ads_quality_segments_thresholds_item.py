from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.ads_quality_segments_thresholds_item_name import AdsQualitySegmentsThresholdsItemName

T = TypeVar("T", bound="AdsQualitySegmentsThresholdsItem")


@_attrs_define
class AdsQualitySegmentsThresholdsItem:
    """
    Attributes:
        name (AdsQualitySegmentsThresholdsItemName):
        value (int | None): The customer's own value; null = the recommended one.
        recommended (int):
        min_ (int):
        max_ (int):
    """

    name: AdsQualitySegmentsThresholdsItemName
    value: int | None
    recommended: int
    min_: int
    max_: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        name = self.name.value

        value: int | None
        value = self.value

        recommended = self.recommended

        min_ = self.min_

        max_ = self.max_

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "name": name,
                "value": value,
                "recommended": recommended,
                "min": min_,
                "max": max_,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        name = AdsQualitySegmentsThresholdsItemName(d.pop("name"))

        def _parse_value(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        value = _parse_value(d.pop("value"))

        recommended = d.pop("recommended")

        min_ = d.pop("min")

        max_ = d.pop("max")

        ads_quality_segments_thresholds_item = cls(
            name=name,
            value=value,
            recommended=recommended,
            min_=min_,
            max_=max_,
        )

        ads_quality_segments_thresholds_item.additional_properties = d
        return ads_quality_segments_thresholds_item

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
