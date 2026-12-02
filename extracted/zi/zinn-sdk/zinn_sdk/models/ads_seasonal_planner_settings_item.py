from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="AdsSeasonalPlannerSettingsItem")


@_attrs_define
class AdsSeasonalPlannerSettingsItem:
    """
    Attributes:
        key (str):
        value (int | str):
        recommended (int | str):
        min_ (int | None):
        max_ (int | None):
        customised (bool):
    """

    key: str
    value: int | str
    recommended: int | str
    min_: int | None
    max_: int | None
    customised: bool
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        key = self.key

        value: int | str
        value = self.value

        recommended: int | str
        recommended = self.recommended

        min_: int | None
        min_ = self.min_

        max_: int | None
        max_ = self.max_

        customised = self.customised

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "key": key,
                "value": value,
                "recommended": recommended,
                "min": min_,
                "max": max_,
                "customised": customised,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        key = d.pop("key")

        def _parse_value(data: object) -> int | str:
            return cast(int | str, data)

        value = _parse_value(d.pop("value"))

        def _parse_recommended(data: object) -> int | str:
            return cast(int | str, data)

        recommended = _parse_recommended(d.pop("recommended"))

        def _parse_min_(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        min_ = _parse_min_(d.pop("min"))

        def _parse_max_(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        max_ = _parse_max_(d.pop("max"))

        customised = d.pop("customised")

        ads_seasonal_planner_settings_item = cls(
            key=key,
            value=value,
            recommended=recommended,
            min_=min_,
            max_=max_,
            customised=customised,
        )

        ads_seasonal_planner_settings_item.additional_properties = d
        return ads_seasonal_planner_settings_item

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
