from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="GetAdsCountryCampaignsResponse200TriggerType0")


@_attrs_define
class GetAdsCountryCampaignsResponse200TriggerType0:
    """
    Attributes:
        on (bool):
        min_conversions (int):
        min_clicks (int):
        max_per_month (int):
        left_this_month (int):
    """

    on: bool
    min_conversions: int
    min_clicks: int
    max_per_month: int
    left_this_month: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        on = self.on

        min_conversions = self.min_conversions

        min_clicks = self.min_clicks

        max_per_month = self.max_per_month

        left_this_month = self.left_this_month

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "on": on,
                "min_conversions": min_conversions,
                "min_clicks": min_clicks,
                "max_per_month": max_per_month,
                "left_this_month": left_this_month,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        on = d.pop("on")

        min_conversions = d.pop("min_conversions")

        min_clicks = d.pop("min_clicks")

        max_per_month = d.pop("max_per_month")

        left_this_month = d.pop("left_this_month")

        get_ads_country_campaigns_response_200_trigger_type_0 = cls(
            on=on,
            min_conversions=min_conversions,
            min_clicks=min_clicks,
            max_per_month=max_per_month,
            left_this_month=left_this_month,
        )

        get_ads_country_campaigns_response_200_trigger_type_0.additional_properties = d
        return get_ads_country_campaigns_response_200_trigger_type_0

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
