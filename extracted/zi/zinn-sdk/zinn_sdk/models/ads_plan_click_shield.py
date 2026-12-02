from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.ads_plan_click_shield_source import AdsPlanClickShieldSource

T = TypeVar("T", bound="AdsPlanClickShield")


@_attrs_define
class AdsPlanClickShield:
    """
    Attributes:
        included (bool):
        source (AdsPlanClickShieldSource):
    """

    included: bool
    source: AdsPlanClickShieldSource
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        included = self.included

        source = self.source.value

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "included": included,
                "source": source,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        included = d.pop("included")

        source = AdsPlanClickShieldSource(d.pop("source"))

        ads_plan_click_shield = cls(
            included=included,
            source=source,
        )

        ads_plan_click_shield.additional_properties = d
        return ads_plan_click_shield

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
