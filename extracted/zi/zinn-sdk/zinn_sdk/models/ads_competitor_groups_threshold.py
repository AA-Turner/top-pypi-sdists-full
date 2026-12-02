from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="AdsCompetitorGroupsThreshold")


@_attrs_define
class AdsCompetitorGroupsThreshold:
    """
    Attributes:
        value (int):
        recommended (int):
        min_ (int):
        max_ (int):
        custom (bool): True when the customer set it; false = Recommended.
    """

    value: int
    recommended: int
    min_: int
    max_: int
    custom: bool
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        value = self.value

        recommended = self.recommended

        min_ = self.min_

        max_ = self.max_

        custom = self.custom

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "value": value,
                "recommended": recommended,
                "min": min_,
                "max": max_,
                "custom": custom,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        value = d.pop("value")

        recommended = d.pop("recommended")

        min_ = d.pop("min")

        max_ = d.pop("max")

        custom = d.pop("custom")

        ads_competitor_groups_threshold = cls(
            value=value,
            recommended=recommended,
            min_=min_,
            max_=max_,
            custom=custom,
        )

        ads_competitor_groups_threshold.additional_properties = d
        return ads_competitor_groups_threshold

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
