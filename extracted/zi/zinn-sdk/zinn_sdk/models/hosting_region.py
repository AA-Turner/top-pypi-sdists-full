from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

T = TypeVar("T", bound="HostingRegion")


@_attrs_define
class HostingRegion:
    """
    Attributes:
        code (str): The placement key a site or an order carries as `region`. Example: nbg1.
        slug (str): Our public identifier for the city; empty when we have not named it. Example: nuremberg.
        city (str): The city in English — a fallback for a client with no catalogue of its own. Example: Nuremberg.
        country (str): ISO-3166 alpha-2, or empty when unknown. Decorative; never the accessible name. Example: DE.
        name_key (str): The catalogue key for "City, Country" in the reader's language. Example: region.nbg1.
        available (bool): Derived from registered fleet capacity — a box in this region can take a new site right now.
            Always `true` unless `include=unavailable` was passed.
    """

    code: str
    slug: str
    city: str
    country: str
    name_key: str
    available: bool

    def to_dict(self) -> dict[str, Any]:
        code = self.code

        slug = self.slug

        city = self.city

        country = self.country

        name_key = self.name_key

        available = self.available

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "code": code,
                "slug": slug,
                "city": city,
                "country": country,
                "name_key": name_key,
                "available": available,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        code = d.pop("code")

        slug = d.pop("slug")

        city = d.pop("city")

        country = d.pop("country")

        name_key = d.pop("name_key")

        available = d.pop("available")

        hosting_region = cls(
            code=code,
            slug=slug,
            city=city,
            country=country,
            name_key=name_key,
            available=available,
        )

        return hosting_region
