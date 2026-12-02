from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="AdsPmaxFigures")


@_attrs_define
class AdsPmaxFigures:
    """One row's figures over the window; money in micros of the account's currency.

    Attributes:
        impressions (int | Unset):
        clicks (int | Unset):
        conversions (float | Unset):
        cost_micros (int | Unset):
    """

    impressions: int | Unset = UNSET
    clicks: int | Unset = UNSET
    conversions: float | Unset = UNSET
    cost_micros: int | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        impressions = self.impressions

        clicks = self.clicks

        conversions = self.conversions

        cost_micros = self.cost_micros

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if impressions is not UNSET:
            field_dict["impressions"] = impressions
        if clicks is not UNSET:
            field_dict["clicks"] = clicks
        if conversions is not UNSET:
            field_dict["conversions"] = conversions
        if cost_micros is not UNSET:
            field_dict["cost_micros"] = cost_micros

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        impressions = d.pop("impressions", UNSET)

        clicks = d.pop("clicks", UNSET)

        conversions = d.pop("conversions", UNSET)

        cost_micros = d.pop("cost_micros", UNSET)

        ads_pmax_figures = cls(
            impressions=impressions,
            clicks=clicks,
            conversions=conversions,
            cost_micros=cost_micros,
        )

        ads_pmax_figures.additional_properties = d
        return ads_pmax_figures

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
