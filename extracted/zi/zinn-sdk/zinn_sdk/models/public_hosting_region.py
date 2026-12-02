from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

T = TypeVar("T", bound="PublicHostingRegion")


@_attrs_define
class PublicHostingRegion:
    """
    Attributes:
        slug (str):  Example: nuremberg.
        city (str):  Example: Nuremberg.
        country (str):  Example: DE.
    """

    slug: str
    city: str
    country: str

    def to_dict(self) -> dict[str, Any]:
        slug = self.slug

        city = self.city

        country = self.country

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "slug": slug,
                "city": city,
                "country": country,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        slug = d.pop("slug")

        city = d.pop("city")

        country = d.pop("country")

        public_hosting_region = cls(
            slug=slug,
            city=city,
            country=country,
        )

        return public_hosting_region
