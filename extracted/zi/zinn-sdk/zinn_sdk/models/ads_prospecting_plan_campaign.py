from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="AdsProspectingPlanCampaign")


@_attrs_define
class AdsProspectingPlanCampaign:
    """
    Attributes:
        name (str):
        country (str):
        language (str):
        daily_budget_minor (int):
        recommended_budget_minor (int):
        currency (str):
        final_url (str):
    """

    name: str
    country: str
    language: str
    daily_budget_minor: int
    recommended_budget_minor: int
    currency: str
    final_url: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        name = self.name

        country = self.country

        language = self.language

        daily_budget_minor = self.daily_budget_minor

        recommended_budget_minor = self.recommended_budget_minor

        currency = self.currency

        final_url = self.final_url

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "name": name,
                "country": country,
                "language": language,
                "daily_budget_minor": daily_budget_minor,
                "recommended_budget_minor": recommended_budget_minor,
                "currency": currency,
                "final_url": final_url,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        name = d.pop("name")

        country = d.pop("country")

        language = d.pop("language")

        daily_budget_minor = d.pop("daily_budget_minor")

        recommended_budget_minor = d.pop("recommended_budget_minor")

        currency = d.pop("currency")

        final_url = d.pop("final_url")

        ads_prospecting_plan_campaign = cls(
            name=name,
            country=country,
            language=language,
            daily_budget_minor=daily_budget_minor,
            recommended_budget_minor=recommended_budget_minor,
            currency=currency,
            final_url=final_url,
        )

        ads_prospecting_plan_campaign.additional_properties = d
        return ads_prospecting_plan_campaign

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
