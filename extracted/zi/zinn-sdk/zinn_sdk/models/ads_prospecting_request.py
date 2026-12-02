from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.ads_prospecting_request_business_type import AdsProspectingRequestBusinessType
from ..types import UNSET, Unset

T = TypeVar("T", bound="AdsProspectingRequest")


@_attrs_define
class AdsProspectingRequest:
    """
    Attributes:
        brand (str):
        category (list[str]):
        final_url (str):
        country (str): ISO 3166-1 alpha-2.
        business_type (AdsProspectingRequestBusinessType | Unset):
        paid (bool | None | Unset): null = the business type's default (freemium is not paid).
        brand_terms (list[str] | Unset):
        problems (list[str] | Unset):
        competitors (list[str] | Unset):
        language (str | Unset):  Default: 'en'.
        daily_budget_minor (int | None | Unset): Minor units of the account currency; null = Recommended (five whole
            units, also the floor).
        headlines (list[str] | Unset):
        descriptions (list[str] | Unset):
    """

    brand: str
    category: list[str]
    final_url: str
    country: str
    business_type: AdsProspectingRequestBusinessType | Unset = UNSET
    paid: bool | None | Unset = UNSET
    brand_terms: list[str] | Unset = UNSET
    problems: list[str] | Unset = UNSET
    competitors: list[str] | Unset = UNSET
    language: str | Unset = "en"
    daily_budget_minor: int | None | Unset = UNSET
    headlines: list[str] | Unset = UNSET
    descriptions: list[str] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        brand = self.brand

        category = self.category

        final_url = self.final_url

        country = self.country

        business_type: str | Unset = UNSET
        if not isinstance(self.business_type, Unset):
            business_type = self.business_type.value

        paid: bool | None | Unset
        if isinstance(self.paid, Unset):
            paid = UNSET
        else:
            paid = self.paid

        brand_terms: list[str] | Unset = UNSET
        if not isinstance(self.brand_terms, Unset):
            brand_terms = self.brand_terms

        problems: list[str] | Unset = UNSET
        if not isinstance(self.problems, Unset):
            problems = self.problems

        competitors: list[str] | Unset = UNSET
        if not isinstance(self.competitors, Unset):
            competitors = self.competitors

        language = self.language

        daily_budget_minor: int | None | Unset
        if isinstance(self.daily_budget_minor, Unset):
            daily_budget_minor = UNSET
        else:
            daily_budget_minor = self.daily_budget_minor

        headlines: list[str] | Unset = UNSET
        if not isinstance(self.headlines, Unset):
            headlines = self.headlines

        descriptions: list[str] | Unset = UNSET
        if not isinstance(self.descriptions, Unset):
            descriptions = self.descriptions

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "brand": brand,
                "category": category,
                "final_url": final_url,
                "country": country,
            }
        )
        if business_type is not UNSET:
            field_dict["business_type"] = business_type
        if paid is not UNSET:
            field_dict["paid"] = paid
        if brand_terms is not UNSET:
            field_dict["brand_terms"] = brand_terms
        if problems is not UNSET:
            field_dict["problems"] = problems
        if competitors is not UNSET:
            field_dict["competitors"] = competitors
        if language is not UNSET:
            field_dict["language"] = language
        if daily_budget_minor is not UNSET:
            field_dict["daily_budget_minor"] = daily_budget_minor
        if headlines is not UNSET:
            field_dict["headlines"] = headlines
        if descriptions is not UNSET:
            field_dict["descriptions"] = descriptions

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        brand = d.pop("brand")

        category = cast(list[str], d.pop("category"))

        final_url = d.pop("final_url")

        country = d.pop("country")

        _business_type = d.pop("business_type", UNSET)
        business_type: AdsProspectingRequestBusinessType | Unset
        if isinstance(_business_type, Unset):
            business_type = UNSET
        else:
            business_type = AdsProspectingRequestBusinessType(_business_type)

        def _parse_paid(data: object) -> bool | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(bool | None | Unset, data)

        paid = _parse_paid(d.pop("paid", UNSET))

        brand_terms = cast(list[str], d.pop("brand_terms", UNSET))

        problems = cast(list[str], d.pop("problems", UNSET))

        competitors = cast(list[str], d.pop("competitors", UNSET))

        language = d.pop("language", UNSET)

        def _parse_daily_budget_minor(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        daily_budget_minor = _parse_daily_budget_minor(d.pop("daily_budget_minor", UNSET))

        headlines = cast(list[str], d.pop("headlines", UNSET))

        descriptions = cast(list[str], d.pop("descriptions", UNSET))

        ads_prospecting_request = cls(
            brand=brand,
            category=category,
            final_url=final_url,
            country=country,
            business_type=business_type,
            paid=paid,
            brand_terms=brand_terms,
            problems=problems,
            competitors=competitors,
            language=language,
            daily_budget_minor=daily_budget_minor,
            headlines=headlines,
            descriptions=descriptions,
        )

        ads_prospecting_request.additional_properties = d
        return ads_prospecting_request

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
