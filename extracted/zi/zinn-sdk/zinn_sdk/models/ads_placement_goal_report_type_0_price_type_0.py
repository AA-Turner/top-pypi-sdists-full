from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="AdsPlacementGoalReportType0PriceType0")


@_attrs_define
class AdsPlacementGoalReportType0PriceType0:
    """The price of the placement from the network's own estimates: the max CPC (cap), the cost per click expected there,
    the top-of-page clicks a day the keywords can give, the budget floor.

        Attributes:
            priced (bool | Unset):
            source (str | Unset):
            cap_micros (int | Unset):
            cpc_micros (int | Unset):
            searches_month (int | Unset):
            clicks_day_possible (float | Unset):
            budget_floor_micros (int | Unset):
            budget_needed_micros (int | Unset):
            volume_limited (bool | Unset):
            ctr_measured (bool | Unset):
    """

    priced: bool | Unset = UNSET
    source: str | Unset = UNSET
    cap_micros: int | Unset = UNSET
    cpc_micros: int | Unset = UNSET
    searches_month: int | Unset = UNSET
    clicks_day_possible: float | Unset = UNSET
    budget_floor_micros: int | Unset = UNSET
    budget_needed_micros: int | Unset = UNSET
    volume_limited: bool | Unset = UNSET
    ctr_measured: bool | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        priced = self.priced

        source = self.source

        cap_micros = self.cap_micros

        cpc_micros = self.cpc_micros

        searches_month = self.searches_month

        clicks_day_possible = self.clicks_day_possible

        budget_floor_micros = self.budget_floor_micros

        budget_needed_micros = self.budget_needed_micros

        volume_limited = self.volume_limited

        ctr_measured = self.ctr_measured

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if priced is not UNSET:
            field_dict["priced"] = priced
        if source is not UNSET:
            field_dict["source"] = source
        if cap_micros is not UNSET:
            field_dict["cap_micros"] = cap_micros
        if cpc_micros is not UNSET:
            field_dict["cpc_micros"] = cpc_micros
        if searches_month is not UNSET:
            field_dict["searches_month"] = searches_month
        if clicks_day_possible is not UNSET:
            field_dict["clicks_day_possible"] = clicks_day_possible
        if budget_floor_micros is not UNSET:
            field_dict["budget_floor_micros"] = budget_floor_micros
        if budget_needed_micros is not UNSET:
            field_dict["budget_needed_micros"] = budget_needed_micros
        if volume_limited is not UNSET:
            field_dict["volume_limited"] = volume_limited
        if ctr_measured is not UNSET:
            field_dict["ctr_measured"] = ctr_measured

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        priced = d.pop("priced", UNSET)

        source = d.pop("source", UNSET)

        cap_micros = d.pop("cap_micros", UNSET)

        cpc_micros = d.pop("cpc_micros", UNSET)

        searches_month = d.pop("searches_month", UNSET)

        clicks_day_possible = d.pop("clicks_day_possible", UNSET)

        budget_floor_micros = d.pop("budget_floor_micros", UNSET)

        budget_needed_micros = d.pop("budget_needed_micros", UNSET)

        volume_limited = d.pop("volume_limited", UNSET)

        ctr_measured = d.pop("ctr_measured", UNSET)

        ads_placement_goal_report_type_0_price_type_0 = cls(
            priced=priced,
            source=source,
            cap_micros=cap_micros,
            cpc_micros=cpc_micros,
            searches_month=searches_month,
            clicks_day_possible=clicks_day_possible,
            budget_floor_micros=budget_floor_micros,
            budget_needed_micros=budget_needed_micros,
            volume_limited=volume_limited,
            ctr_measured=ctr_measured,
        )

        ads_placement_goal_report_type_0_price_type_0.additional_properties = d
        return ads_placement_goal_report_type_0_price_type_0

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
