from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.ads_campaign_diagnosis_pace import AdsCampaignDiagnosisPace
from ..models.ads_campaign_diagnosis_reasons_item import AdsCampaignDiagnosisReasonsItem
from ..models.ads_campaign_diagnosis_state import AdsCampaignDiagnosisState

T = TypeVar("T", bound="AdsCampaignDiagnosis")


@_attrs_define
class AdsCampaignDiagnosis:
    """One campaign's "not showing — why" and budget pacing (za-76). Money in micros of the account currency.

    Attributes:
        campaign_id (str):
        campaign (str):
        state (AdsCampaignDiagnosisState):
        reasons (list[AdsCampaignDiagnosisReasonsItem]):
        why (str): The plain English sentence the daily e-mail carries.
        primary_status (str): The network's own campaign status (e.g. LEARNING, LIMITED).
        bid_status (str): The network's bid-strategy system status.
        days_live (int):
        impressions (int): Last 7 days.
        clicks (int):
        cost_micros (int): Last 7 days.
        conversions (float):
        impression_share (float | None):
        lost_budget (float | None): Share of impressions lost to the budget (0-1).
        lost_rank (float | None): Share of impressions lost to ad rank (0-1).
        shared_budget (bool):
        cpc_cap_micros (int):
        budget_micros (int): The daily budget.
        today_micros (int): Spent today (the account's day).
        today_pct (int | None): Today's spend as a percentage of the daily budget.
        month_micros (int): Spent this month so far.
        daily_rate_micros (int):
        projection_micros (int):
        plan_micros (int): What the daily budget allows for the whole month.
        days_in_month (int):
        days_left (int):
        pace (AdsCampaignDiagnosisPace):
        frozen_until (datetime.datetime | None):
    """

    campaign_id: str
    campaign: str
    state: AdsCampaignDiagnosisState
    reasons: list[AdsCampaignDiagnosisReasonsItem]
    why: str
    primary_status: str
    bid_status: str
    days_live: int
    impressions: int
    clicks: int
    cost_micros: int
    conversions: float
    impression_share: float | None
    lost_budget: float | None
    lost_rank: float | None
    shared_budget: bool
    cpc_cap_micros: int
    budget_micros: int
    today_micros: int
    today_pct: int | None
    month_micros: int
    daily_rate_micros: int
    projection_micros: int
    plan_micros: int
    days_in_month: int
    days_left: int
    pace: AdsCampaignDiagnosisPace
    frozen_until: datetime.datetime | None
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        campaign_id = self.campaign_id

        campaign = self.campaign

        state = self.state.value

        reasons = []
        for reasons_item_data in self.reasons:
            reasons_item = reasons_item_data.value
            reasons.append(reasons_item)

        why = self.why

        primary_status = self.primary_status

        bid_status = self.bid_status

        days_live = self.days_live

        impressions = self.impressions

        clicks = self.clicks

        cost_micros = self.cost_micros

        conversions = self.conversions

        impression_share: float | None
        impression_share = self.impression_share

        lost_budget: float | None
        lost_budget = self.lost_budget

        lost_rank: float | None
        lost_rank = self.lost_rank

        shared_budget = self.shared_budget

        cpc_cap_micros = self.cpc_cap_micros

        budget_micros = self.budget_micros

        today_micros = self.today_micros

        today_pct: int | None
        today_pct = self.today_pct

        month_micros = self.month_micros

        daily_rate_micros = self.daily_rate_micros

        projection_micros = self.projection_micros

        plan_micros = self.plan_micros

        days_in_month = self.days_in_month

        days_left = self.days_left

        pace = self.pace.value

        frozen_until: None | str
        if isinstance(self.frozen_until, datetime.datetime):
            frozen_until = self.frozen_until.isoformat()
        else:
            frozen_until = self.frozen_until

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "campaign_id": campaign_id,
                "campaign": campaign,
                "state": state,
                "reasons": reasons,
                "why": why,
                "primary_status": primary_status,
                "bid_status": bid_status,
                "days_live": days_live,
                "impressions": impressions,
                "clicks": clicks,
                "cost_micros": cost_micros,
                "conversions": conversions,
                "impression_share": impression_share,
                "lost_budget": lost_budget,
                "lost_rank": lost_rank,
                "shared_budget": shared_budget,
                "cpc_cap_micros": cpc_cap_micros,
                "budget_micros": budget_micros,
                "today_micros": today_micros,
                "today_pct": today_pct,
                "month_micros": month_micros,
                "daily_rate_micros": daily_rate_micros,
                "projection_micros": projection_micros,
                "plan_micros": plan_micros,
                "days_in_month": days_in_month,
                "days_left": days_left,
                "pace": pace,
                "frozen_until": frozen_until,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        campaign_id = d.pop("campaign_id")

        campaign = d.pop("campaign")

        state = AdsCampaignDiagnosisState(d.pop("state"))

        reasons = []
        _reasons = d.pop("reasons")
        for reasons_item_data in _reasons:
            reasons_item = AdsCampaignDiagnosisReasonsItem(reasons_item_data)

            reasons.append(reasons_item)

        why = d.pop("why")

        primary_status = d.pop("primary_status")

        bid_status = d.pop("bid_status")

        days_live = d.pop("days_live")

        impressions = d.pop("impressions")

        clicks = d.pop("clicks")

        cost_micros = d.pop("cost_micros")

        conversions = d.pop("conversions")

        def _parse_impression_share(data: object) -> float | None:
            if data is None:
                return data
            return cast(float | None, data)

        impression_share = _parse_impression_share(d.pop("impression_share"))

        def _parse_lost_budget(data: object) -> float | None:
            if data is None:
                return data
            return cast(float | None, data)

        lost_budget = _parse_lost_budget(d.pop("lost_budget"))

        def _parse_lost_rank(data: object) -> float | None:
            if data is None:
                return data
            return cast(float | None, data)

        lost_rank = _parse_lost_rank(d.pop("lost_rank"))

        shared_budget = d.pop("shared_budget")

        cpc_cap_micros = d.pop("cpc_cap_micros")

        budget_micros = d.pop("budget_micros")

        today_micros = d.pop("today_micros")

        def _parse_today_pct(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        today_pct = _parse_today_pct(d.pop("today_pct"))

        month_micros = d.pop("month_micros")

        daily_rate_micros = d.pop("daily_rate_micros")

        projection_micros = d.pop("projection_micros")

        plan_micros = d.pop("plan_micros")

        days_in_month = d.pop("days_in_month")

        days_left = d.pop("days_left")

        pace = AdsCampaignDiagnosisPace(d.pop("pace"))

        def _parse_frozen_until(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                frozen_until_type_0 = datetime.datetime.fromisoformat(data)

                return frozen_until_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        frozen_until = _parse_frozen_until(d.pop("frozen_until"))

        ads_campaign_diagnosis = cls(
            campaign_id=campaign_id,
            campaign=campaign,
            state=state,
            reasons=reasons,
            why=why,
            primary_status=primary_status,
            bid_status=bid_status,
            days_live=days_live,
            impressions=impressions,
            clicks=clicks,
            cost_micros=cost_micros,
            conversions=conversions,
            impression_share=impression_share,
            lost_budget=lost_budget,
            lost_rank=lost_rank,
            shared_budget=shared_budget,
            cpc_cap_micros=cpc_cap_micros,
            budget_micros=budget_micros,
            today_micros=today_micros,
            today_pct=today_pct,
            month_micros=month_micros,
            daily_rate_micros=daily_rate_micros,
            projection_micros=projection_micros,
            plan_micros=plan_micros,
            days_in_month=days_in_month,
            days_left=days_left,
            pace=pace,
            frozen_until=frozen_until,
        )

        ads_campaign_diagnosis.additional_properties = d
        return ads_campaign_diagnosis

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
