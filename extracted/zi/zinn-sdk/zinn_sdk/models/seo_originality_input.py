from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="SeoOriginalityInput")


@_attrs_define
class SeoOriginalityInput:
    """
    Attributes:
        phrases (list[str]): The draft's sentences to search; those under 8 words and repeats are dropped, and at most
            20 may remain.
        language (str | Unset):  Example: en.
    """

    phrases: list[str]
    language: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        phrases = self.phrases

        language = self.language

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "phrases": phrases,
            }
        )
        if language is not UNSET:
            field_dict["language"] = language

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        phrases = cast(list[str], d.pop("phrases"))

        language = d.pop("language", UNSET)

        seo_originality_input = cls(
            phrases=phrases,
            language=language,
        )

        seo_originality_input.additional_properties = d
        return seo_originality_input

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
