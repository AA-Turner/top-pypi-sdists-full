from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

from ..models.partner_seo_listings_business_country import PartnerSeoListingsBusinessCountry
from ..types import UNSET, Unset

T = TypeVar("T", bound="PartnerSeoListingsBusiness")


@_attrs_define
class PartnerSeoListingsBusiness:
    """The business to list (Local Listings packs `seo_addon_local_25` and `seo_addon_local_50`). Any other name is
    refused.

        Attributes:
            business_name (str):
            address1 (str):
            city (str):
            postcode (str):
            country (PartnerSeoListingsBusinessCountry): ISO 3166-1 alpha-3.
            telephone (str): With the country code, for example +44 20 7946 0000.
            address2 (str | Unset):
            region (str | Unset):
            website_url (str | Unset):
            category_name (str | Unset): What the business does, in your buyer's words. Our team picks the directory
                category.
    """

    business_name: str
    address1: str
    city: str
    postcode: str
    country: PartnerSeoListingsBusinessCountry
    telephone: str
    address2: str | Unset = UNSET
    region: str | Unset = UNSET
    website_url: str | Unset = UNSET
    category_name: str | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        business_name = self.business_name

        address1 = self.address1

        city = self.city

        postcode = self.postcode

        country = self.country.value

        telephone = self.telephone

        address2 = self.address2

        region = self.region

        website_url = self.website_url

        category_name = self.category_name

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "business_name": business_name,
                "address1": address1,
                "city": city,
                "postcode": postcode,
                "country": country,
                "telephone": telephone,
            }
        )
        if address2 is not UNSET:
            field_dict["address2"] = address2
        if region is not UNSET:
            field_dict["region"] = region
        if website_url is not UNSET:
            field_dict["website_url"] = website_url
        if category_name is not UNSET:
            field_dict["category_name"] = category_name

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        business_name = d.pop("business_name")

        address1 = d.pop("address1")

        city = d.pop("city")

        postcode = d.pop("postcode")

        country = PartnerSeoListingsBusinessCountry(d.pop("country"))

        telephone = d.pop("telephone")

        address2 = d.pop("address2", UNSET)

        region = d.pop("region", UNSET)

        website_url = d.pop("website_url", UNSET)

        category_name = d.pop("category_name", UNSET)

        partner_seo_listings_business = cls(
            business_name=business_name,
            address1=address1,
            city=city,
            postcode=postcode,
            country=country,
            telephone=telephone,
            address2=address2,
            region=region,
            website_url=website_url,
            category_name=category_name,
        )

        return partner_seo_listings_business
