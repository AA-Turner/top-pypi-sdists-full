from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="AdsBudgetDecisionFigures")


@_attrs_define
class AdsBudgetDecisionFigures:
    """One campaign's stored figures over a window (za-84).

    Attributes:
        clicks (int):
        cost_micros (int):
        conversions_milli (int):
        days (int):
        value_micros (int | Unset):
    """

    clicks: int
    cost_micros: int
    conversions_milli: int
    days: int
    value_micros: int | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        clicks = self.clicks

        cost_micros = self.cost_micros

        conversions_milli = self.conversions_milli

        days = self.days

        value_micros = self.value_micros

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "clicks": clicks,
                "cost_micros": cost_micros,
                "conversions_milli": conversions_milli,
                "days": days,
            }
        )
        if value_micros is not UNSET:
            field_dict["value_micros"] = value_micros

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        clicks = d.pop("clicks")

        cost_micros = d.pop("cost_micros")

        conversions_milli = d.pop("conversions_milli")

        days = d.pop("days")

        value_micros = d.pop("value_micros", UNSET)

        ads_budget_decision_figures = cls(
            clicks=clicks,
            cost_micros=cost_micros,
            conversions_milli=conversions_milli,
            days=days,
            value_micros=value_micros,
        )

        ads_budget_decision_figures.additional_properties = d
        return ads_budget_decision_figures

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
