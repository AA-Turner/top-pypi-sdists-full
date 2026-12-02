from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

T = TypeVar("T", bound="SetAdsAmazonCampaignBudgetBody")


@_attrs_define
class SetAdsAmazonCampaignBudgetBody:
    """
    Attributes:
        daily_budget_micros (int): The new daily budget in micros of the profile currency (1 unit = 1,000,000).
    """

    daily_budget_micros: int

    def to_dict(self) -> dict[str, Any]:
        daily_budget_micros = self.daily_budget_micros

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "daily_budget_micros": daily_budget_micros,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        daily_budget_micros = d.pop("daily_budget_micros")

        set_ads_amazon_campaign_budget_body = cls(
            daily_budget_micros=daily_budget_micros,
        )

        return set_ads_amazon_campaign_budget_body
