from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.ads_paid_geo_reading_type_1_countries_item_verdict import AdsPaidGeoReadingType1CountriesItemVerdict
from ..types import UNSET, Unset

T = TypeVar("T", bound="AdsPaidGeoReadingType1CountriesItem")


@_attrs_define
class AdsPaidGeoReadingType1CountriesItem:
    """
    Attributes:
        country (str):
        cost_micros (int):
        sales (float):
        revenue_minor (int):
        share_pct (float):
        verdict (AdsPaidGeoReadingType1CountriesItemVerdict):
        outcome (str):
        clicks (int | Unset):
    """

    country: str
    cost_micros: int
    sales: float
    revenue_minor: int
    share_pct: float
    verdict: AdsPaidGeoReadingType1CountriesItemVerdict
    outcome: str
    clicks: int | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        country = self.country

        cost_micros = self.cost_micros

        sales = self.sales

        revenue_minor = self.revenue_minor

        share_pct = self.share_pct

        verdict = self.verdict.value

        outcome = self.outcome

        clicks = self.clicks

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "country": country,
                "cost_micros": cost_micros,
                "sales": sales,
                "revenue_minor": revenue_minor,
                "share_pct": share_pct,
                "verdict": verdict,
                "outcome": outcome,
            }
        )
        if clicks is not UNSET:
            field_dict["clicks"] = clicks

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        country = d.pop("country")

        cost_micros = d.pop("cost_micros")

        sales = d.pop("sales")

        revenue_minor = d.pop("revenue_minor")

        share_pct = d.pop("share_pct")

        verdict = AdsPaidGeoReadingType1CountriesItemVerdict(d.pop("verdict"))

        outcome = d.pop("outcome")

        clicks = d.pop("clicks", UNSET)

        ads_paid_geo_reading_type_1_countries_item = cls(
            country=country,
            cost_micros=cost_micros,
            sales=sales,
            revenue_minor=revenue_minor,
            share_pct=share_pct,
            verdict=verdict,
            outcome=outcome,
            clicks=clicks,
        )

        ads_paid_geo_reading_type_1_countries_item.additional_properties = d
        return ads_paid_geo_reading_type_1_countries_item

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
