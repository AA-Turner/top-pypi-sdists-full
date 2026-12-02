from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.ads_imported_account_campaigns_item_keywords_by_match import (
        AdsImportedAccountCampaignsItemKeywordsByMatch,
    )


T = TypeVar("T", bound="AdsImportedAccountCampaignsItem")


@_attrs_define
class AdsImportedAccountCampaignsItem:
    """
    Attributes:
        id (str):
        name (str):
        status (str):
        channel (str):
        bid_strategy (str):
        bid_strategy_status (str):
        learning (bool):
        portfolio (bool):
        target_cpa_micros (int | None):
        target_roas_pct (int | None):
        daily_budget_micros (int):
        budget_shared (bool):
        budget_shared_by (int):
        budget_id (str): The budget's resource name (a shared budget is counted once by it).
        ad_groups (int):
        keywords (int):
        keywords_by_match (AdsImportedAccountCampaignsItemKeywordsByMatch):
        ad_group_negatives (int):
        ads (int):
        ads_enabled (int):
        campaign_negatives (int):
        location_targets (int):
        location_exclusions (int):
    """

    id: str
    name: str
    status: str
    channel: str
    bid_strategy: str
    bid_strategy_status: str
    learning: bool
    portfolio: bool
    target_cpa_micros: int | None
    target_roas_pct: int | None
    daily_budget_micros: int
    budget_shared: bool
    budget_shared_by: int
    budget_id: str
    ad_groups: int
    keywords: int
    keywords_by_match: AdsImportedAccountCampaignsItemKeywordsByMatch
    ad_group_negatives: int
    ads: int
    ads_enabled: int
    campaign_negatives: int
    location_targets: int
    location_exclusions: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = self.id

        name = self.name

        status = self.status

        channel = self.channel

        bid_strategy = self.bid_strategy

        bid_strategy_status = self.bid_strategy_status

        learning = self.learning

        portfolio = self.portfolio

        target_cpa_micros: int | None
        target_cpa_micros = self.target_cpa_micros

        target_roas_pct: int | None
        target_roas_pct = self.target_roas_pct

        daily_budget_micros = self.daily_budget_micros

        budget_shared = self.budget_shared

        budget_shared_by = self.budget_shared_by

        budget_id = self.budget_id

        ad_groups = self.ad_groups

        keywords = self.keywords

        keywords_by_match = self.keywords_by_match.to_dict()

        ad_group_negatives = self.ad_group_negatives

        ads = self.ads

        ads_enabled = self.ads_enabled

        campaign_negatives = self.campaign_negatives

        location_targets = self.location_targets

        location_exclusions = self.location_exclusions

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "name": name,
                "status": status,
                "channel": channel,
                "bid_strategy": bid_strategy,
                "bid_strategy_status": bid_strategy_status,
                "learning": learning,
                "portfolio": portfolio,
                "target_cpa_micros": target_cpa_micros,
                "target_roas_pct": target_roas_pct,
                "daily_budget_micros": daily_budget_micros,
                "budget_shared": budget_shared,
                "budget_shared_by": budget_shared_by,
                "budget_id": budget_id,
                "ad_groups": ad_groups,
                "keywords": keywords,
                "keywords_by_match": keywords_by_match,
                "ad_group_negatives": ad_group_negatives,
                "ads": ads,
                "ads_enabled": ads_enabled,
                "campaign_negatives": campaign_negatives,
                "location_targets": location_targets,
                "location_exclusions": location_exclusions,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.ads_imported_account_campaigns_item_keywords_by_match import (
            AdsImportedAccountCampaignsItemKeywordsByMatch,  # noqa: PLC0415
        )

        d = dict(src_dict)
        id = d.pop("id")

        name = d.pop("name")

        status = d.pop("status")

        channel = d.pop("channel")

        bid_strategy = d.pop("bid_strategy")

        bid_strategy_status = d.pop("bid_strategy_status")

        learning = d.pop("learning")

        portfolio = d.pop("portfolio")

        def _parse_target_cpa_micros(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        target_cpa_micros = _parse_target_cpa_micros(d.pop("target_cpa_micros"))

        def _parse_target_roas_pct(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        target_roas_pct = _parse_target_roas_pct(d.pop("target_roas_pct"))

        daily_budget_micros = d.pop("daily_budget_micros")

        budget_shared = d.pop("budget_shared")

        budget_shared_by = d.pop("budget_shared_by")

        budget_id = d.pop("budget_id")

        ad_groups = d.pop("ad_groups")

        keywords = d.pop("keywords")

        keywords_by_match = AdsImportedAccountCampaignsItemKeywordsByMatch.from_dict(d.pop("keywords_by_match"))

        ad_group_negatives = d.pop("ad_group_negatives")

        ads = d.pop("ads")

        ads_enabled = d.pop("ads_enabled")

        campaign_negatives = d.pop("campaign_negatives")

        location_targets = d.pop("location_targets")

        location_exclusions = d.pop("location_exclusions")

        ads_imported_account_campaigns_item = cls(
            id=id,
            name=name,
            status=status,
            channel=channel,
            bid_strategy=bid_strategy,
            bid_strategy_status=bid_strategy_status,
            learning=learning,
            portfolio=portfolio,
            target_cpa_micros=target_cpa_micros,
            target_roas_pct=target_roas_pct,
            daily_budget_micros=daily_budget_micros,
            budget_shared=budget_shared,
            budget_shared_by=budget_shared_by,
            budget_id=budget_id,
            ad_groups=ad_groups,
            keywords=keywords,
            keywords_by_match=keywords_by_match,
            ad_group_negatives=ad_group_negatives,
            ads=ads,
            ads_enabled=ads_enabled,
            campaign_negatives=campaign_negatives,
            location_targets=location_targets,
            location_exclusions=location_exclusions,
        )

        ads_imported_account_campaigns_item.additional_properties = d
        return ads_imported_account_campaigns_item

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
