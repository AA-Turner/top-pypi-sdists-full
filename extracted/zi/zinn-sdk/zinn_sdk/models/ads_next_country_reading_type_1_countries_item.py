from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.ads_next_country_reading_type_1_countries_item_risks_item import (
    AdsNextCountryReadingType1CountriesItemRisksItem,
)
from ..models.ads_next_country_reading_type_1_countries_item_verdict import (
    AdsNextCountryReadingType1CountriesItemVerdict,
)
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.ads_next_country_reading_type_1_countries_item_collisions_item import (
        AdsNextCountryReadingType1CountriesItemCollisionsItem,
    )
    from ..models.ads_next_country_reading_type_1_countries_item_tax import AdsNextCountryReadingType1CountriesItemTax


T = TypeVar("T", bound="AdsNextCountryReadingType1CountriesItem")


@_attrs_define
class AdsNextCountryReadingType1CountriesItem:
    """
    Attributes:
        rank (int):
        country (str):
        sales (int):
        revenue_minor (int):
        signups (int):
        searches (int): Average monthly searches (Keyword Planner).
        cpc_micros (int): Expected cost per click (Keyword Planner).
        verdict (AdsNextCountryReadingType1CountriesItemVerdict):
        risks (list[AdsNextCountryReadingType1CountriesItemRisksItem]):
        outcome (str):
        location (int | Unset):
        tax (AdsNextCountryReadingType1CountriesItemTax | Unset):
        collisions (list[AdsNextCountryReadingType1CountriesItemCollisionsItem] | Unset):
    """

    rank: int
    country: str
    sales: int
    revenue_minor: int
    signups: int
    searches: int
    cpc_micros: int
    verdict: AdsNextCountryReadingType1CountriesItemVerdict
    risks: list[AdsNextCountryReadingType1CountriesItemRisksItem]
    outcome: str
    location: int | Unset = UNSET
    tax: AdsNextCountryReadingType1CountriesItemTax | Unset = UNSET
    collisions: list[AdsNextCountryReadingType1CountriesItemCollisionsItem] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        rank = self.rank

        country = self.country

        sales = self.sales

        revenue_minor = self.revenue_minor

        signups = self.signups

        searches = self.searches

        cpc_micros = self.cpc_micros

        verdict = self.verdict.value

        risks = []
        for risks_item_data in self.risks:
            risks_item = risks_item_data.value
            risks.append(risks_item)

        outcome = self.outcome

        location = self.location

        tax: dict[str, Any] | Unset = UNSET
        if not isinstance(self.tax, Unset):
            tax = self.tax.to_dict()

        collisions: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.collisions, Unset):
            collisions = []
            for collisions_item_data in self.collisions:
                collisions_item = collisions_item_data.to_dict()
                collisions.append(collisions_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "rank": rank,
                "country": country,
                "sales": sales,
                "revenue_minor": revenue_minor,
                "signups": signups,
                "searches": searches,
                "cpc_micros": cpc_micros,
                "verdict": verdict,
                "risks": risks,
                "outcome": outcome,
            }
        )
        if location is not UNSET:
            field_dict["location"] = location
        if tax is not UNSET:
            field_dict["tax"] = tax
        if collisions is not UNSET:
            field_dict["collisions"] = collisions

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.ads_next_country_reading_type_1_countries_item_collisions_item import (
            AdsNextCountryReadingType1CountriesItemCollisionsItem,  # noqa: PLC0415
        )
        from ..models.ads_next_country_reading_type_1_countries_item_tax import (
            AdsNextCountryReadingType1CountriesItemTax,  # noqa: PLC0415
        )

        d = dict(src_dict)
        rank = d.pop("rank")

        country = d.pop("country")

        sales = d.pop("sales")

        revenue_minor = d.pop("revenue_minor")

        signups = d.pop("signups")

        searches = d.pop("searches")

        cpc_micros = d.pop("cpc_micros")

        verdict = AdsNextCountryReadingType1CountriesItemVerdict(d.pop("verdict"))

        risks = []
        _risks = d.pop("risks")
        for risks_item_data in _risks:
            risks_item = AdsNextCountryReadingType1CountriesItemRisksItem(risks_item_data)

            risks.append(risks_item)

        outcome = d.pop("outcome")

        location = d.pop("location", UNSET)

        _tax = d.pop("tax", UNSET)
        tax: AdsNextCountryReadingType1CountriesItemTax | Unset
        if isinstance(_tax, Unset):
            tax = UNSET
        else:
            tax = AdsNextCountryReadingType1CountriesItemTax.from_dict(_tax)

        _collisions = d.pop("collisions", UNSET)
        collisions: list[AdsNextCountryReadingType1CountriesItemCollisionsItem] | Unset = UNSET
        if _collisions is not UNSET:
            collisions = []
            for collisions_item_data in _collisions:
                collisions_item = AdsNextCountryReadingType1CountriesItemCollisionsItem.from_dict(collisions_item_data)

                collisions.append(collisions_item)

        ads_next_country_reading_type_1_countries_item = cls(
            rank=rank,
            country=country,
            sales=sales,
            revenue_minor=revenue_minor,
            signups=signups,
            searches=searches,
            cpc_micros=cpc_micros,
            verdict=verdict,
            risks=risks,
            outcome=outcome,
            location=location,
            tax=tax,
            collisions=collisions,
        )

        ads_next_country_reading_type_1_countries_item.additional_properties = d
        return ads_next_country_reading_type_1_countries_item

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
