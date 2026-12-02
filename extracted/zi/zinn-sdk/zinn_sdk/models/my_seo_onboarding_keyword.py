from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="MySeoOnboardingKeyword")


@_attrs_define
class MySeoOnboardingKeyword:
    """
    Attributes:
        phrase (str):
        target_page (str): The page this keyword should rank.
        difficulty_type (None | str | Unset): Easy, Medium or Hard once scored; null until then.
    """

    phrase: str
    target_page: str
    difficulty_type: None | str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        phrase = self.phrase

        target_page = self.target_page

        difficulty_type: None | str | Unset
        if isinstance(self.difficulty_type, Unset):
            difficulty_type = UNSET
        else:
            difficulty_type = self.difficulty_type

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "phrase": phrase,
                "target_page": target_page,
            }
        )
        if difficulty_type is not UNSET:
            field_dict["difficulty_type"] = difficulty_type

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        phrase = d.pop("phrase")

        target_page = d.pop("target_page")

        def _parse_difficulty_type(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        difficulty_type = _parse_difficulty_type(d.pop("difficulty_type", UNSET))

        my_seo_onboarding_keyword = cls(
            phrase=phrase,
            target_page=target_page,
            difficulty_type=difficulty_type,
        )

        my_seo_onboarding_keyword.additional_properties = d
        return my_seo_onboarding_keyword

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
