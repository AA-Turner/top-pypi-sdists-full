from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="LocalFindResult")


@_attrs_define
class LocalFindResult:
    """
    Attributes:
        cid (str):
        name (str):
        domain (str):
        address (str):
        category (str):
        rating (float | None):
        votes (int):
        position (int):
    """

    cid: str
    name: str
    domain: str
    address: str
    category: str
    rating: float | None
    votes: int
    position: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        cid = self.cid

        name = self.name

        domain = self.domain

        address = self.address

        category = self.category

        rating: float | None
        rating = self.rating

        votes = self.votes

        position = self.position

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "cid": cid,
                "name": name,
                "domain": domain,
                "address": address,
                "category": category,
                "rating": rating,
                "votes": votes,
                "position": position,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        cid = d.pop("cid")

        name = d.pop("name")

        domain = d.pop("domain")

        address = d.pop("address")

        category = d.pop("category")

        def _parse_rating(data: object) -> float | None:
            if data is None:
                return data
            return cast(float | None, data)

        rating = _parse_rating(d.pop("rating"))

        votes = d.pop("votes")

        position = d.pop("position")

        local_find_result = cls(
            cid=cid,
            name=name,
            domain=domain,
            address=address,
            category=category,
            rating=rating,
            votes=votes,
            position=position,
        )

        local_find_result.additional_properties = d
        return local_find_result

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
