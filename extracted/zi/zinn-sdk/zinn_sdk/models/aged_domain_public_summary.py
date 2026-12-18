from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.aged_domain_public_summary_currency import AgedDomainPublicSummaryCurrency

if TYPE_CHECKING:
    from ..models.aged_domain_facet_count import AgedDomainFacetCount
    from ..models.aged_domain_public_summary_dr_bands_item import AgedDomainPublicSummaryDrBandsItem
    from ..models.aged_domain_public_summary_sample_item import AgedDomainPublicSummarySampleItem


T = TypeVar("T", bound="AgedDomainPublicSummary")


@_attrs_define
class AgedDomainPublicSummary:
    """
    Attributes:
        total (int): Aged domains on sale now.
        as_of (datetime.datetime | None): When the stock on sale was last confirmed against the source (hourly — a
            complete pass or an unchanged 304).
        currency (AgedDomainPublicSummaryCurrency):
        price_from_minor (int | None): The lowest list price on sale, USD minor units.
        priced_under_100 (int): Domains on sale at or under USD 100.00.
        with_wiki (int):
        indexed (int):
        dr_bands (list[AgedDomainPublicSummaryDrBandsItem]):
        tlds (list[AgedDomainFacetCount]):
        languages (list[AgedDomainFacetCount]):
        category_count (int): Distinct categories (niches) across the domains on sale.
        tld_count (int): Distinct TLDs on sale.
        language_count (int): Distinct languages on sale.
        categories (list[AgedDomainFacetCount]): The twelve categories with the most domains on sale, most first.
        sample (list[AgedDomainPublicSummarySampleItem]):
    """

    total: int
    as_of: datetime.datetime | None
    currency: AgedDomainPublicSummaryCurrency
    price_from_minor: int | None
    priced_under_100: int
    with_wiki: int
    indexed: int
    dr_bands: list[AgedDomainPublicSummaryDrBandsItem]
    tlds: list[AgedDomainFacetCount]
    languages: list[AgedDomainFacetCount]
    category_count: int
    tld_count: int
    language_count: int
    categories: list[AgedDomainFacetCount]
    sample: list[AgedDomainPublicSummarySampleItem]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        total = self.total

        as_of: None | str
        if isinstance(self.as_of, datetime.datetime):
            as_of = self.as_of.isoformat()
        else:
            as_of = self.as_of

        currency = self.currency.value

        price_from_minor: int | None
        price_from_minor = self.price_from_minor

        priced_under_100 = self.priced_under_100

        with_wiki = self.with_wiki

        indexed = self.indexed

        dr_bands = []
        for dr_bands_item_data in self.dr_bands:
            dr_bands_item = dr_bands_item_data.to_dict()
            dr_bands.append(dr_bands_item)

        tlds = []
        for tlds_item_data in self.tlds:
            tlds_item = tlds_item_data.to_dict()
            tlds.append(tlds_item)

        languages = []
        for languages_item_data in self.languages:
            languages_item = languages_item_data.to_dict()
            languages.append(languages_item)

        category_count = self.category_count

        tld_count = self.tld_count

        language_count = self.language_count

        categories = []
        for categories_item_data in self.categories:
            categories_item = categories_item_data.to_dict()
            categories.append(categories_item)

        sample = []
        for sample_item_data in self.sample:
            sample_item = sample_item_data.to_dict()
            sample.append(sample_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "total": total,
                "as_of": as_of,
                "currency": currency,
                "price_from_minor": price_from_minor,
                "priced_under_100": priced_under_100,
                "with_wiki": with_wiki,
                "indexed": indexed,
                "dr_bands": dr_bands,
                "tlds": tlds,
                "languages": languages,
                "category_count": category_count,
                "tld_count": tld_count,
                "language_count": language_count,
                "categories": categories,
                "sample": sample,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.aged_domain_facet_count import AgedDomainFacetCount  # noqa: PLC0415
        from ..models.aged_domain_public_summary_dr_bands_item import AgedDomainPublicSummaryDrBandsItem  # noqa: PLC0415
        from ..models.aged_domain_public_summary_sample_item import AgedDomainPublicSummarySampleItem  # noqa: PLC0415

        d = dict(src_dict)
        total = d.pop("total")

        def _parse_as_of(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                as_of_type_0 = datetime.datetime.fromisoformat(data)

                return as_of_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        as_of = _parse_as_of(d.pop("as_of"))

        currency = AgedDomainPublicSummaryCurrency(d.pop("currency"))

        def _parse_price_from_minor(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        price_from_minor = _parse_price_from_minor(d.pop("price_from_minor"))

        priced_under_100 = d.pop("priced_under_100")

        with_wiki = d.pop("with_wiki")

        indexed = d.pop("indexed")

        dr_bands = []
        _dr_bands = d.pop("dr_bands")
        for dr_bands_item_data in _dr_bands:
            dr_bands_item = AgedDomainPublicSummaryDrBandsItem.from_dict(dr_bands_item_data)

            dr_bands.append(dr_bands_item)

        tlds = []
        _tlds = d.pop("tlds")
        for tlds_item_data in _tlds:
            tlds_item = AgedDomainFacetCount.from_dict(tlds_item_data)

            tlds.append(tlds_item)

        languages = []
        _languages = d.pop("languages")
        for languages_item_data in _languages:
            languages_item = AgedDomainFacetCount.from_dict(languages_item_data)

            languages.append(languages_item)

        category_count = d.pop("category_count")

        tld_count = d.pop("tld_count")

        language_count = d.pop("language_count")

        categories = []
        _categories = d.pop("categories")
        for categories_item_data in _categories:
            categories_item = AgedDomainFacetCount.from_dict(categories_item_data)

            categories.append(categories_item)

        sample = []
        _sample = d.pop("sample")
        for sample_item_data in _sample:
            sample_item = AgedDomainPublicSummarySampleItem.from_dict(sample_item_data)

            sample.append(sample_item)

        aged_domain_public_summary = cls(
            total=total,
            as_of=as_of,
            currency=currency,
            price_from_minor=price_from_minor,
            priced_under_100=priced_under_100,
            with_wiki=with_wiki,
            indexed=indexed,
            dr_bands=dr_bands,
            tlds=tlds,
            languages=languages,
            category_count=category_count,
            tld_count=tld_count,
            language_count=language_count,
            categories=categories,
            sample=sample,
        )

        aged_domain_public_summary.additional_properties = d
        return aged_domain_public_summary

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
