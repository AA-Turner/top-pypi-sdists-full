from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.leads_facet_value import LeadsFacetValue
    from ..models.leads_facets_flags import LeadsFacetsFlags


T = TypeVar("T", bound="LeadsFacets")


@_attrs_define
class LeadsFacets:
    """Live counts per filter value. Each list is counted with every OTHER filter applied and its own left out; `flags`
    counts the leads each on/off filter would keep.

        Attributes:
            count (int):
            countries (list[LeadsFacetValue]):
            niches (list[LeadsFacetValue]):
            technologies (list[LeadsFacetValue]):
            size_bands (list[LeadsFacetValue]):
            company_types (list[LeadsFacetValue]):
            grades (list[LeadsFacetValue]):
            audiences (list[LeadsFacetValue]):
            flags (LeadsFacetsFlags):
    """

    count: int
    countries: list[LeadsFacetValue]
    niches: list[LeadsFacetValue]
    technologies: list[LeadsFacetValue]
    size_bands: list[LeadsFacetValue]
    company_types: list[LeadsFacetValue]
    grades: list[LeadsFacetValue]
    audiences: list[LeadsFacetValue]
    flags: LeadsFacetsFlags
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        count = self.count

        countries = []
        for countries_item_data in self.countries:
            countries_item = countries_item_data.to_dict()
            countries.append(countries_item)

        niches = []
        for niches_item_data in self.niches:
            niches_item = niches_item_data.to_dict()
            niches.append(niches_item)

        technologies = []
        for technologies_item_data in self.technologies:
            technologies_item = technologies_item_data.to_dict()
            technologies.append(technologies_item)

        size_bands = []
        for size_bands_item_data in self.size_bands:
            size_bands_item = size_bands_item_data.to_dict()
            size_bands.append(size_bands_item)

        company_types = []
        for company_types_item_data in self.company_types:
            company_types_item = company_types_item_data.to_dict()
            company_types.append(company_types_item)

        grades = []
        for grades_item_data in self.grades:
            grades_item = grades_item_data.to_dict()
            grades.append(grades_item)

        audiences = []
        for audiences_item_data in self.audiences:
            audiences_item = audiences_item_data.to_dict()
            audiences.append(audiences_item)

        flags = self.flags.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "count": count,
                "countries": countries,
                "niches": niches,
                "technologies": technologies,
                "size_bands": size_bands,
                "company_types": company_types,
                "grades": grades,
                "audiences": audiences,
                "flags": flags,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.leads_facet_value import LeadsFacetValue  # noqa: PLC0415
        from ..models.leads_facets_flags import LeadsFacetsFlags  # noqa: PLC0415

        d = dict(src_dict)
        count = d.pop("count")

        countries = []
        _countries = d.pop("countries")
        for countries_item_data in _countries:
            countries_item = LeadsFacetValue.from_dict(countries_item_data)

            countries.append(countries_item)

        niches = []
        _niches = d.pop("niches")
        for niches_item_data in _niches:
            niches_item = LeadsFacetValue.from_dict(niches_item_data)

            niches.append(niches_item)

        technologies = []
        _technologies = d.pop("technologies")
        for technologies_item_data in _technologies:
            technologies_item = LeadsFacetValue.from_dict(technologies_item_data)

            technologies.append(technologies_item)

        size_bands = []
        _size_bands = d.pop("size_bands")
        for size_bands_item_data in _size_bands:
            size_bands_item = LeadsFacetValue.from_dict(size_bands_item_data)

            size_bands.append(size_bands_item)

        company_types = []
        _company_types = d.pop("company_types")
        for company_types_item_data in _company_types:
            company_types_item = LeadsFacetValue.from_dict(company_types_item_data)

            company_types.append(company_types_item)

        grades = []
        _grades = d.pop("grades")
        for grades_item_data in _grades:
            grades_item = LeadsFacetValue.from_dict(grades_item_data)

            grades.append(grades_item)

        audiences = []
        _audiences = d.pop("audiences")
        for audiences_item_data in _audiences:
            audiences_item = LeadsFacetValue.from_dict(audiences_item_data)

            audiences.append(audiences_item)

        flags = LeadsFacetsFlags.from_dict(d.pop("flags"))

        leads_facets = cls(
            count=count,
            countries=countries,
            niches=niches,
            technologies=technologies,
            size_bands=size_bands,
            company_types=company_types,
            grades=grades,
            audiences=audiences,
            flags=flags,
        )

        leads_facets.additional_properties = d
        return leads_facets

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
