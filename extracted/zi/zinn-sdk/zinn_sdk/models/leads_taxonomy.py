from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="LeadsTaxonomy")


@_attrs_define
class LeadsTaxonomy:
    """
    Attributes:
        countries (list[str]):
        niches (list[str]):
        technologies (list[str]):
        size_bands (list[str]):
        company_types (list[str]):
        audiences (list[str]):
        grades (list[str]):
        sorts (list[str]):
        page_sizes (list[int]):
        max_quantity (int):
    """

    countries: list[str]
    niches: list[str]
    technologies: list[str]
    size_bands: list[str]
    company_types: list[str]
    audiences: list[str]
    grades: list[str]
    sorts: list[str]
    page_sizes: list[int]
    max_quantity: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        countries = self.countries

        niches = self.niches

        technologies = self.technologies

        size_bands = self.size_bands

        company_types = self.company_types

        audiences = self.audiences

        grades = self.grades

        sorts = self.sorts

        page_sizes = self.page_sizes

        max_quantity = self.max_quantity

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "countries": countries,
                "niches": niches,
                "technologies": technologies,
                "size_bands": size_bands,
                "company_types": company_types,
                "audiences": audiences,
                "grades": grades,
                "sorts": sorts,
                "page_sizes": page_sizes,
                "max_quantity": max_quantity,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        countries = cast(list[str], d.pop("countries"))

        niches = cast(list[str], d.pop("niches"))

        technologies = cast(list[str], d.pop("technologies"))

        size_bands = cast(list[str], d.pop("size_bands"))

        company_types = cast(list[str], d.pop("company_types"))

        audiences = cast(list[str], d.pop("audiences"))

        grades = cast(list[str], d.pop("grades"))

        sorts = cast(list[str], d.pop("sorts"))

        page_sizes = cast(list[int], d.pop("page_sizes"))

        max_quantity = d.pop("max_quantity")

        leads_taxonomy = cls(
            countries=countries,
            niches=niches,
            technologies=technologies,
            size_bands=size_bands,
            company_types=company_types,
            audiences=audiences,
            grades=grades,
            sorts=sorts,
            page_sizes=page_sizes,
            max_quantity=max_quantity,
        )

        leads_taxonomy.additional_properties = d
        return leads_taxonomy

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
