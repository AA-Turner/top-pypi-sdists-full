from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="AiVisibilityMarket")


@_attrs_define
class AiVisibilityMarket:
    """One AI-answer market.

    Attributes:
        location_code (int):
        country_iso (str):
        location_name (str):
        language_code (str):
        language_name (str):
        chat_gpt (bool): Whether ChatGPT answers exist for this market.
        included (bool | Unset): On a brand's list, whether this market is the included one.
    """

    location_code: int
    country_iso: str
    location_name: str
    language_code: str
    language_name: str
    chat_gpt: bool
    included: bool | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        location_code = self.location_code

        country_iso = self.country_iso

        location_name = self.location_name

        language_code = self.language_code

        language_name = self.language_name

        chat_gpt = self.chat_gpt

        included = self.included

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "location_code": location_code,
                "country_iso": country_iso,
                "location_name": location_name,
                "language_code": language_code,
                "language_name": language_name,
                "chat_gpt": chat_gpt,
            }
        )
        if included is not UNSET:
            field_dict["included"] = included

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        location_code = d.pop("location_code")

        country_iso = d.pop("country_iso")

        location_name = d.pop("location_name")

        language_code = d.pop("language_code")

        language_name = d.pop("language_name")

        chat_gpt = d.pop("chat_gpt")

        included = d.pop("included", UNSET)

        ai_visibility_market = cls(
            location_code=location_code,
            country_iso=country_iso,
            location_name=location_name,
            language_code=language_code,
            language_name=language_name,
            chat_gpt=chat_gpt,
            included=included,
        )

        ai_visibility_market.additional_properties = d
        return ai_visibility_market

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
