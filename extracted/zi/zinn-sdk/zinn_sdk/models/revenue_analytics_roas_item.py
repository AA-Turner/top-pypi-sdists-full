from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="RevenueAnalyticsRoasItem")


@_attrs_define
class RevenueAnalyticsRoasItem:
    """
    Attributes:
        campaign_id (str):
        campaign (str):
        clicks (int):
        cost_usd_minor (int):
        signups (int): App sign-ups plus plugin installs.
        sales (int):
        revenue_usd_minor (int):
        roas_bp (int): Revenue over cost in basis points: 25000 = 2.5x.
    """

    campaign_id: str
    campaign: str
    clicks: int
    cost_usd_minor: int
    signups: int
    sales: int
    revenue_usd_minor: int
    roas_bp: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        campaign_id = self.campaign_id

        campaign = self.campaign

        clicks = self.clicks

        cost_usd_minor = self.cost_usd_minor

        signups = self.signups

        sales = self.sales

        revenue_usd_minor = self.revenue_usd_minor

        roas_bp = self.roas_bp

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "campaign_id": campaign_id,
                "campaign": campaign,
                "clicks": clicks,
                "cost_usd_minor": cost_usd_minor,
                "signups": signups,
                "sales": sales,
                "revenue_usd_minor": revenue_usd_minor,
                "roas_bp": roas_bp,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        campaign_id = d.pop("campaign_id")

        campaign = d.pop("campaign")

        clicks = d.pop("clicks")

        cost_usd_minor = d.pop("cost_usd_minor")

        signups = d.pop("signups")

        sales = d.pop("sales")

        revenue_usd_minor = d.pop("revenue_usd_minor")

        roas_bp = d.pop("roas_bp")

        revenue_analytics_roas_item = cls(
            campaign_id=campaign_id,
            campaign=campaign,
            clicks=clicks,
            cost_usd_minor=cost_usd_minor,
            signups=signups,
            sales=sales,
            revenue_usd_minor=revenue_usd_minor,
            roas_bp=roas_bp,
        )

        revenue_analytics_roas_item.additional_properties = d
        return revenue_analytics_roas_item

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
