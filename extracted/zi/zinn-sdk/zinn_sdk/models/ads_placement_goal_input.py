from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.ads_placement_goal_input_placement import AdsPlacementGoalInputPlacement
from ..types import UNSET, Unset

T = TypeVar("T", bound="AdsPlacementGoalInput")


@_attrs_define
class AdsPlacementGoalInput:
    """A campaign's top-of-page goal (za-187, docs/1006 §47). Money is integer micros of the account's currency (§2.8); 0
    leaves it to Zinn® Ads to price from the network's own top-of-page bid estimates.

        Attributes:
            keywords (list[str]): The campaign's main keywords.
            share_pct (int): The target share of the placement.
            placement (AdsPlacementGoalInputPlacement | Unset):  Default: AdsPlacementGoalInputPlacement.TOP.
            max_cpc_micros (int | Unset):
            daily_budget_micros (int | Unset):
    """

    keywords: list[str]
    share_pct: int
    placement: AdsPlacementGoalInputPlacement | Unset = AdsPlacementGoalInputPlacement.TOP
    max_cpc_micros: int | Unset = UNSET
    daily_budget_micros: int | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        keywords = self.keywords

        share_pct = self.share_pct

        placement: str | Unset = UNSET
        if not isinstance(self.placement, Unset):
            placement = self.placement.value

        max_cpc_micros = self.max_cpc_micros

        daily_budget_micros = self.daily_budget_micros

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "keywords": keywords,
                "share_pct": share_pct,
            }
        )
        if placement is not UNSET:
            field_dict["placement"] = placement
        if max_cpc_micros is not UNSET:
            field_dict["max_cpc_micros"] = max_cpc_micros
        if daily_budget_micros is not UNSET:
            field_dict["daily_budget_micros"] = daily_budget_micros

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        keywords = cast(list[str], d.pop("keywords"))

        share_pct = d.pop("share_pct")

        _placement = d.pop("placement", UNSET)
        placement: AdsPlacementGoalInputPlacement | Unset
        if isinstance(_placement, Unset):
            placement = UNSET
        else:
            placement = AdsPlacementGoalInputPlacement(_placement)

        max_cpc_micros = d.pop("max_cpc_micros", UNSET)

        daily_budget_micros = d.pop("daily_budget_micros", UNSET)

        ads_placement_goal_input = cls(
            keywords=keywords,
            share_pct=share_pct,
            placement=placement,
            max_cpc_micros=max_cpc_micros,
            daily_budget_micros=daily_budget_micros,
        )

        ads_placement_goal_input.additional_properties = d
        return ads_placement_goal_input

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
