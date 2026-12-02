from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="GetRivalGapBriefResponse200Data")


@_attrs_define
class GetRivalGapBriefResponse200Data:
    """
    Attributes:
        text (str):
        releases (int): Releases with open gaps it covers.
        days (int):
        open_ (bool): True when `open=1` (every open gap, any age).
    """

    text: str
    releases: int
    days: int
    open_: bool
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        text = self.text

        releases = self.releases

        days = self.days

        open_ = self.open_

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "text": text,
                "releases": releases,
                "days": days,
                "open": open_,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        text = d.pop("text")

        releases = d.pop("releases")

        days = d.pop("days")

        open_ = d.pop("open")

        get_rival_gap_brief_response_200_data = cls(
            text=text,
            releases=releases,
            days=days,
            open_=open_,
        )

        get_rival_gap_brief_response_200_data.additional_properties = d
        return get_rival_gap_brief_response_200_data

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
