from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.leads_filters_audiences_item import LeadsFiltersAudiencesItem
from ..models.leads_filters_fresh_days import LeadsFiltersFreshDays
from ..models.leads_filters_grades_item import LeadsFiltersGradesItem
from ..models.leads_filters_sources_item import LeadsFiltersSourcesItem
from ..types import UNSET, Unset

T = TypeVar("T", bound="LeadsFilters")


@_attrs_define
class LeadsFilters:
    """Every list is optional; an empty filter matches every sellable lead.

    Attributes:
        countries (list[str] | Unset):
        niches (list[str] | Unset):
        technologies (list[str] | Unset):
        size_bands (list[str] | Unset):
        role_only (bool | Unset):
        audiences (list[LeadsFiltersAudiencesItem] | Unset): Who the lead is (any of): `business` (stores, vendors,
            crawls), `customer` (a Zinn Digital® customer), `member` / `seller` / `buyer` (a Zinn Hub® account),
            `freelancer`, `recruiter` (a hiring contact from a public job advert, Zinn Hub® jobs import).
        grades (list[LeadsFiltersGradesItem] | Unset):
        company_types (list[str] | Unset):
        verified_only (bool | Unset): Only accounts Zinn Hub® has verified.
        has_name (bool | Unset): Only leads with a person's name.
        has_title (bool | Unset): Only leads with a job title.
        title (str | Unset): Job title contains (case-insensitive).
        company (str | Unset): Company name or domain contains.
        sources (list[LeadsFiltersSourcesItem] | Unset): Where the lead was found (any of): `new_stores` (newly launched
            shops), `makers` (app, plugin and package authors), `launches` (product launch boards), `registers` (public
            company registers), `directories`, `web_search`, `site_footers` (contact details published on a business's own
            site), `jobs` (public job adverts), `data_partners`.
        fresh_days (LeadsFiltersFreshDays | Unset): Only leads first found within this many days.
        lead_ids (list[UUID] | Unset): Only these rows (the `id` of result rows the buyer ticked). With other filters, a
            row must also match them. On a purchase, `quantity` is the number of ticked rows.
    """

    countries: list[str] | Unset = UNSET
    niches: list[str] | Unset = UNSET
    technologies: list[str] | Unset = UNSET
    size_bands: list[str] | Unset = UNSET
    role_only: bool | Unset = UNSET
    audiences: list[LeadsFiltersAudiencesItem] | Unset = UNSET
    grades: list[LeadsFiltersGradesItem] | Unset = UNSET
    company_types: list[str] | Unset = UNSET
    verified_only: bool | Unset = UNSET
    has_name: bool | Unset = UNSET
    has_title: bool | Unset = UNSET
    title: str | Unset = UNSET
    company: str | Unset = UNSET
    sources: list[LeadsFiltersSourcesItem] | Unset = UNSET
    fresh_days: LeadsFiltersFreshDays | Unset = UNSET
    lead_ids: list[UUID] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        countries: list[str] | Unset = UNSET
        if not isinstance(self.countries, Unset):
            countries = self.countries

        niches: list[str] | Unset = UNSET
        if not isinstance(self.niches, Unset):
            niches = self.niches

        technologies: list[str] | Unset = UNSET
        if not isinstance(self.technologies, Unset):
            technologies = self.technologies

        size_bands: list[str] | Unset = UNSET
        if not isinstance(self.size_bands, Unset):
            size_bands = self.size_bands

        role_only = self.role_only

        audiences: list[str] | Unset = UNSET
        if not isinstance(self.audiences, Unset):
            audiences = []
            for audiences_item_data in self.audiences:
                audiences_item = audiences_item_data.value
                audiences.append(audiences_item)

        grades: list[str] | Unset = UNSET
        if not isinstance(self.grades, Unset):
            grades = []
            for grades_item_data in self.grades:
                grades_item = grades_item_data.value
                grades.append(grades_item)

        company_types: list[str] | Unset = UNSET
        if not isinstance(self.company_types, Unset):
            company_types = self.company_types

        verified_only = self.verified_only

        has_name = self.has_name

        has_title = self.has_title

        title = self.title

        company = self.company

        sources: list[str] | Unset = UNSET
        if not isinstance(self.sources, Unset):
            sources = []
            for sources_item_data in self.sources:
                sources_item = sources_item_data.value
                sources.append(sources_item)

        fresh_days: int | Unset = UNSET
        if not isinstance(self.fresh_days, Unset):
            fresh_days = self.fresh_days.value

        lead_ids: list[str] | Unset = UNSET
        if not isinstance(self.lead_ids, Unset):
            lead_ids = []
            for lead_ids_item_data in self.lead_ids:
                lead_ids_item = str(lead_ids_item_data)
                lead_ids.append(lead_ids_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if countries is not UNSET:
            field_dict["countries"] = countries
        if niches is not UNSET:
            field_dict["niches"] = niches
        if technologies is not UNSET:
            field_dict["technologies"] = technologies
        if size_bands is not UNSET:
            field_dict["size_bands"] = size_bands
        if role_only is not UNSET:
            field_dict["role_only"] = role_only
        if audiences is not UNSET:
            field_dict["audiences"] = audiences
        if grades is not UNSET:
            field_dict["grades"] = grades
        if company_types is not UNSET:
            field_dict["company_types"] = company_types
        if verified_only is not UNSET:
            field_dict["verified_only"] = verified_only
        if has_name is not UNSET:
            field_dict["has_name"] = has_name
        if has_title is not UNSET:
            field_dict["has_title"] = has_title
        if title is not UNSET:
            field_dict["title"] = title
        if company is not UNSET:
            field_dict["company"] = company
        if sources is not UNSET:
            field_dict["sources"] = sources
        if fresh_days is not UNSET:
            field_dict["fresh_days"] = fresh_days
        if lead_ids is not UNSET:
            field_dict["lead_ids"] = lead_ids

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        countries = cast(list[str], d.pop("countries", UNSET))

        niches = cast(list[str], d.pop("niches", UNSET))

        technologies = cast(list[str], d.pop("technologies", UNSET))

        size_bands = cast(list[str], d.pop("size_bands", UNSET))

        role_only = d.pop("role_only", UNSET)

        _audiences = d.pop("audiences", UNSET)
        audiences: list[LeadsFiltersAudiencesItem] | Unset = UNSET
        if _audiences is not UNSET:
            audiences = []
            for audiences_item_data in _audiences:
                audiences_item = LeadsFiltersAudiencesItem(audiences_item_data)

                audiences.append(audiences_item)

        _grades = d.pop("grades", UNSET)
        grades: list[LeadsFiltersGradesItem] | Unset = UNSET
        if _grades is not UNSET:
            grades = []
            for grades_item_data in _grades:
                grades_item = LeadsFiltersGradesItem(grades_item_data)

                grades.append(grades_item)

        company_types = cast(list[str], d.pop("company_types", UNSET))

        verified_only = d.pop("verified_only", UNSET)

        has_name = d.pop("has_name", UNSET)

        has_title = d.pop("has_title", UNSET)

        title = d.pop("title", UNSET)

        company = d.pop("company", UNSET)

        _sources = d.pop("sources", UNSET)
        sources: list[LeadsFiltersSourcesItem] | Unset = UNSET
        if _sources is not UNSET:
            sources = []
            for sources_item_data in _sources:
                sources_item = LeadsFiltersSourcesItem(sources_item_data)

                sources.append(sources_item)

        _fresh_days = d.pop("fresh_days", UNSET)
        fresh_days: LeadsFiltersFreshDays | Unset
        if isinstance(_fresh_days, Unset):
            fresh_days = UNSET
        else:
            fresh_days = LeadsFiltersFreshDays(_fresh_days)

        _lead_ids = d.pop("lead_ids", UNSET)
        lead_ids: list[UUID] | Unset = UNSET
        if _lead_ids is not UNSET:
            lead_ids = []
            for lead_ids_item_data in _lead_ids:
                lead_ids_item = UUID(lead_ids_item_data)

                lead_ids.append(lead_ids_item)

        leads_filters = cls(
            countries=countries,
            niches=niches,
            technologies=technologies,
            size_bands=size_bands,
            role_only=role_only,
            audiences=audiences,
            grades=grades,
            company_types=company_types,
            verified_only=verified_only,
            has_name=has_name,
            has_title=has_title,
            title=title,
            company=company,
            sources=sources,
            fresh_days=fresh_days,
            lead_ids=lead_ids,
        )

        leads_filters.additional_properties = d
        return leads_filters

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
