from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="LocalReading")


@_attrs_define
class LocalReading:
    """
    Attributes:
        checked_at (datetime.datetime):
        map_position (int | None): Position on Google Maps; `null` = not in the listings read.
        map_depth (int):
        pack_position (int | None): Position in the local 3-pack on the results page.
        organic_position (int | None): The website's organic position.
        organic_url (str):
        organic_depth (int):
        rating (float | None):
        votes (int | None):
    """

    checked_at: datetime.datetime
    map_position: int | None
    map_depth: int
    pack_position: int | None
    organic_position: int | None
    organic_url: str
    organic_depth: int
    rating: float | None
    votes: int | None
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        checked_at = self.checked_at.isoformat()

        map_position: int | None
        map_position = self.map_position

        map_depth = self.map_depth

        pack_position: int | None
        pack_position = self.pack_position

        organic_position: int | None
        organic_position = self.organic_position

        organic_url = self.organic_url

        organic_depth = self.organic_depth

        rating: float | None
        rating = self.rating

        votes: int | None
        votes = self.votes

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "checked_at": checked_at,
                "map_position": map_position,
                "map_depth": map_depth,
                "pack_position": pack_position,
                "organic_position": organic_position,
                "organic_url": organic_url,
                "organic_depth": organic_depth,
                "rating": rating,
                "votes": votes,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        checked_at = datetime.datetime.fromisoformat(d.pop("checked_at"))

        def _parse_map_position(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        map_position = _parse_map_position(d.pop("map_position"))

        map_depth = d.pop("map_depth")

        def _parse_pack_position(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        pack_position = _parse_pack_position(d.pop("pack_position"))

        def _parse_organic_position(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        organic_position = _parse_organic_position(d.pop("organic_position"))

        organic_url = d.pop("organic_url")

        organic_depth = d.pop("organic_depth")

        def _parse_rating(data: object) -> float | None:
            if data is None:
                return data
            return cast(float | None, data)

        rating = _parse_rating(d.pop("rating"))

        def _parse_votes(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        votes = _parse_votes(d.pop("votes"))

        local_reading = cls(
            checked_at=checked_at,
            map_position=map_position,
            map_depth=map_depth,
            pack_position=pack_position,
            organic_position=organic_position,
            organic_url=organic_url,
            organic_depth=organic_depth,
            rating=rating,
            votes=votes,
        )

        local_reading.additional_properties = d
        return local_reading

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
