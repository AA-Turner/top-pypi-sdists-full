from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="PromotionBenefitTierType0")


@_attrs_define
class PromotionBenefitTierType0:
    """More than sites_over migrated sites gives months free (MOVE-IN).

    Attributes:
        sites_over (int | Unset):
        months (int | Unset):
    """

    sites_over: int | Unset = UNSET
    months: int | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        sites_over = self.sites_over

        months = self.months

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if sites_over is not UNSET:
            field_dict["sites_over"] = sites_over
        if months is not UNSET:
            field_dict["months"] = months

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        sites_over = d.pop("sites_over", UNSET)

        months = d.pop("months", UNSET)

        promotion_benefit_tier_type_0 = cls(
            sites_over=sites_over,
            months=months,
        )

        promotion_benefit_tier_type_0.additional_properties = d
        return promotion_benefit_tier_type_0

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
