from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="KeywordCheckCreate")


@_attrs_define
class KeywordCheckCreate:
    """
    Attributes:
        keywords (list[str]):
        country (str | Unset): One of `countries` from the availability read. Default: 'us'.
        casino (bool | Unset): Price the casino twin of the package. Default: False.
        human_token (str | Unset): The bot-check token from the page, when the check is enforced.
    """

    keywords: list[str]
    country: str | Unset = "us"
    casino: bool | Unset = False
    human_token: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        keywords = self.keywords

        country = self.country

        casino = self.casino

        human_token = self.human_token

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "keywords": keywords,
            }
        )
        if country is not UNSET:
            field_dict["country"] = country
        if casino is not UNSET:
            field_dict["casino"] = casino
        if human_token is not UNSET:
            field_dict["human_token"] = human_token

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        keywords = cast(list[str], d.pop("keywords"))

        country = d.pop("country", UNSET)

        casino = d.pop("casino", UNSET)

        human_token = d.pop("human_token", UNSET)

        keyword_check_create = cls(
            keywords=keywords,
            country=country,
            casino=casino,
            human_token=human_token,
        )

        keyword_check_create.additional_properties = d
        return keyword_check_create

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
