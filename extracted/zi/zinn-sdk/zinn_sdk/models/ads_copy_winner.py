from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="AdsCopyWinner")


@_attrs_define
class AdsCopyWinner:
    """
    Attributes:
        campaign_id (str):
        ad_group (str):
        ad_id (str):
        language (str): The source market's language code.
        countries (list[str]): ISO country codes the source campaign targets.
        clicks (int):
        conversions (float): First-party conversions only.
        rate (float):
        baseline_rate (float): The campaign's other ads, pooled.
        p_value (float):
        campaign (str | Unset):
    """

    campaign_id: str
    ad_group: str
    ad_id: str
    language: str
    countries: list[str]
    clicks: int
    conversions: float
    rate: float
    baseline_rate: float
    p_value: float
    campaign: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        campaign_id = self.campaign_id

        ad_group = self.ad_group

        ad_id = self.ad_id

        language = self.language

        countries = self.countries

        clicks = self.clicks

        conversions = self.conversions

        rate = self.rate

        baseline_rate = self.baseline_rate

        p_value = self.p_value

        campaign = self.campaign

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "campaign_id": campaign_id,
                "ad_group": ad_group,
                "ad_id": ad_id,
                "language": language,
                "countries": countries,
                "clicks": clicks,
                "conversions": conversions,
                "rate": rate,
                "baseline_rate": baseline_rate,
                "p_value": p_value,
            }
        )
        if campaign is not UNSET:
            field_dict["campaign"] = campaign

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        campaign_id = d.pop("campaign_id")

        ad_group = d.pop("ad_group")

        ad_id = d.pop("ad_id")

        language = d.pop("language")

        countries = cast(list[str], d.pop("countries"))

        clicks = d.pop("clicks")

        conversions = d.pop("conversions")

        rate = d.pop("rate")

        baseline_rate = d.pop("baseline_rate")

        p_value = d.pop("p_value")

        campaign = d.pop("campaign", UNSET)

        ads_copy_winner = cls(
            campaign_id=campaign_id,
            ad_group=ad_group,
            ad_id=ad_id,
            language=language,
            countries=countries,
            clicks=clicks,
            conversions=conversions,
            rate=rate,
            baseline_rate=baseline_rate,
            p_value=p_value,
            campaign=campaign,
        )

        ads_copy_winner.additional_properties = d
        return ads_copy_winner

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
