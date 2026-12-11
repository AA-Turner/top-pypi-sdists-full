from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

from ..types import UNSET, Unset

T = TypeVar("T", bound="SeoAutopilotAddress")


@_attrs_define
class SeoAutopilotAddress:
    """
    Attributes:
        street (str | Unset):
        city (str | Unset):
        region (str | Unset):
        postcode (str | Unset):
        country (str | Unset):
    """

    street: str | Unset = UNSET
    city: str | Unset = UNSET
    region: str | Unset = UNSET
    postcode: str | Unset = UNSET
    country: str | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        street = self.street

        city = self.city

        region = self.region

        postcode = self.postcode

        country = self.country

        field_dict: dict[str, Any] = {}

        field_dict.update({})
        if street is not UNSET:
            field_dict["street"] = street
        if city is not UNSET:
            field_dict["city"] = city
        if region is not UNSET:
            field_dict["region"] = region
        if postcode is not UNSET:
            field_dict["postcode"] = postcode
        if country is not UNSET:
            field_dict["country"] = country

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        street = d.pop("street", UNSET)

        city = d.pop("city", UNSET)

        region = d.pop("region", UNSET)

        postcode = d.pop("postcode", UNSET)

        country = d.pop("country", UNSET)

        seo_autopilot_address = cls(
            street=street,
            city=city,
            region=region,
            postcode=postcode,
            country=country,
        )

        return seo_autopilot_address
