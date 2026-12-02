from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="SeoProductPlacesPlacesItem")


@_attrs_define
class SeoProductPlacesPlacesItem:
    """
    Attributes:
        name (str):
        cid (str): Google's id for the place — what the grid finds you by.
        place_id (str): What Google reviews are read by.
        address (str):
        lat (float | None):
        lng (float | None):
        domain (str):
        category (str):
        rating (float | None):
        votes (int):
    """

    name: str
    cid: str
    place_id: str
    address: str
    lat: float | None
    lng: float | None
    domain: str
    category: str
    rating: float | None
    votes: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        name = self.name

        cid = self.cid

        place_id = self.place_id

        address = self.address

        lat: float | None
        lat = self.lat

        lng: float | None
        lng = self.lng

        domain = self.domain

        category = self.category

        rating: float | None
        rating = self.rating

        votes = self.votes

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "name": name,
                "cid": cid,
                "place_id": place_id,
                "address": address,
                "lat": lat,
                "lng": lng,
                "domain": domain,
                "category": category,
                "rating": rating,
                "votes": votes,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        name = d.pop("name")

        cid = d.pop("cid")

        place_id = d.pop("place_id")

        address = d.pop("address")

        def _parse_lat(data: object) -> float | None:
            if data is None:
                return data
            return cast(float | None, data)

        lat = _parse_lat(d.pop("lat"))

        def _parse_lng(data: object) -> float | None:
            if data is None:
                return data
            return cast(float | None, data)

        lng = _parse_lng(d.pop("lng"))

        domain = d.pop("domain")

        category = d.pop("category")

        def _parse_rating(data: object) -> float | None:
            if data is None:
                return data
            return cast(float | None, data)

        rating = _parse_rating(d.pop("rating"))

        votes = d.pop("votes")

        seo_product_places_places_item = cls(
            name=name,
            cid=cid,
            place_id=place_id,
            address=address,
            lat=lat,
            lng=lng,
            domain=domain,
            category=category,
            rating=rating,
            votes=votes,
        )

        seo_product_places_places_item.additional_properties = d
        return seo_product_places_places_item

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
