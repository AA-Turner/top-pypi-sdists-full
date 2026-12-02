from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="AdsCampaignObjectiveRowJudgementType0Figures")


@_attrs_define
class AdsCampaignObjectiveRowJudgementType0Figures:
    """The numbers judged on (money in micros of `currency`): cpa_micros, target_cpa_micros, conversions, roas_pct,
    target_roas_pct, profit_micros, clicks, cpc_micros, share_pct_measured, share_pct, under_10 (1 when Google reports
    the share only as under 10%) — each present when it applies.

    """

    additional_properties: dict[str, float] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        ads_campaign_objective_row_judgement_type_0_figures = cls()

        ads_campaign_objective_row_judgement_type_0_figures.additional_properties = d
        return ads_campaign_objective_row_judgement_type_0_figures

    @property
    def additional_keys(self) -> list[str]:
        return list(self.additional_properties.keys())

    def __getitem__(self, key: str) -> float:
        return self.additional_properties[key]

    def __setitem__(self, key: str, value: float) -> None:
        self.additional_properties[key] = value

    def __delitem__(self, key: str) -> None:
        del self.additional_properties[key]

    def __contains__(self, key: str) -> bool:
        return key in self.additional_properties
