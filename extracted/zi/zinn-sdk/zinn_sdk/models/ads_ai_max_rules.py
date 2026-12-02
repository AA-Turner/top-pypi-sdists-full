from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="AdsAiMaxRules")


@_attrs_define
class AdsAiMaxRules:
    """
    Attributes:
        guard (bool): Judge expanded searches on these bars (off = the account's ordinary bars).
        waste_min_clicks (int):
        waste_min_cost_minor (int): Minor units of the account currency.
        compare_min_clicks (int):
        min_return_pct (int):
    """

    guard: bool
    waste_min_clicks: int
    waste_min_cost_minor: int
    compare_min_clicks: int
    min_return_pct: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        guard = self.guard

        waste_min_clicks = self.waste_min_clicks

        waste_min_cost_minor = self.waste_min_cost_minor

        compare_min_clicks = self.compare_min_clicks

        min_return_pct = self.min_return_pct

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "guard": guard,
                "waste_min_clicks": waste_min_clicks,
                "waste_min_cost_minor": waste_min_cost_minor,
                "compare_min_clicks": compare_min_clicks,
                "min_return_pct": min_return_pct,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        guard = d.pop("guard")

        waste_min_clicks = d.pop("waste_min_clicks")

        waste_min_cost_minor = d.pop("waste_min_cost_minor")

        compare_min_clicks = d.pop("compare_min_clicks")

        min_return_pct = d.pop("min_return_pct")

        ads_ai_max_rules = cls(
            guard=guard,
            waste_min_clicks=waste_min_clicks,
            waste_min_cost_minor=waste_min_cost_minor,
            compare_min_clicks=compare_min_clicks,
            min_return_pct=min_return_pct,
        )

        ads_ai_max_rules.additional_properties = d
        return ads_ai_max_rules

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
