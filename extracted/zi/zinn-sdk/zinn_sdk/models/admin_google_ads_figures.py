from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="AdminGoogleAdsFigures")


@_attrs_define
class AdminGoogleAdsFigures:
    """One row of advertising figures. Cost and conversion value are integer micros of the account currency (1,000,000 =
    one unit); conversions are thousandths.

        Attributes:
            impressions (int):
            clicks (int):
            cost_micros (int):
            conversions_milli (int): RECORDED conversions x 1000 (MSALLCONV-FU2): every conversion the network recorded,
                biddable goal or not (Microsoft `AllConversions`, Google `metrics.all_conversions`; a day stored before that
                column read its biddable figure).
            value_micros (int):
            label (str | Unset): The country code
            campaign (str | Unset):
            ad_group (str | Unset):
            product (str | Unset):
            match_type (str | Unset):
    """

    impressions: int
    clicks: int
    cost_micros: int
    conversions_milli: int
    value_micros: int
    label: str | Unset = UNSET
    campaign: str | Unset = UNSET
    ad_group: str | Unset = UNSET
    product: str | Unset = UNSET
    match_type: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        impressions = self.impressions

        clicks = self.clicks

        cost_micros = self.cost_micros

        conversions_milli = self.conversions_milli

        value_micros = self.value_micros

        label = self.label

        campaign = self.campaign

        ad_group = self.ad_group

        product = self.product

        match_type = self.match_type

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "impressions": impressions,
                "clicks": clicks,
                "cost_micros": cost_micros,
                "conversions_milli": conversions_milli,
                "value_micros": value_micros,
            }
        )
        if label is not UNSET:
            field_dict["label"] = label
        if campaign is not UNSET:
            field_dict["campaign"] = campaign
        if ad_group is not UNSET:
            field_dict["ad_group"] = ad_group
        if product is not UNSET:
            field_dict["product"] = product
        if match_type is not UNSET:
            field_dict["match_type"] = match_type

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        impressions = d.pop("impressions")

        clicks = d.pop("clicks")

        cost_micros = d.pop("cost_micros")

        conversions_milli = d.pop("conversions_milli")

        value_micros = d.pop("value_micros")

        label = d.pop("label", UNSET)

        campaign = d.pop("campaign", UNSET)

        ad_group = d.pop("ad_group", UNSET)

        product = d.pop("product", UNSET)

        match_type = d.pop("match_type", UNSET)

        admin_google_ads_figures = cls(
            impressions=impressions,
            clicks=clicks,
            cost_micros=cost_micros,
            conversions_milli=conversions_milli,
            value_micros=value_micros,
            label=label,
            campaign=campaign,
            ad_group=ad_group,
            product=product,
            match_type=match_type,
        )

        admin_google_ads_figures.additional_properties = d
        return admin_google_ads_figures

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
