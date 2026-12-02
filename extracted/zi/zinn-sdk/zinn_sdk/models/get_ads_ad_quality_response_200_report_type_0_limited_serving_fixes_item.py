from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.get_ads_ad_quality_response_200_report_type_0_limited_serving_fixes_item_code import (
    GetAdsAdQualityResponse200ReportType0LimitedServingFixesItemCode,
)

T = TypeVar("T", bound="GetAdsAdQualityResponse200ReportType0LimitedServingFixesItem")


@_attrs_define
class GetAdsAdQualityResponse200ReportType0LimitedServingFixesItem:
    """
    Attributes:
        code (GetAdsAdQualityResponse200ReportType0LimitedServingFixesItemCode):
        ads (int):
    """

    code: GetAdsAdQualityResponse200ReportType0LimitedServingFixesItemCode
    ads: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        code = self.code.value

        ads = self.ads

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "code": code,
                "ads": ads,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        code = GetAdsAdQualityResponse200ReportType0LimitedServingFixesItemCode(d.pop("code"))

        ads = d.pop("ads")

        get_ads_ad_quality_response_200_report_type_0_limited_serving_fixes_item = cls(
            code=code,
            ads=ads,
        )

        get_ads_ad_quality_response_200_report_type_0_limited_serving_fixes_item.additional_properties = d
        return get_ads_ad_quality_response_200_report_type_0_limited_serving_fixes_item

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
