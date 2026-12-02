from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="AdsReportBreakdownRow")


@_attrs_define
class AdsReportBreakdownRow:
    """
    Attributes:
        cost_micros (int):
        clicks (int):
        impressions (int):
        conversions_milli (int): RECORDED conversions x 1000 (MSALLCONV-FU2): every conversion the network recorded,
            biddable goal or not (Microsoft `AllConversions`, Google `metrics.all_conversions`; a day stored before that
            column read its biddable figure).
        value_micros (int):
        roas_bp (int | None):
        campaign_id (str | Unset):
        campaign (str | Unset):
        product (str | Unset):
        country (str | Unset):
    """

    cost_micros: int
    clicks: int
    impressions: int
    conversions_milli: int
    value_micros: int
    roas_bp: int | None
    campaign_id: str | Unset = UNSET
    campaign: str | Unset = UNSET
    product: str | Unset = UNSET
    country: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        cost_micros = self.cost_micros

        clicks = self.clicks

        impressions = self.impressions

        conversions_milli = self.conversions_milli

        value_micros = self.value_micros

        roas_bp: int | None
        roas_bp = self.roas_bp

        campaign_id = self.campaign_id

        campaign = self.campaign

        product = self.product

        country = self.country

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "cost_micros": cost_micros,
                "clicks": clicks,
                "impressions": impressions,
                "conversions_milli": conversions_milli,
                "value_micros": value_micros,
                "roas_bp": roas_bp,
            }
        )
        if campaign_id is not UNSET:
            field_dict["campaign_id"] = campaign_id
        if campaign is not UNSET:
            field_dict["campaign"] = campaign
        if product is not UNSET:
            field_dict["product"] = product
        if country is not UNSET:
            field_dict["country"] = country

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        cost_micros = d.pop("cost_micros")

        clicks = d.pop("clicks")

        impressions = d.pop("impressions")

        conversions_milli = d.pop("conversions_milli")

        value_micros = d.pop("value_micros")

        def _parse_roas_bp(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        roas_bp = _parse_roas_bp(d.pop("roas_bp"))

        campaign_id = d.pop("campaign_id", UNSET)

        campaign = d.pop("campaign", UNSET)

        product = d.pop("product", UNSET)

        country = d.pop("country", UNSET)

        ads_report_breakdown_row = cls(
            cost_micros=cost_micros,
            clicks=clicks,
            impressions=impressions,
            conversions_milli=conversions_milli,
            value_micros=value_micros,
            roas_bp=roas_bp,
            campaign_id=campaign_id,
            campaign=campaign,
            product=product,
            country=country,
        )

        ads_report_breakdown_row.additional_properties = d
        return ads_report_breakdown_row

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
