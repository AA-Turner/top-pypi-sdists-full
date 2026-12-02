from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.get_ads_ad_quality_response_200_report_type_0_limited_serving_reasons_item import (
    GetAdsAdQualityResponse200ReportType0LimitedServingReasonsItem,
)
from ..models.get_ads_ad_quality_response_200_report_type_0_limited_serving_state import (
    GetAdsAdQualityResponse200ReportType0LimitedServingState,
)
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.get_ads_ad_quality_response_200_report_type_0_limited_serving_fixes_item import (
        GetAdsAdQualityResponse200ReportType0LimitedServingFixesItem,
    )


T = TypeVar("T", bound="GetAdsAdQualityResponse200ReportType0LimitedServing")


@_attrs_define
class GetAdsAdQualityResponse200ReportType0LimitedServing:
    """
    Attributes:
        state (GetAdsAdQualityResponse200ReportType0LimitedServingState):
        reasons (list[GetAdsAdQualityResponse200ReportType0LimitedServingReasonsItem]):
        fixes (list[GetAdsAdQualityResponse200ReportType0LimitedServingFixesItem]):
        confirmed_topics (list[str] | Unset):
        limited_ads (int | Unset):
        new_advertiser (bool | Unset):
        first_spend (datetime.date | None | Unset):
        enabled_ads (int | Unset):
    """

    state: GetAdsAdQualityResponse200ReportType0LimitedServingState
    reasons: list[GetAdsAdQualityResponse200ReportType0LimitedServingReasonsItem]
    fixes: list[GetAdsAdQualityResponse200ReportType0LimitedServingFixesItem]
    confirmed_topics: list[str] | Unset = UNSET
    limited_ads: int | Unset = UNSET
    new_advertiser: bool | Unset = UNSET
    first_spend: datetime.date | None | Unset = UNSET
    enabled_ads: int | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        state = self.state.value

        reasons = []
        for reasons_item_data in self.reasons:
            reasons_item = reasons_item_data.value
            reasons.append(reasons_item)

        fixes = []
        for fixes_item_data in self.fixes:
            fixes_item = fixes_item_data.to_dict()
            fixes.append(fixes_item)

        confirmed_topics: list[str] | Unset = UNSET
        if not isinstance(self.confirmed_topics, Unset):
            confirmed_topics = self.confirmed_topics

        limited_ads = self.limited_ads

        new_advertiser = self.new_advertiser

        first_spend: None | str | Unset
        if isinstance(self.first_spend, Unset):
            first_spend = UNSET
        elif isinstance(self.first_spend, datetime.date):
            first_spend = self.first_spend.isoformat()
        else:
            first_spend = self.first_spend

        enabled_ads = self.enabled_ads

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "state": state,
                "reasons": reasons,
                "fixes": fixes,
            }
        )
        if confirmed_topics is not UNSET:
            field_dict["confirmed_topics"] = confirmed_topics
        if limited_ads is not UNSET:
            field_dict["limited_ads"] = limited_ads
        if new_advertiser is not UNSET:
            field_dict["new_advertiser"] = new_advertiser
        if first_spend is not UNSET:
            field_dict["first_spend"] = first_spend
        if enabled_ads is not UNSET:
            field_dict["enabled_ads"] = enabled_ads

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.get_ads_ad_quality_response_200_report_type_0_limited_serving_fixes_item import (
            GetAdsAdQualityResponse200ReportType0LimitedServingFixesItem,  # noqa: PLC0415
        )

        d = dict(src_dict)
        state = GetAdsAdQualityResponse200ReportType0LimitedServingState(d.pop("state"))

        reasons = []
        _reasons = d.pop("reasons")
        for reasons_item_data in _reasons:
            reasons_item = GetAdsAdQualityResponse200ReportType0LimitedServingReasonsItem(reasons_item_data)

            reasons.append(reasons_item)

        fixes = []
        _fixes = d.pop("fixes")
        for fixes_item_data in _fixes:
            fixes_item = GetAdsAdQualityResponse200ReportType0LimitedServingFixesItem.from_dict(fixes_item_data)

            fixes.append(fixes_item)

        confirmed_topics = cast(list[str], d.pop("confirmed_topics", UNSET))

        limited_ads = d.pop("limited_ads", UNSET)

        new_advertiser = d.pop("new_advertiser", UNSET)

        def _parse_first_spend(data: object) -> datetime.date | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                first_spend_type_0 = datetime.date.fromisoformat(data)

                return first_spend_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.date | None | Unset, data)

        first_spend = _parse_first_spend(d.pop("first_spend", UNSET))

        enabled_ads = d.pop("enabled_ads", UNSET)

        get_ads_ad_quality_response_200_report_type_0_limited_serving = cls(
            state=state,
            reasons=reasons,
            fixes=fixes,
            confirmed_topics=confirmed_topics,
            limited_ads=limited_ads,
            new_advertiser=new_advertiser,
            first_spend=first_spend,
            enabled_ads=enabled_ads,
        )

        get_ads_ad_quality_response_200_report_type_0_limited_serving.additional_properties = d
        return get_ads_ad_quality_response_200_report_type_0_limited_serving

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
