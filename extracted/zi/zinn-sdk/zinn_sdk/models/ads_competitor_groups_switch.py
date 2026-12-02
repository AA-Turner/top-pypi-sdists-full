from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="AdsCompetitorGroupsSwitch")


@_attrs_define
class AdsCompetitorGroupsSwitch:
    """
    Attributes:
        value (bool):
        recommended (bool):
        custom (bool): True when the customer set it; false = Recommended.
    """

    value: bool
    recommended: bool
    custom: bool
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        value = self.value

        recommended = self.recommended

        custom = self.custom

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "value": value,
                "recommended": recommended,
                "custom": custom,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        value = d.pop("value")

        recommended = d.pop("recommended")

        custom = d.pop("custom")

        ads_competitor_groups_switch = cls(
            value=value,
            recommended=recommended,
            custom=custom,
        )

        ads_competitor_groups_switch.additional_properties = d
        return ads_competitor_groups_switch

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
