from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define

T = TypeVar("T", bound="ComputeServerRegionMoveCitiesItem")


@_attrs_define
class ComputeServerRegionMoveCitiesItem:
    """
    Attributes:
        location (str):
        city (str):
        country (str): ISO 3166-1 alpha-2, `""` when unknown.
        available (bool | None): Buildable now for this server's size; `null` when unknown.
    """

    location: str
    city: str
    country: str
    available: bool | None

    def to_dict(self) -> dict[str, Any]:
        location = self.location

        city = self.city

        country = self.country

        available: bool | None
        available = self.available

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "location": location,
                "city": city,
                "country": country,
                "available": available,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        location = d.pop("location")

        city = d.pop("city")

        country = d.pop("country")

        def _parse_available(data: object) -> bool | None:
            if data is None:
                return data
            return cast(bool | None, data)

        available = _parse_available(d.pop("available"))

        compute_server_region_move_cities_item = cls(
            location=location,
            city=city,
            country=country,
            available=available,
        )

        return compute_server_region_move_cities_item
