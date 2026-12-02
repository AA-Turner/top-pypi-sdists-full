from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.keyword_check_refused_type_1 import KeywordCheckRefusedType1
from ..models.keyword_check_refused_type_2_type_1 import KeywordCheckRefusedType2Type1
from ..models.keyword_check_refused_type_3_type_1 import KeywordCheckRefusedType3Type1

if TYPE_CHECKING:
    from ..models.keyword_check_keywords_item import KeywordCheckKeywordsItem
    from ..models.keyword_check_package_type_1 import KeywordCheckPackageType1


T = TypeVar("T", bound="KeywordCheck")


@_attrs_define
class KeywordCheck:
    """
    Attributes:
        country (str):
        keywords (list[KeywordCheckKeywordsItem]):
        package (KeywordCheckPackageType1 | None): The cheapest package the measured keywords fit, or null.
        over_largest (bool): True when the mix is larger than the largest package.
        partial (bool): True when at least one keyword was not measured.
        refused (KeywordCheckRefusedType1 | KeywordCheckRefusedType2Type1 | KeywordCheckRefusedType3Type1 | None):
    """

    country: str
    keywords: list[KeywordCheckKeywordsItem]
    package: KeywordCheckPackageType1 | None
    over_largest: bool
    partial: bool
    refused: KeywordCheckRefusedType1 | KeywordCheckRefusedType2Type1 | KeywordCheckRefusedType3Type1 | None
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.keyword_check_package_type_1 import KeywordCheckPackageType1  # noqa: PLC0415

        country = self.country

        keywords = []
        for keywords_item_data in self.keywords:
            keywords_item = keywords_item_data.to_dict()
            keywords.append(keywords_item)

        package: dict[str, Any] | None
        if isinstance(self.package, KeywordCheckPackageType1):
            package = self.package.to_dict()
        else:
            package = self.package

        over_largest = self.over_largest

        partial = self.partial

        refused: None | str
        if isinstance(self.refused, KeywordCheckRefusedType1):
            refused = self.refused.value
        elif isinstance(self.refused, KeywordCheckRefusedType2Type1):
            refused = self.refused.value
        elif isinstance(self.refused, KeywordCheckRefusedType3Type1):
            refused = self.refused.value
        else:
            refused = self.refused

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "country": country,
                "keywords": keywords,
                "package": package,
                "over_largest": over_largest,
                "partial": partial,
                "refused": refused,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.keyword_check_keywords_item import KeywordCheckKeywordsItem  # noqa: PLC0415
        from ..models.keyword_check_package_type_1 import KeywordCheckPackageType1  # noqa: PLC0415

        d = dict(src_dict)
        country = d.pop("country")

        keywords = []
        _keywords = d.pop("keywords")
        for keywords_item_data in _keywords:
            keywords_item = KeywordCheckKeywordsItem.from_dict(keywords_item_data)

            keywords.append(keywords_item)

        def _parse_package(data: object) -> KeywordCheckPackageType1 | None:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                package_type_1 = KeywordCheckPackageType1.from_dict(data)

                return package_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(KeywordCheckPackageType1 | None, data)

        package = _parse_package(d.pop("package"))

        over_largest = d.pop("over_largest")

        partial = d.pop("partial")

        def _parse_refused(
            data: object,
        ) -> KeywordCheckRefusedType1 | KeywordCheckRefusedType2Type1 | KeywordCheckRefusedType3Type1 | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                refused_type_1 = KeywordCheckRefusedType1(data)

                return refused_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            try:
                if not isinstance(data, str):
                    raise TypeError()
                refused_type_2_type_1 = KeywordCheckRefusedType2Type1(data)

                return refused_type_2_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            try:
                if not isinstance(data, str):
                    raise TypeError()
                refused_type_3_type_1 = KeywordCheckRefusedType3Type1(data)

                return refused_type_3_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(
                KeywordCheckRefusedType1 | KeywordCheckRefusedType2Type1 | KeywordCheckRefusedType3Type1 | None, data
            )

        refused = _parse_refused(d.pop("refused"))

        keyword_check = cls(
            country=country,
            keywords=keywords,
            package=package,
            over_largest=over_largest,
            partial=partial,
            refused=refused,
        )

        keyword_check.additional_properties = d
        return keyword_check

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
