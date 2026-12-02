from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.aged_domain_facet_count import AgedDomainFacetCount
    from ..models.aged_domain_public_page_facets_age_mins_item import AgedDomainPublicPageFacetsAgeMinsItem
    from ..models.aged_domain_public_page_facets_dr_bands_item import AgedDomainPublicPageFacetsDrBandsItem
    from ..models.aged_domain_public_page_facets_rd_mins_item import AgedDomainPublicPageFacetsRdMinsItem
    from ..models.aged_domain_public_page_facets_tf_mins_item import AgedDomainPublicPageFacetsTfMinsItem


T = TypeVar("T", bound="AgedDomainPublicPageFacets")


@_attrs_define
class AgedDomainPublicPageFacets:
    """
    Attributes:
        total (int): Aged domains on sale now (unfiltered).
        categories (list[AgedDomainFacetCount]): The sixty most stocked categories, most first; `category_count` says
            how many exist.
        category_count (int):
        tlds (list[AgedDomainFacetCount]): The forty most stocked TLDs, most first.
        tld_count (int):
        languages (list[AgedDomainFacetCount]):
        dr_bands (list[AgedDomainPublicPageFacetsDrBandsItem]):
        tf_mins (list[AgedDomainPublicPageFacetsTfMinsItem]):
        rd_mins (list[AgedDomainPublicPageFacetsRdMinsItem]):
        age_mins (list[AgedDomainPublicPageFacetsAgeMinsItem]): Domains at least `years` old (a `max_added_year`
            filter); empty when no row carries a year.
    """

    total: int
    categories: list[AgedDomainFacetCount]
    category_count: int
    tlds: list[AgedDomainFacetCount]
    tld_count: int
    languages: list[AgedDomainFacetCount]
    dr_bands: list[AgedDomainPublicPageFacetsDrBandsItem]
    tf_mins: list[AgedDomainPublicPageFacetsTfMinsItem]
    rd_mins: list[AgedDomainPublicPageFacetsRdMinsItem]
    age_mins: list[AgedDomainPublicPageFacetsAgeMinsItem]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        total = self.total

        categories = []
        for categories_item_data in self.categories:
            categories_item = categories_item_data.to_dict()
            categories.append(categories_item)

        category_count = self.category_count

        tlds = []
        for tlds_item_data in self.tlds:
            tlds_item = tlds_item_data.to_dict()
            tlds.append(tlds_item)

        tld_count = self.tld_count

        languages = []
        for languages_item_data in self.languages:
            languages_item = languages_item_data.to_dict()
            languages.append(languages_item)

        dr_bands = []
        for dr_bands_item_data in self.dr_bands:
            dr_bands_item = dr_bands_item_data.to_dict()
            dr_bands.append(dr_bands_item)

        tf_mins = []
        for tf_mins_item_data in self.tf_mins:
            tf_mins_item = tf_mins_item_data.to_dict()
            tf_mins.append(tf_mins_item)

        rd_mins = []
        for rd_mins_item_data in self.rd_mins:
            rd_mins_item = rd_mins_item_data.to_dict()
            rd_mins.append(rd_mins_item)

        age_mins = []
        for age_mins_item_data in self.age_mins:
            age_mins_item = age_mins_item_data.to_dict()
            age_mins.append(age_mins_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "total": total,
                "categories": categories,
                "category_count": category_count,
                "tlds": tlds,
                "tld_count": tld_count,
                "languages": languages,
                "dr_bands": dr_bands,
                "tf_mins": tf_mins,
                "rd_mins": rd_mins,
                "age_mins": age_mins,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.aged_domain_facet_count import AgedDomainFacetCount  # noqa: PLC0415
        from ..models.aged_domain_public_page_facets_age_mins_item import AgedDomainPublicPageFacetsAgeMinsItem  # noqa: PLC0415
        from ..models.aged_domain_public_page_facets_dr_bands_item import AgedDomainPublicPageFacetsDrBandsItem  # noqa: PLC0415
        from ..models.aged_domain_public_page_facets_rd_mins_item import AgedDomainPublicPageFacetsRdMinsItem  # noqa: PLC0415
        from ..models.aged_domain_public_page_facets_tf_mins_item import AgedDomainPublicPageFacetsTfMinsItem  # noqa: PLC0415

        d = dict(src_dict)
        total = d.pop("total")

        categories = []
        _categories = d.pop("categories")
        for categories_item_data in _categories:
            categories_item = AgedDomainFacetCount.from_dict(categories_item_data)

            categories.append(categories_item)

        category_count = d.pop("category_count")

        tlds = []
        _tlds = d.pop("tlds")
        for tlds_item_data in _tlds:
            tlds_item = AgedDomainFacetCount.from_dict(tlds_item_data)

            tlds.append(tlds_item)

        tld_count = d.pop("tld_count")

        languages = []
        _languages = d.pop("languages")
        for languages_item_data in _languages:
            languages_item = AgedDomainFacetCount.from_dict(languages_item_data)

            languages.append(languages_item)

        dr_bands = []
        _dr_bands = d.pop("dr_bands")
        for dr_bands_item_data in _dr_bands:
            dr_bands_item = AgedDomainPublicPageFacetsDrBandsItem.from_dict(dr_bands_item_data)

            dr_bands.append(dr_bands_item)

        tf_mins = []
        _tf_mins = d.pop("tf_mins")
        for tf_mins_item_data in _tf_mins:
            tf_mins_item = AgedDomainPublicPageFacetsTfMinsItem.from_dict(tf_mins_item_data)

            tf_mins.append(tf_mins_item)

        rd_mins = []
        _rd_mins = d.pop("rd_mins")
        for rd_mins_item_data in _rd_mins:
            rd_mins_item = AgedDomainPublicPageFacetsRdMinsItem.from_dict(rd_mins_item_data)

            rd_mins.append(rd_mins_item)

        age_mins = []
        _age_mins = d.pop("age_mins")
        for age_mins_item_data in _age_mins:
            age_mins_item = AgedDomainPublicPageFacetsAgeMinsItem.from_dict(age_mins_item_data)

            age_mins.append(age_mins_item)

        aged_domain_public_page_facets = cls(
            total=total,
            categories=categories,
            category_count=category_count,
            tlds=tlds,
            tld_count=tld_count,
            languages=languages,
            dr_bands=dr_bands,
            tf_mins=tf_mins,
            rd_mins=rd_mins,
            age_mins=age_mins,
        )

        aged_domain_public_page_facets.additional_properties = d
        return aged_domain_public_page_facets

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
