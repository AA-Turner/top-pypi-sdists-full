from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="AdsSeasonalPlannerPlansItemBudgetsItem")


@_attrs_define
class AdsSeasonalPlannerPlansItemBudgetsItem:
    """
    Attributes:
        campaign (str | Unset):
        name (str | Unset):
        budget (str | Unset):
        from_micros (int | Unset):
        to_micros (int | Unset):
    """

    campaign: str | Unset = UNSET
    name: str | Unset = UNSET
    budget: str | Unset = UNSET
    from_micros: int | Unset = UNSET
    to_micros: int | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        campaign = self.campaign

        name = self.name

        budget = self.budget

        from_micros = self.from_micros

        to_micros = self.to_micros

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if campaign is not UNSET:
            field_dict["campaign"] = campaign
        if name is not UNSET:
            field_dict["name"] = name
        if budget is not UNSET:
            field_dict["budget"] = budget
        if from_micros is not UNSET:
            field_dict["from_micros"] = from_micros
        if to_micros is not UNSET:
            field_dict["to_micros"] = to_micros

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        campaign = d.pop("campaign", UNSET)

        name = d.pop("name", UNSET)

        budget = d.pop("budget", UNSET)

        from_micros = d.pop("from_micros", UNSET)

        to_micros = d.pop("to_micros", UNSET)

        ads_seasonal_planner_plans_item_budgets_item = cls(
            campaign=campaign,
            name=name,
            budget=budget,
            from_micros=from_micros,
            to_micros=to_micros,
        )

        ads_seasonal_planner_plans_item_budgets_item.additional_properties = d
        return ads_seasonal_planner_plans_item_budgets_item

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
