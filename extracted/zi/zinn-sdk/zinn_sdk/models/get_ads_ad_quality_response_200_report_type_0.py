from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.get_ads_ad_quality_response_200_report_type_0_mode import GetAdsAdQualityResponse200ReportType0Mode

if TYPE_CHECKING:
    from ..models.get_ads_ad_quality_response_200_report_type_0_limited_serving import (
        GetAdsAdQualityResponse200ReportType0LimitedServing,
    )
    from ..models.get_ads_ad_quality_response_200_report_type_0_rewrites_item import (
        GetAdsAdQualityResponse200ReportType0RewritesItem,
    )
    from ..models.get_ads_ad_quality_response_200_report_type_0_strengths import (
        GetAdsAdQualityResponse200ReportType0Strengths,
    )
    from ..models.get_ads_ad_quality_response_200_report_type_0_weak_ads_item import (
        GetAdsAdQualityResponse200ReportType0WeakAdsItem,
    )


T = TypeVar("T", bound="GetAdsAdQualityResponse200ReportType0")


@_attrs_define
class GetAdsAdQualityResponse200ReportType0:
    """
    Attributes:
        connection_id (UUID):
        mode (GetAdsAdQualityResponse200ReportType0Mode): The connection's `ads` mode — how a rewrite is applied.
        checked_at (datetime.datetime):
        strengths (GetAdsAdQualityResponse200ReportType0Strengths): Enabled responsive search ads per network ad
            strength (POOR, AVERAGE, GOOD, EXCELLENT, PENDING, …).
        limited_serving (GetAdsAdQualityResponse200ReportType0LimitedServing):
        weak_ads (list[GetAdsAdQualityResponse200ReportType0WeakAdsItem]):
        rewrites (list[GetAdsAdQualityResponse200ReportType0RewritesItem]):
    """

    connection_id: UUID
    mode: GetAdsAdQualityResponse200ReportType0Mode
    checked_at: datetime.datetime
    strengths: GetAdsAdQualityResponse200ReportType0Strengths
    limited_serving: GetAdsAdQualityResponse200ReportType0LimitedServing
    weak_ads: list[GetAdsAdQualityResponse200ReportType0WeakAdsItem]
    rewrites: list[GetAdsAdQualityResponse200ReportType0RewritesItem]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        connection_id = str(self.connection_id)

        mode = self.mode.value

        checked_at = self.checked_at.isoformat()

        strengths = self.strengths.to_dict()

        limited_serving = self.limited_serving.to_dict()

        weak_ads = []
        for weak_ads_item_data in self.weak_ads:
            weak_ads_item = weak_ads_item_data.to_dict()
            weak_ads.append(weak_ads_item)

        rewrites = []
        for rewrites_item_data in self.rewrites:
            rewrites_item = rewrites_item_data.to_dict()
            rewrites.append(rewrites_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "connection_id": connection_id,
                "mode": mode,
                "checked_at": checked_at,
                "strengths": strengths,
                "limited_serving": limited_serving,
                "weak_ads": weak_ads,
                "rewrites": rewrites,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.get_ads_ad_quality_response_200_report_type_0_limited_serving import (
            GetAdsAdQualityResponse200ReportType0LimitedServing,  # noqa: PLC0415
        )
        from ..models.get_ads_ad_quality_response_200_report_type_0_rewrites_item import (
            GetAdsAdQualityResponse200ReportType0RewritesItem,  # noqa: PLC0415
        )
        from ..models.get_ads_ad_quality_response_200_report_type_0_strengths import (
            GetAdsAdQualityResponse200ReportType0Strengths,  # noqa: PLC0415
        )
        from ..models.get_ads_ad_quality_response_200_report_type_0_weak_ads_item import (
            GetAdsAdQualityResponse200ReportType0WeakAdsItem,  # noqa: PLC0415
        )

        d = dict(src_dict)
        connection_id = UUID(d.pop("connection_id"))

        mode = GetAdsAdQualityResponse200ReportType0Mode(d.pop("mode"))

        checked_at = datetime.datetime.fromisoformat(d.pop("checked_at"))

        strengths = GetAdsAdQualityResponse200ReportType0Strengths.from_dict(d.pop("strengths"))

        limited_serving = GetAdsAdQualityResponse200ReportType0LimitedServing.from_dict(d.pop("limited_serving"))

        weak_ads = []
        _weak_ads = d.pop("weak_ads")
        for weak_ads_item_data in _weak_ads:
            weak_ads_item = GetAdsAdQualityResponse200ReportType0WeakAdsItem.from_dict(weak_ads_item_data)

            weak_ads.append(weak_ads_item)

        rewrites = []
        _rewrites = d.pop("rewrites")
        for rewrites_item_data in _rewrites:
            rewrites_item = GetAdsAdQualityResponse200ReportType0RewritesItem.from_dict(rewrites_item_data)

            rewrites.append(rewrites_item)

        get_ads_ad_quality_response_200_report_type_0 = cls(
            connection_id=connection_id,
            mode=mode,
            checked_at=checked_at,
            strengths=strengths,
            limited_serving=limited_serving,
            weak_ads=weak_ads,
            rewrites=rewrites,
        )

        get_ads_ad_quality_response_200_report_type_0.additional_properties = d
        return get_ads_ad_quality_response_200_report_type_0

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
