from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="PublicKeywordCheckAvailability")


@_attrs_define
class PublicKeywordCheckAvailability:
    """
    Attributes:
        enabled (bool): Whether a check can be made right now.
        max_keywords (int): How many keywords one check may name.
        countries (list[str]): The markets offered, as lower-case ISO 3166-1 alpha-2 codes.
    """

    enabled: bool
    max_keywords: int
    countries: list[str]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        enabled = self.enabled

        max_keywords = self.max_keywords

        countries = self.countries

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "enabled": enabled,
                "max_keywords": max_keywords,
                "countries": countries,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        enabled = d.pop("enabled")

        max_keywords = d.pop("max_keywords")

        countries = cast(list[str], d.pop("countries"))

        public_keyword_check_availability = cls(
            enabled=enabled,
            max_keywords=max_keywords,
            countries=countries,
        )

        public_keyword_check_availability.additional_properties = d
        return public_keyword_check_availability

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
