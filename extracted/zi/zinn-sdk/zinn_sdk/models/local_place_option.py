from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="LocalPlaceOption")


@_attrs_define
class LocalPlaceOption:
    """
    Attributes:
        geo_id (int): Google's geotarget id for the place.
        name (str): Most specific first, e.g. `Leeds,West Yorkshire,England,United Kingdom`.
        country (str):
        kind (str): City, Post town, County, Region, Country, …
    """

    geo_id: int
    name: str
    country: str
    kind: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        geo_id = self.geo_id

        name = self.name

        country = self.country

        kind = self.kind

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "geo_id": geo_id,
                "name": name,
                "country": country,
                "kind": kind,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        geo_id = d.pop("geo_id")

        name = d.pop("name")

        country = d.pop("country")

        kind = d.pop("kind")

        local_place_option = cls(
            geo_id=geo_id,
            name=name,
            country=country,
            kind=kind,
        )

        local_place_option.additional_properties = d
        return local_place_option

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
