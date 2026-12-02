from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="ComputeRegion")


@_attrs_define
class ComputeRegion:
    """One region a Zinn® Cloud machine can be bought in. Never names a supplier.

    Attributes:
        slug (str): Our identifier for the city, e.g. `nuremberg`. The client translates it.
        country (str): ISO 3166-1 alpha-2 country code.
        continent (str):
        zone (str): The Zinn® location id an order sends back (e.g. `falkenstein`, `london-2`; an opaque `aws-…` or
            `gcp-…` id on those ranges), never a supplier zone code.
        provider (str): The provider id an order sends back; our own fleet's is `zinn-<location id>`.
    """

    slug: str
    country: str
    continent: str
    zone: str
    provider: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        slug = self.slug

        country = self.country

        continent = self.continent

        zone = self.zone

        provider = self.provider

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "slug": slug,
                "country": country,
                "continent": continent,
                "zone": zone,
                "provider": provider,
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

        compute_region = cls(
            slug=slug,
            country=country,
            continent=continent,
            zone=zone,
            provider=provider,
        )

        compute_region.additional_properties = d
        return compute_region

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
