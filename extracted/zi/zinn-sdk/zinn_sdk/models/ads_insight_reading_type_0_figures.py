from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="AdsInsightReadingType0Figures")


@_attrs_define
class AdsInsightReadingType0Figures:
    """pacing: `spent_minor`, `forecast_minor`, `target_minor`, `target_source` (`target`/`budgets`/`ceiling`),
    `off_by_pct`, `deviation_pct`, `daily_rate_minor`, `needed_daily_minor`, `days_left`, `monthly_ceiling_minor`,
    `note` (`notBudget`), `corrections` [{campaign, campaign_id, budget_resource, from_micros, to_micros, outcome
    (applied/queued/recent/weekly/undone/pending/ceiling/refused:*/failed), change_id}]; tracking: `judged`, `actions`,
    `broken` [{action, name, type, kind (tag/upload/ga4/call/app/other), primary, code (stopped/dropped), expected,
    recorded, recent_clicks, window_start, window_end, last_seen}]; missed: `days`, `count`, `total_clicks`,
    `total_conversions`, `total_value`, `total_budget_cost_micros`, `campaigns` [{campaign_id, campaign, impressions,
    clicks, conversions, share, lost_budget, lost_rank, missed_clicks_budget, missed_clicks_rank,
    missed_conversions_budget, missed_conversions_rank, missed_value, budget_cost_micros, budget_micros, cap_micros, fix
    (raiseBudget/raiseCap/improveRank), flag_id}]; ladder (BUILDL2, docs/1006 §34): `business_type`, `currency`,
    `at_risk` [campaign_id], `chosen`, `wait_days`, `window_start`, `window_end`, `stages` [{stage, signal
    (signup/activation/paid), truth (proven/silent/missing/broken), alert, recorded, per_1000_clicks, actions
    [{resource, name, category, recorded, broken}]}], `unassigned` [{resource, name, category}], `counts` {"1","2","3"},
    `campaigns` [{campaign_id, campaign, stage, judged_on, age_days, clicks, cost_micros, signals {signup, activation,
    paid}, cost_per_signal_micros, paid_value, value_bidding, next {stage, reason
    (signalNotProven/tooEarly/notEnoughData), truth, need_days, need_signals, signal, need_clicks} | null, allowed,
    not_allowed, at_risk {signal, signals, deeper, deeper_recorded, days, cost_micros, truth, recommend
    (bidOnDeeper/recordDeeper), actions} | null}]; share (ZWASTE3, za-179, docs/1006 §36): `window_days`,
    `window_start`, `window_end`, `currency`, `splits` [{campaign_id, campaign, dominant, dominant_share, starved
    [{country, share, impressions}], impressions, lost_budget, lost_rank, fix (splitCountry)}], `new_lost`
    [{campaign_id, campaign, age_days, lost_budget, lost_rank, fix (raiseBudget/improveRank)}], `cheap` (ZWASTE5,
    za-216: Maximize clicks buying the cheapest countries; state `cheap` when no split) [{campaign_id, campaign,
    countries [{country, click_share, cpc_micros, cost_micros}], click_share, cost_micros, other_cpc_micros, clicks, fix
    (excludeOrBidOnConversions)}]; campaign feed (za-40, za-54): `currency`, `since`, `until`, `spend_micros`,
    `campaigns`, and (za-331) `placements` — the placement review read with the same reading, shaped as
    `AdsAuditRun.summary.placements` (LinkedIn Audience Network, Meta placements; every finding a person's call, nothing
    sent).

    """

    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        ads_insight_reading_type_0_figures = cls()

        ads_insight_reading_type_0_figures.additional_properties = d
        return ads_insight_reading_type_0_figures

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
