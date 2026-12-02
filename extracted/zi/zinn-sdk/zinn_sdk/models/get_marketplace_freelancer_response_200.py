from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.marketplace_freelancer_rate_unit import MarketplaceFreelancerRateUnit
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.get_marketplace_freelancer_response_200_listings_item import (
        GetMarketplaceFreelancerResponse200ListingsItem,
    )
    from ..models.marketplace_portfolio_item import MarketplacePortfolioItem


T = TypeVar("T", bound="GetMarketplaceFreelancerResponse200")


@_attrs_define
class GetMarketplaceFreelancerResponse200:
    """
    Attributes:
        slug (str):
        display_name (str):
        headline (str):
        bio (str):
        skills (list[str]):
        project_types (list[str]):
        languages (list[str]):
        rate_minor (int | None):
        rate_currency (str):
        rate_unit (MarketplaceFreelancerRateUnit):
        portfolio (list[MarketplacePortfolioItem]):
        listings (list[GetMarketplaceFreelancerResponse200ListingsItem]):
        country (str | Unset):
    """

    slug: str
    display_name: str
    headline: str
    bio: str
    skills: list[str]
    project_types: list[str]
    languages: list[str]
    rate_minor: int | None
    rate_currency: str
    rate_unit: MarketplaceFreelancerRateUnit
    portfolio: list[MarketplacePortfolioItem]
    listings: list[GetMarketplaceFreelancerResponse200ListingsItem]
    country: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        slug = self.slug

        display_name = self.display_name

        headline = self.headline

        bio = self.bio

        skills = self.skills

        project_types = self.project_types

        languages = self.languages

        rate_minor: int | None
        rate_minor = self.rate_minor

        rate_currency = self.rate_currency

        rate_unit = self.rate_unit.value

        portfolio = []
        for portfolio_item_data in self.portfolio:
            portfolio_item = portfolio_item_data.to_dict()
            portfolio.append(portfolio_item)

        listings = []
        for listings_item_data in self.listings:
            listings_item = listings_item_data.to_dict()
            listings.append(listings_item)

        country = self.country

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "slug": slug,
                "display_name": display_name,
                "headline": headline,
                "bio": bio,
                "skills": skills,
                "project_types": project_types,
                "languages": languages,
                "rate_minor": rate_minor,
                "rate_currency": rate_currency,
                "rate_unit": rate_unit,
                "portfolio": portfolio,
                "listings": listings,
            }
        )
        if country is not UNSET:
            field_dict["country"] = country

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.get_marketplace_freelancer_response_200_listings_item import (
            GetMarketplaceFreelancerResponse200ListingsItem,  # noqa: PLC0415
        )
        from ..models.marketplace_portfolio_item import MarketplacePortfolioItem  # noqa: PLC0415

        d = dict(src_dict)
        slug = d.pop("slug")

        display_name = d.pop("display_name")

        headline = d.pop("headline")

        bio = d.pop("bio")

        skills = cast(list[str], d.pop("skills"))

        project_types = cast(list[str], d.pop("project_types"))

        languages = cast(list[str], d.pop("languages"))

        def _parse_rate_minor(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        rate_minor = _parse_rate_minor(d.pop("rate_minor"))

        rate_currency = d.pop("rate_currency")

        rate_unit = MarketplaceFreelancerRateUnit(d.pop("rate_unit"))

        portfolio = []
        _portfolio = d.pop("portfolio")
        for portfolio_item_data in _portfolio:
            portfolio_item = MarketplacePortfolioItem.from_dict(portfolio_item_data)

            portfolio.append(portfolio_item)

        listings = []
        _listings = d.pop("listings")
        for listings_item_data in _listings:
            listings_item = GetMarketplaceFreelancerResponse200ListingsItem.from_dict(listings_item_data)

            listings.append(listings_item)

        country = d.pop("country", UNSET)

        get_marketplace_freelancer_response_200 = cls(
            slug=slug,
            display_name=display_name,
            headline=headline,
            bio=bio,
            skills=skills,
            project_types=project_types,
            languages=languages,
            rate_minor=rate_minor,
            rate_currency=rate_currency,
            rate_unit=rate_unit,
            portfolio=portfolio,
            listings=listings,
            country=country,
        )

        get_marketplace_freelancer_response_200.additional_properties = d
        return get_marketplace_freelancer_response_200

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
