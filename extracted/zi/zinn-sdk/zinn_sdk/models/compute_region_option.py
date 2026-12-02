from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="ComputeRegionOption")


@_attrs_define
class ComputeRegionOption:
    """
    Attributes:
        slug (str):
        country (str):
        continent (str):
        zone (str):
        provider (str):
        distance_km (int | None): Great-circle distance from the place asked for; `0` for an exact match, `null` for a
            whole country.
        latency_ms (int | None): An estimated round trip from distance alone — never a measurement.
    """

    slug: str
    country: str
    continent: str
    zone: str
    provider: str
    distance_km: int | None
    latency_ms: int | None
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        slug = self.slug

        country = self.country

        continent = self.continent

        zone = self.zone

        provider = self.provider

        distance_km: int | None
        distance_km = self.distance_km

        latency_ms: int | None
        latency_ms = self.latency_ms

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "slug": slug,
                "country": country,
                "continent": continent,
                "zone": zone,
                "provider": provider,
                "distance_km": distance_km,
                "latency_ms": latency_ms,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        slug = d.pop("slug")

        country = d.pop("country")

        continent = d.pop("continent")

        zone = d.pop("zone")

        provider = d.pop("provider")

        def _parse_distance_km(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        distance_km = _parse_distance_km(d.pop("distance_km"))

        def _parse_latency_ms(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        latency_ms = _parse_latency_ms(d.pop("latency_ms"))

        compute_region_option = cls(
            slug=slug,
            country=country,
            continent=continent,
            zone=zone,
            provider=provider,
            distance_km=distance_km,
            latency_ms=latency_ms,
        )

        compute_region_option.additional_properties = d
        return compute_region_option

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
