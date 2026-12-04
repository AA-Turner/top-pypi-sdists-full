from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.seo_client_keyword_difficulty_type import SeoClientKeywordDifficultyType
from ..types import UNSET, Unset

T = TypeVar("T", bound="SeoClientKeyword")


@_attrs_define
class SeoClientKeyword:
    """One keyword with its target URL and difficulty score/type. Staff may type the score; a keyword saved without one is
    scored by the keyword-research supplier in the background (ruling R9) and gets difficulty, difficulty_type and
    difficulty_on. A score staff typed is never overwritten.

        Attributes:
            phrase (str):
            target_page (str | Unset):
            location (str | Unset):
            language (str | Unset):
            difficulty (int | None | Unset):
            difficulty_type (SeoClientKeywordDifficultyType | Unset):
            difficulty_on (datetime.date | Unset):
            became_harder (bool | Unset):
            difficulty_tried_on (datetime.date | Unset): The day the supplier was last asked to score this keyword. It is
                asked at most once a day, so a phrase the supplier cannot score does not cost a request on every edit.
    """

    phrase: str
    target_page: str | Unset = UNSET
    location: str | Unset = UNSET
    language: str | Unset = UNSET
    difficulty: int | None | Unset = UNSET
    difficulty_type: SeoClientKeywordDifficultyType | Unset = UNSET
    difficulty_on: datetime.date | Unset = UNSET
    became_harder: bool | Unset = UNSET
    difficulty_tried_on: datetime.date | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        phrase = self.phrase

        target_page = self.target_page

        location = self.location

        language = self.language

        difficulty: int | None | Unset
        if isinstance(self.difficulty, Unset):
            difficulty = UNSET
        else:
            difficulty = self.difficulty

        difficulty_type: str | Unset = UNSET
        if not isinstance(self.difficulty_type, Unset):
            difficulty_type = self.difficulty_type.value

        difficulty_on: str | Unset = UNSET
        if not isinstance(self.difficulty_on, Unset):
            difficulty_on = self.difficulty_on.isoformat()

        became_harder = self.became_harder

        difficulty_tried_on: str | Unset = UNSET
        if not isinstance(self.difficulty_tried_on, Unset):
            difficulty_tried_on = self.difficulty_tried_on.isoformat()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "phrase": phrase,
            }
        )
        if target_page is not UNSET:
            field_dict["target_page"] = target_page
        if location is not UNSET:
            field_dict["location"] = location
        if language is not UNSET:
            field_dict["language"] = language
        if difficulty is not UNSET:
            field_dict["difficulty"] = difficulty
        if difficulty_type is not UNSET:
            field_dict["difficulty_type"] = difficulty_type
        if difficulty_on is not UNSET:
            field_dict["difficulty_on"] = difficulty_on
        if became_harder is not UNSET:
            field_dict["became_harder"] = became_harder
        if difficulty_tried_on is not UNSET:
            field_dict["difficulty_tried_on"] = difficulty_tried_on

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        phrase = d.pop("phrase")

        target_page = d.pop("target_page", UNSET)

        location = d.pop("location", UNSET)

        language = d.pop("language", UNSET)

        def _parse_difficulty(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        difficulty = _parse_difficulty(d.pop("difficulty", UNSET))

        _difficulty_type = d.pop("difficulty_type", UNSET)
        difficulty_type: SeoClientKeywordDifficultyType | Unset
        if isinstance(_difficulty_type, Unset):
            difficulty_type = UNSET
        else:
            difficulty_type = SeoClientKeywordDifficultyType(_difficulty_type)

        _difficulty_on = d.pop("difficulty_on", UNSET)
        difficulty_on: datetime.date | Unset
        if isinstance(_difficulty_on, Unset):
            difficulty_on = UNSET
        else:
            difficulty_on = datetime.date.fromisoformat(_difficulty_on)

        became_harder = d.pop("became_harder", UNSET)

        _difficulty_tried_on = d.pop("difficulty_tried_on", UNSET)
        difficulty_tried_on: datetime.date | Unset
        if isinstance(_difficulty_tried_on, Unset):
            difficulty_tried_on = UNSET
        else:
            difficulty_tried_on = datetime.date.fromisoformat(_difficulty_tried_on)

        seo_client_keyword = cls(
            phrase=phrase,
            target_page=target_page,
            location=location,
            language=language,
            difficulty=difficulty,
            difficulty_type=difficulty_type,
            difficulty_on=difficulty_on,
            became_harder=became_harder,
            difficulty_tried_on=difficulty_tried_on,
        )

        seo_client_keyword.additional_properties = d
        return seo_client_keyword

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
