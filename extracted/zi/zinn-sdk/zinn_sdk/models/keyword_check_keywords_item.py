from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.keyword_check_keywords_item_type_type_1 import KeywordCheckKeywordsItemTypeType1
from ..models.keyword_check_keywords_item_type_type_2_type_1 import KeywordCheckKeywordsItemTypeType2Type1
from ..models.keyword_check_keywords_item_type_type_3_type_1 import KeywordCheckKeywordsItemTypeType3Type1

T = TypeVar("T", bound="KeywordCheckKeywordsItem")


@_attrs_define
class KeywordCheckKeywordsItem:
    """
    Attributes:
        keyword (str):
        score (int | None): The 0-100 difficulty, or null when it was not measured.
        type_ (KeywordCheckKeywordsItemTypeType1 | KeywordCheckKeywordsItemTypeType2Type1 |
            KeywordCheckKeywordsItemTypeType3Type1 | None):
    """

    keyword: str
    score: int | None
    type_: (
        KeywordCheckKeywordsItemTypeType1
        | KeywordCheckKeywordsItemTypeType2Type1
        | KeywordCheckKeywordsItemTypeType3Type1
        | None
    )
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        keyword = self.keyword

        score: int | None
        score = self.score

        type_: None | str
        if isinstance(self.type_, KeywordCheckKeywordsItemTypeType1):
            type_ = self.type_.value
        elif isinstance(self.type_, KeywordCheckKeywordsItemTypeType2Type1):
            type_ = self.type_.value
        elif isinstance(self.type_, KeywordCheckKeywordsItemTypeType3Type1):
            type_ = self.type_.value
        else:
            type_ = self.type_

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "keyword": keyword,
                "score": score,
                "type": type_,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        keyword = d.pop("keyword")

        def _parse_score(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        score = _parse_score(d.pop("score"))

        def _parse_type_(
            data: object,
        ) -> (
            KeywordCheckKeywordsItemTypeType1
            | KeywordCheckKeywordsItemTypeType2Type1
            | KeywordCheckKeywordsItemTypeType3Type1
            | None
        ):
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                type_type_1 = KeywordCheckKeywordsItemTypeType1(data)

                return type_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            try:
                if not isinstance(data, str):
                    raise TypeError()
                type_type_2_type_1 = KeywordCheckKeywordsItemTypeType2Type1(data)

                return type_type_2_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            try:
                if not isinstance(data, str):
                    raise TypeError()
                type_type_3_type_1 = KeywordCheckKeywordsItemTypeType3Type1(data)

                return type_type_3_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(
                KeywordCheckKeywordsItemTypeType1
                | KeywordCheckKeywordsItemTypeType2Type1
                | KeywordCheckKeywordsItemTypeType3Type1
                | None,
                data,
            )

        type_ = _parse_type_(d.pop("type"))

        keyword_check_keywords_item = cls(
            keyword=keyword,
            score=score,
            type_=type_,
        )

        keyword_check_keywords_item.additional_properties = d
        return keyword_check_keywords_item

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
