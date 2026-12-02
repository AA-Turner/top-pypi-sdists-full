from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.ads_country_campaign_built_by import AdsCountryCampaignBuiltBy
from ..models.ads_country_campaign_state import AdsCountryCampaignState

if TYPE_CHECKING:
    from ..models.ads_country_campaign_budget_flag_type_0 import AdsCountryCampaignBudgetFlagType0


T = TypeVar("T", bound="AdsCountryCampaign")


@_attrs_define
class AdsCountryCampaign:
    """One campaign whose only location is one country (za-75). Money in micros of the account currency; 7 days.

    Attributes:
        campaign_id (str):
        campaign (str):
        country (str): ISO 3166-1 alpha-2 code.
        state (AdsCountryCampaignState):
        why (str): The diagnosis's plain English sentence (za-76).
        budget_micros (int):
        lost_budget (float | None): Share of impressions lost to budget, 0-1.
        cost_micros (int):
        conversions (float):
        cost_per_conversion_micros (int | None):
        built_by (AdsCountryCampaignBuiltBy):
        built_at (datetime.datetime | None):
        change_id (None | UUID):
        held_by_budget (bool):
        budget_flag (AdsCountryCampaignBudgetFlagType0 | None):
    """

    campaign_id: str
    campaign: str
    country: str
    state: AdsCountryCampaignState
    why: str
    budget_micros: int
    lost_budget: float | None
    cost_micros: int
    conversions: float
    cost_per_conversion_micros: int | None
    built_by: AdsCountryCampaignBuiltBy
    built_at: datetime.datetime | None
    change_id: None | UUID
    held_by_budget: bool
    budget_flag: AdsCountryCampaignBudgetFlagType0 | None
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.ads_country_campaign_budget_flag_type_0 import AdsCountryCampaignBudgetFlagType0  # noqa: PLC0415

        campaign_id = self.campaign_id

        campaign = self.campaign

        country = self.country

        state = self.state.value

        why = self.why

        budget_micros = self.budget_micros

        lost_budget: float | None
        lost_budget = self.lost_budget

        cost_micros = self.cost_micros

        conversions = self.conversions

        cost_per_conversion_micros: int | None
        cost_per_conversion_micros = self.cost_per_conversion_micros

        built_by = self.built_by.value

        built_at: None | str
        if isinstance(self.built_at, datetime.datetime):
            built_at = self.built_at.isoformat()
        else:
            built_at = self.built_at

        change_id: None | str
        if isinstance(self.change_id, UUID):
            change_id = str(self.change_id)
        else:
            change_id = self.change_id

        held_by_budget = self.held_by_budget

        budget_flag: dict[str, Any] | None
        if isinstance(self.budget_flag, AdsCountryCampaignBudgetFlagType0):
            budget_flag = self.budget_flag.to_dict()
        else:
            budget_flag = self.budget_flag

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "campaign_id": campaign_id,
                "campaign": campaign,
                "country": country,
                "state": state,
                "why": why,
                "budget_micros": budget_micros,
                "lost_budget": lost_budget,
                "cost_micros": cost_micros,
                "conversions": conversions,
                "cost_per_conversion_micros": cost_per_conversion_micros,
                "built_by": built_by,
                "built_at": built_at,
                "change_id": change_id,
                "held_by_budget": held_by_budget,
                "budget_flag": budget_flag,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.ads_country_campaign_budget_flag_type_0 import AdsCountryCampaignBudgetFlagType0  # noqa: PLC0415

        d = dict(src_dict)
        campaign_id = d.pop("campaign_id")

        campaign = d.pop("campaign")

        country = d.pop("country")

        state = AdsCountryCampaignState(d.pop("state"))

        why = d.pop("why")

        budget_micros = d.pop("budget_micros")

        def _parse_lost_budget(data: object) -> float | None:
            if data is None:
                return data
            return cast(float | None, data)

        lost_budget = _parse_lost_budget(d.pop("lost_budget"))

        cost_micros = d.pop("cost_micros")

        conversions = d.pop("conversions")

        def _parse_cost_per_conversion_micros(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        cost_per_conversion_micros = _parse_cost_per_conversion_micros(d.pop("cost_per_conversion_micros"))

        built_by = AdsCountryCampaignBuiltBy(d.pop("built_by"))

        def _parse_built_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                built_at_type_0 = datetime.datetime.fromisoformat(data)

                return built_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        built_at = _parse_built_at(d.pop("built_at"))

        def _parse_change_id(data: object) -> None | UUID:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                change_id_type_0 = UUID(data)

                return change_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | UUID, data)

        change_id = _parse_change_id(d.pop("change_id"))

        held_by_budget = d.pop("held_by_budget")

        def _parse_budget_flag(data: object) -> AdsCountryCampaignBudgetFlagType0 | None:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                budget_flag_type_0 = AdsCountryCampaignBudgetFlagType0.from_dict(data)

                return budget_flag_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(AdsCountryCampaignBudgetFlagType0 | None, data)

        budget_flag = _parse_budget_flag(d.pop("budget_flag"))

        ads_country_campaign = cls(
            campaign_id=campaign_id,
            campaign=campaign,
            country=country,
            state=state,
            why=why,
            budget_micros=budget_micros,
            lost_budget=lost_budget,
            cost_micros=cost_micros,
            conversions=conversions,
            cost_per_conversion_micros=cost_per_conversion_micros,
            built_by=built_by,
            built_at=built_at,
            change_id=change_id,
            held_by_budget=held_by_budget,
            budget_flag=budget_flag,
        )

        ads_country_campaign.additional_properties = d
        return ads_country_campaign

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
