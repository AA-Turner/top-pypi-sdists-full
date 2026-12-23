from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="LocalListingsDetails")


@_attrs_define
class LocalListingsDetails:
    """
    Attributes:
        business_name (str):
        address1 (str):
        city (str):
        postcode (str):
        country (str): ISO 3166-1 alpha-3 Example: GBR.
        telephone (str):
        address2 (str | Unset):
        region (str | Unset):
        website_url (str | Unset):
        category_id (int | Unset): The directory business category (search it first).
        category_name (str | Unset):
    """

    business_name: str
    address1: str
    city: str
    postcode: str
    country: str
    telephone: str
    address2: str | Unset = UNSET
    region: str | Unset = UNSET
    website_url: str | Unset = UNSET
    category_id: int | Unset = UNSET
    category_name: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        business_name = self.business_name

        address1 = self.address1

        city = self.city

        postcode = self.postcode

        country = self.country

        telephone = self.telephone

        address2 = self.address2

        region = self.region

        website_url = self.website_url

        category_id = self.category_id

        category_name = self.category_name

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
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
        if category_id is not UNSET:
            field_dict["category_id"] = category_id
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

        country = d.pop("country")

        telephone = d.pop("telephone")

        address2 = d.pop("address2", UNSET)

        region = d.pop("region", UNSET)

        website_url = d.pop("website_url", UNSET)

        category_id = d.pop("category_id", UNSET)

        category_name = d.pop("category_name", UNSET)

        local_listings_details = cls(
            business_name=business_name,
            address1=address1,
            city=city,
            postcode=postcode,
            country=country,
            telephone=telephone,
            address2=address2,
            region=region,
            website_url=website_url,
            category_id=category_id,
            category_name=category_name,
        )

        local_listings_details.additional_properties = d
        return local_listings_details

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
