from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="SetMarketplaceVerifiedBadgeSwitchBody")


@_attrs_define
class SetMarketplaceVerifiedBadgeSwitchBody:
    """
    Attributes:
        enabled (bool):
        max_age_days (int | Unset):
        relevance_boost (int | Unset):
    """

    enabled: bool
    max_age_days: int | Unset = UNSET
    relevance_boost: int | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        enabled = self.enabled

        max_age_days = self.max_age_days

        relevance_boost = self.relevance_boost

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "enabled": enabled,
            }
        )
        if max_age_days is not UNSET:
            field_dict["max_age_days"] = max_age_days
        if relevance_boost is not UNSET:
            field_dict["relevance_boost"] = relevance_boost

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        enabled = d.pop("enabled")

        max_age_days = d.pop("max_age_days", UNSET)

        relevance_boost = d.pop("relevance_boost", UNSET)

        set_marketplace_verified_badge_switch_body = cls(
            enabled=enabled,
            max_age_days=max_age_days,
            relevance_boost=relevance_boost,
        )

        set_marketplace_verified_badge_switch_body.additional_properties = d
        return set_marketplace_verified_badge_switch_body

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
