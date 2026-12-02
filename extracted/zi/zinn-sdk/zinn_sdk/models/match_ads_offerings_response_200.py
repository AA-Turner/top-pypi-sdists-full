from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="MatchAdsOfferingsResponse200")


@_attrs_define
class MatchAdsOfferingsResponse200:
    """
    Attributes:
        matched (int):
        unchanged (int):
        kept_person (int):
        unmatched (int):
    """

    matched: int
    unchanged: int
    kept_person: int
    unmatched: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        matched = self.matched

        unchanged = self.unchanged

        kept_person = self.kept_person

        unmatched = self.unmatched

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "matched": matched,
                "unchanged": unchanged,
                "kept_person": kept_person,
                "unmatched": unmatched,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        matched = d.pop("matched")

        unchanged = d.pop("unchanged")

        kept_person = d.pop("kept_person")

        unmatched = d.pop("unmatched")

        match_ads_offerings_response_200 = cls(
            matched=matched,
            unchanged=unchanged,
            kept_person=kept_person,
            unmatched=unmatched,
        )

        match_ads_offerings_response_200.additional_properties = d
        return match_ads_offerings_response_200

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
