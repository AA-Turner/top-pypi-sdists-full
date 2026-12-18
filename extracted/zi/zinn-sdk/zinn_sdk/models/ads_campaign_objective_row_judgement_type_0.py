from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.ads_campaign_objective_row_judgement_type_0_verdict import AdsCampaignObjectiveRowJudgementType0Verdict

if TYPE_CHECKING:
    from ..models.ads_campaign_objective_row_judgement_type_0_figures import (
        AdsCampaignObjectiveRowJudgementType0Figures,
    )


T = TypeVar("T", bound="AdsCampaignObjectiveRowJudgementType0")


@_attrs_define
class AdsCampaignObjectiveRowJudgementType0:
    """The latest daily verdict against the objective in force.

    Attributes:
        verdict (AdsCampaignObjectiveRowJudgementType0Verdict):
        label (str): The objective and its target in words.
        reason (str): The figures it was judged on, in words.
        ladder (str): The ladder's verdict the same day.
        at (datetime.datetime | None):
        figures (AdsCampaignObjectiveRowJudgementType0Figures): The numbers judged on (money in micros of `currency`):
            cpa_micros, target_cpa_micros, conversions, roas_pct, target_roas_pct, profit_micros, clicks, cpc_micros,
            share_pct_measured, share_pct, under_10 (1 when Google reports the share only as under 10%) — each present when
            it applies.
    """

    verdict: AdsCampaignObjectiveRowJudgementType0Verdict
    label: str
    reason: str
    ladder: str
    at: datetime.datetime | None
    figures: AdsCampaignObjectiveRowJudgementType0Figures
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        verdict = self.verdict.value

        label = self.label

        reason = self.reason

        ladder = self.ladder

        at: None | str
        if isinstance(self.at, datetime.datetime):
            at = self.at.isoformat()
        else:
            at = self.at

        figures = self.figures.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "verdict": verdict,
                "label": label,
                "reason": reason,
                "ladder": ladder,
                "at": at,
                "figures": figures,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.ads_campaign_objective_row_judgement_type_0_figures import (
            AdsCampaignObjectiveRowJudgementType0Figures,  # noqa: PLC0415
        )

        d = dict(src_dict)
        verdict = AdsCampaignObjectiveRowJudgementType0Verdict(d.pop("verdict"))

        label = d.pop("label")

        reason = d.pop("reason")

        ladder = d.pop("ladder")

        def _parse_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                at_type_0 = datetime.datetime.fromisoformat(data)

                return at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        at = _parse_at(d.pop("at"))

        figures = AdsCampaignObjectiveRowJudgementType0Figures.from_dict(d.pop("figures"))

        ads_campaign_objective_row_judgement_type_0 = cls(
            verdict=verdict,
            label=label,
            reason=reason,
            ladder=ladder,
            at=at,
            figures=figures,
        )

        ads_campaign_objective_row_judgement_type_0.additional_properties = d
        return ads_campaign_objective_row_judgement_type_0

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
