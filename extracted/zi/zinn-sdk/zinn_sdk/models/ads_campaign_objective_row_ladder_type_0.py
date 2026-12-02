from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.ads_campaign_objective_row_ladder_type_0_verdict import AdsCampaignObjectiveRowLadderType0Verdict

T = TypeVar("T", bound="AdsCampaignObjectiveRowLadderType0")


@_attrs_define
class AdsCampaignObjectiveRowLadderType0:
    """
    Attributes:
        verdict (AdsCampaignObjectiveRowLadderType0Verdict):
        next_step (str):
        reason (str):
    """

    verdict: AdsCampaignObjectiveRowLadderType0Verdict
    next_step: str
    reason: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        verdict = self.verdict.value

        next_step = self.next_step

        reason = self.reason

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "verdict": verdict,
                "next_step": next_step,
                "reason": reason,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        verdict = AdsCampaignObjectiveRowLadderType0Verdict(d.pop("verdict"))

        next_step = d.pop("next_step")

        reason = d.pop("reason")

        ads_campaign_objective_row_ladder_type_0 = cls(
            verdict=verdict,
            next_step=next_step,
            reason=reason,
        )

        ads_campaign_objective_row_ladder_type_0.additional_properties = d
        return ads_campaign_objective_row_ladder_type_0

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
