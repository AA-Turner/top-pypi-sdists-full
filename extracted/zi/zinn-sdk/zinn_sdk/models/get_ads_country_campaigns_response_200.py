from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.get_ads_country_campaigns_response_200_state import GetAdsCountryCampaignsResponse200State

if TYPE_CHECKING:
    from ..models.ads_country_campaign import AdsCountryCampaign
    from ..models.ads_country_candidate import AdsCountryCandidate
    from ..models.get_ads_country_campaigns_response_200_trigger_type_0 import (
        GetAdsCountryCampaignsResponse200TriggerType0,
    )


T = TypeVar("T", bound="GetAdsCountryCampaignsResponse200")


@_attrs_define
class GetAdsCountryCampaignsResponse200:
    """
    Attributes:
        campaigns (list[AdsCountryCampaign]):
        countries (list[AdsCountryCandidate]):
        trigger (GetAdsCountryCampaignsResponse200TriggerType0 | None):
        account_cost_per_conversion_micros (int | None):
        state (GetAdsCountryCampaignsResponse200State):
        currency (str): ISO 4217 code of the account.
        read_at (datetime.datetime | None):
    """

    campaigns: list[AdsCountryCampaign]
    countries: list[AdsCountryCandidate]
    trigger: GetAdsCountryCampaignsResponse200TriggerType0 | None
    account_cost_per_conversion_micros: int | None
    state: GetAdsCountryCampaignsResponse200State
    currency: str
    read_at: datetime.datetime | None
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.get_ads_country_campaigns_response_200_trigger_type_0 import (
            GetAdsCountryCampaignsResponse200TriggerType0,  # noqa: PLC0415
        )

        campaigns = []
        for campaigns_item_data in self.campaigns:
            campaigns_item = campaigns_item_data.to_dict()
            campaigns.append(campaigns_item)

        countries = []
        for countries_item_data in self.countries:
            countries_item = countries_item_data.to_dict()
            countries.append(countries_item)

        trigger: dict[str, Any] | None
        if isinstance(self.trigger, GetAdsCountryCampaignsResponse200TriggerType0):
            trigger = self.trigger.to_dict()
        else:
            trigger = self.trigger

        account_cost_per_conversion_micros: int | None
        account_cost_per_conversion_micros = self.account_cost_per_conversion_micros

        state = self.state.value

        currency = self.currency

        read_at: None | str
        if isinstance(self.read_at, datetime.datetime):
            read_at = self.read_at.isoformat()
        else:
            read_at = self.read_at

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "campaigns": campaigns,
                "countries": countries,
                "trigger": trigger,
                "account_cost_per_conversion_micros": account_cost_per_conversion_micros,
                "state": state,
                "currency": currency,
                "read_at": read_at,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.ads_country_campaign import AdsCountryCampaign  # noqa: PLC0415
        from ..models.ads_country_candidate import AdsCountryCandidate  # noqa: PLC0415
        from ..models.get_ads_country_campaigns_response_200_trigger_type_0 import (
            GetAdsCountryCampaignsResponse200TriggerType0,  # noqa: PLC0415
        )

        d = dict(src_dict)
        campaigns = []
        _campaigns = d.pop("campaigns")
        for campaigns_item_data in _campaigns:
            campaigns_item = AdsCountryCampaign.from_dict(campaigns_item_data)

            campaigns.append(campaigns_item)

        countries = []
        _countries = d.pop("countries")
        for countries_item_data in _countries:
            countries_item = AdsCountryCandidate.from_dict(countries_item_data)

            countries.append(countries_item)

        def _parse_trigger(data: object) -> GetAdsCountryCampaignsResponse200TriggerType0 | None:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                trigger_type_0 = GetAdsCountryCampaignsResponse200TriggerType0.from_dict(data)

                return trigger_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(GetAdsCountryCampaignsResponse200TriggerType0 | None, data)

        trigger = _parse_trigger(d.pop("trigger"))

        def _parse_account_cost_per_conversion_micros(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        account_cost_per_conversion_micros = _parse_account_cost_per_conversion_micros(
            d.pop("account_cost_per_conversion_micros")
        )

        state = GetAdsCountryCampaignsResponse200State(d.pop("state"))

        currency = d.pop("currency")

        def _parse_read_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                read_at_type_0 = datetime.datetime.fromisoformat(data)

                return read_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        read_at = _parse_read_at(d.pop("read_at"))

        get_ads_country_campaigns_response_200 = cls(
            campaigns=campaigns,
            countries=countries,
            trigger=trigger,
            account_cost_per_conversion_micros=account_cost_per_conversion_micros,
            state=state,
            currency=currency,
            read_at=read_at,
        )

        get_ads_country_campaigns_response_200.additional_properties = d
        return get_ads_country_campaigns_response_200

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
