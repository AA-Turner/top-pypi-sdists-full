from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="AdsImportedAccountTotals")


@_attrs_define
class AdsImportedAccountTotals:
    """
    Attributes:
        campaigns (int):
        campaigns_enabled (int):
        ad_groups (int):
        keywords (int):
        ads (int):
        negatives (int):
        conversion_actions (int):
        primary_conversion_actions (int):
        shared_budgets (int):
        learning (int):
        enabled_daily_budget_micros (int):
    """

    campaigns: int
    campaigns_enabled: int
    ad_groups: int
    keywords: int
    ads: int
    negatives: int
    conversion_actions: int
    primary_conversion_actions: int
    shared_budgets: int
    learning: int
    enabled_daily_budget_micros: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        campaigns = self.campaigns

        campaigns_enabled = self.campaigns_enabled

        ad_groups = self.ad_groups

        keywords = self.keywords

        ads = self.ads

        negatives = self.negatives

        conversion_actions = self.conversion_actions

        primary_conversion_actions = self.primary_conversion_actions

        shared_budgets = self.shared_budgets

        learning = self.learning

        enabled_daily_budget_micros = self.enabled_daily_budget_micros

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "campaigns": campaigns,
                "campaigns_enabled": campaigns_enabled,
                "ad_groups": ad_groups,
                "keywords": keywords,
                "ads": ads,
                "negatives": negatives,
                "conversion_actions": conversion_actions,
                "primary_conversion_actions": primary_conversion_actions,
                "shared_budgets": shared_budgets,
                "learning": learning,
                "enabled_daily_budget_micros": enabled_daily_budget_micros,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        campaigns = d.pop("campaigns")

        campaigns_enabled = d.pop("campaigns_enabled")

        ad_groups = d.pop("ad_groups")

        keywords = d.pop("keywords")

        ads = d.pop("ads")

        negatives = d.pop("negatives")

        conversion_actions = d.pop("conversion_actions")

        primary_conversion_actions = d.pop("primary_conversion_actions")

        shared_budgets = d.pop("shared_budgets")

        learning = d.pop("learning")

        enabled_daily_budget_micros = d.pop("enabled_daily_budget_micros")

        ads_imported_account_totals = cls(
            campaigns=campaigns,
            campaigns_enabled=campaigns_enabled,
            ad_groups=ad_groups,
            keywords=keywords,
            ads=ads,
            negatives=negatives,
            conversion_actions=conversion_actions,
            primary_conversion_actions=primary_conversion_actions,
            shared_budgets=shared_budgets,
            learning=learning,
            enabled_daily_budget_micros=enabled_daily_budget_micros,
        )

        ads_imported_account_totals.additional_properties = d
        return ads_imported_account_totals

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
