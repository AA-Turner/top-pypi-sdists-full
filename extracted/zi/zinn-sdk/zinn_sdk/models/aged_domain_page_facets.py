from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.aged_domain_facet_count import AgedDomainFacetCount


T = TypeVar("T", bound="AgedDomainPageFacets")


@_attrs_define
class AgedDomainPageFacets:
    """EVERY TLD, language and category on sale, each with the number of domains carrying it, sorted A-Z (case-folded).
    Never truncated (s1014: a 400-value cap cut the 2,281 live categories at "Ch"). Cached 15 minutes.

        Attributes:
            tlds (list[AgedDomainFacetCount] | Unset):
            languages (list[AgedDomainFacetCount] | Unset):
            categories (list[AgedDomainFacetCount] | Unset):
            has_added_year (bool | Unset): Whether any domain on sale has a registration year; the app offers the year
                filter and column only when one does.
    """

    tlds: list[AgedDomainFacetCount] | Unset = UNSET
    languages: list[AgedDomainFacetCount] | Unset = UNSET
    categories: list[AgedDomainFacetCount] | Unset = UNSET
    has_added_year: bool | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        tlds: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.tlds, Unset):
            tlds = []
            for tlds_item_data in self.tlds:
                tlds_item = tlds_item_data.to_dict()
                tlds.append(tlds_item)

        languages: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.languages, Unset):
            languages = []
            for languages_item_data in self.languages:
                languages_item = languages_item_data.to_dict()
                languages.append(languages_item)

        categories: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.categories, Unset):
            categories = []
            for categories_item_data in self.categories:
                categories_item = categories_item_data.to_dict()
                categories.append(categories_item)

        has_added_year = self.has_added_year

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if tlds is not UNSET:
            field_dict["tlds"] = tlds
        if languages is not UNSET:
            field_dict["languages"] = languages
        if categories is not UNSET:
            field_dict["categories"] = categories
        if has_added_year is not UNSET:
            field_dict["has_added_year"] = has_added_year

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.aged_domain_facet_count import AgedDomainFacetCount  # noqa: PLC0415

        d = dict(src_dict)
        _tlds = d.pop("tlds", UNSET)
        tlds: list[AgedDomainFacetCount] | Unset = UNSET
        if _tlds is not UNSET:
            tlds = []
            for tlds_item_data in _tlds:
                tlds_item = AgedDomainFacetCount.from_dict(tlds_item_data)

                tlds.append(tlds_item)

        _languages = d.pop("languages", UNSET)
        languages: list[AgedDomainFacetCount] | Unset = UNSET
        if _languages is not UNSET:
            languages = []
            for languages_item_data in _languages:
                languages_item = AgedDomainFacetCount.from_dict(languages_item_data)

                languages.append(languages_item)

        _categories = d.pop("categories", UNSET)
        categories: list[AgedDomainFacetCount] | Unset = UNSET
        if _categories is not UNSET:
            categories = []
            for categories_item_data in _categories:
                categories_item = AgedDomainFacetCount.from_dict(categories_item_data)

                categories.append(categories_item)

        has_added_year = d.pop("has_added_year", UNSET)

        aged_domain_page_facets = cls(
            tlds=tlds,
            languages=languages,
            categories=categories,
            has_added_year=has_added_year,
        )

        aged_domain_page_facets.additional_properties = d
        return aged_domain_page_facets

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
