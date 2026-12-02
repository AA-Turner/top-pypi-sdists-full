from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="AdsAnalyticsImpactPeriod")


@_attrs_define
class AdsAnalyticsImpactPeriod:
    """
    Attributes:
        cost_micros (int):
        value_micros (int):
        conversions_milli (int): RECORDED conversions x 1000 (MSALLCONV-FU2): every conversion the network recorded,
            biddable goal or not (Microsoft `AllConversions`, Google `metrics.all_conversions`; a day stored before that
            column read its biddable figure).
        clicks (int):
        impressions (int):
        roas_bp (int | None):
        cpa_micros (int | None):
        cpc_micros (int | None):
        ctr_bp (int | None):
        conv_rate_bp (int | None):
        first_day (datetime.date):
        last_day (datetime.date):
    """

    cost_micros: int
    value_micros: int
    conversions_milli: int
    clicks: int
    impressions: int
    roas_bp: int | None
    cpa_micros: int | None
    cpc_micros: int | None
    ctr_bp: int | None
    conv_rate_bp: int | None
    first_day: datetime.date
    last_day: datetime.date
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        cost_micros = self.cost_micros

        value_micros = self.value_micros

        conversions_milli = self.conversions_milli

        clicks = self.clicks

        impressions = self.impressions

        roas_bp: int | None
        roas_bp = self.roas_bp

        cpa_micros: int | None
        cpa_micros = self.cpa_micros

        cpc_micros: int | None
        cpc_micros = self.cpc_micros

        ctr_bp: int | None
        ctr_bp = self.ctr_bp

        conv_rate_bp: int | None
        conv_rate_bp = self.conv_rate_bp

        first_day = self.first_day.isoformat()

        last_day = self.last_day.isoformat()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "cost_micros": cost_micros,
                "value_micros": value_micros,
                "conversions_milli": conversions_milli,
                "clicks": clicks,
                "impressions": impressions,
                "roas_bp": roas_bp,
                "cpa_micros": cpa_micros,
                "cpc_micros": cpc_micros,
                "ctr_bp": ctr_bp,
                "conv_rate_bp": conv_rate_bp,
                "first_day": first_day,
                "last_day": last_day,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        cost_micros = d.pop("cost_micros")

        value_micros = d.pop("value_micros")

        conversions_milli = d.pop("conversions_milli")

        clicks = d.pop("clicks")

        impressions = d.pop("impressions")

        def _parse_roas_bp(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        roas_bp = _parse_roas_bp(d.pop("roas_bp"))

        def _parse_cpa_micros(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        cpa_micros = _parse_cpa_micros(d.pop("cpa_micros"))

        def _parse_cpc_micros(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        cpc_micros = _parse_cpc_micros(d.pop("cpc_micros"))

        def _parse_ctr_bp(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        ctr_bp = _parse_ctr_bp(d.pop("ctr_bp"))

        def _parse_conv_rate_bp(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        conv_rate_bp = _parse_conv_rate_bp(d.pop("conv_rate_bp"))

        first_day = datetime.date.fromisoformat(d.pop("first_day"))

        last_day = datetime.date.fromisoformat(d.pop("last_day"))

        ads_analytics_impact_period = cls(
            cost_micros=cost_micros,
            value_micros=value_micros,
            conversions_milli=conversions_milli,
            clicks=clicks,
            impressions=impressions,
            roas_bp=roas_bp,
            cpa_micros=cpa_micros,
            cpc_micros=cpc_micros,
            ctr_bp=ctr_bp,
            conv_rate_bp=conv_rate_bp,
            first_day=first_day,
            last_day=last_day,
        )

        ads_analytics_impact_period.additional_properties = d
        return ads_analytics_impact_period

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
