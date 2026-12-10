from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="GetLeadStoreShareFeedResponse200RecordsItem")


@_attrs_define
class GetLeadStoreShareFeedResponse200RecordsItem:
    """
    Attributes:
        id (str | Unset):
        address (str | Unset):
        address_sha256 (str | Unset):
        website (str | Unset):
        name (str | Unset):
        person_name (str | Unset):
        title (str | Unset):
        country (str | Unset):
        language (str | Unset):
        incorporated_on (str | Unset): Companies House incorporation date (YYYY-MM-DD), empty when unknown
        company_type (str | Unset):
        size_band (str | Unset):
        legal_form (str | Unset):
        niches (list[str] | Unset):
        technologies (list[str] | Unset):
        tags (list[str] | Unset):
        source (str | Unset):
        sources (list[str] | Unset):
        source_url (str | Unset):
        acquired_at (str | Unset):
        changed_at (str | Unset):
        grade (str | Unset):
        not_before (str | Unset):
    """

    id: str | Unset = UNSET
    address: str | Unset = UNSET
    address_sha256: str | Unset = UNSET
    website: str | Unset = UNSET
    name: str | Unset = UNSET
    person_name: str | Unset = UNSET
    title: str | Unset = UNSET
    country: str | Unset = UNSET
    language: str | Unset = UNSET
    incorporated_on: str | Unset = UNSET
    company_type: str | Unset = UNSET
    size_band: str | Unset = UNSET
    legal_form: str | Unset = UNSET
    niches: list[str] | Unset = UNSET
    technologies: list[str] | Unset = UNSET
    tags: list[str] | Unset = UNSET
    source: str | Unset = UNSET
    sources: list[str] | Unset = UNSET
    source_url: str | Unset = UNSET
    acquired_at: str | Unset = UNSET
    changed_at: str | Unset = UNSET
    grade: str | Unset = UNSET
    not_before: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = self.id

        address = self.address

        address_sha256 = self.address_sha256

        website = self.website

        name = self.name

        person_name = self.person_name

        title = self.title

        country = self.country

        language = self.language

        incorporated_on = self.incorporated_on

        company_type = self.company_type

        size_band = self.size_band

        legal_form = self.legal_form

        niches: list[str] | Unset = UNSET
        if not isinstance(self.niches, Unset):
            niches = self.niches

        technologies: list[str] | Unset = UNSET
        if not isinstance(self.technologies, Unset):
            technologies = self.technologies

        tags: list[str] | Unset = UNSET
        if not isinstance(self.tags, Unset):
            tags = self.tags

        source = self.source

        sources: list[str] | Unset = UNSET
        if not isinstance(self.sources, Unset):
            sources = self.sources

        source_url = self.source_url

        acquired_at = self.acquired_at

        changed_at = self.changed_at

        grade = self.grade

        not_before = self.not_before

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if id is not UNSET:
            field_dict["id"] = id
        if address is not UNSET:
            field_dict["address"] = address
        if address_sha256 is not UNSET:
            field_dict["address_sha256"] = address_sha256
        if website is not UNSET:
            field_dict["website"] = website
        if name is not UNSET:
            field_dict["name"] = name
        if person_name is not UNSET:
            field_dict["person_name"] = person_name
        if title is not UNSET:
            field_dict["title"] = title
        if country is not UNSET:
            field_dict["country"] = country
        if language is not UNSET:
            field_dict["language"] = language
        if incorporated_on is not UNSET:
            field_dict["incorporated_on"] = incorporated_on
        if company_type is not UNSET:
            field_dict["company_type"] = company_type
        if size_band is not UNSET:
            field_dict["size_band"] = size_band
        if legal_form is not UNSET:
            field_dict["legal_form"] = legal_form
        if niches is not UNSET:
            field_dict["niches"] = niches
        if technologies is not UNSET:
            field_dict["technologies"] = technologies
        if tags is not UNSET:
            field_dict["tags"] = tags
        if source is not UNSET:
            field_dict["source"] = source
        if sources is not UNSET:
            field_dict["sources"] = sources
        if source_url is not UNSET:
            field_dict["source_url"] = source_url
        if acquired_at is not UNSET:
            field_dict["acquired_at"] = acquired_at
        if changed_at is not UNSET:
            field_dict["changed_at"] = changed_at
        if grade is not UNSET:
            field_dict["grade"] = grade
        if not_before is not UNSET:
            field_dict["not_before"] = not_before

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = d.pop("id", UNSET)

        address = d.pop("address", UNSET)

        address_sha256 = d.pop("address_sha256", UNSET)

        website = d.pop("website", UNSET)

        name = d.pop("name", UNSET)

        person_name = d.pop("person_name", UNSET)

        title = d.pop("title", UNSET)

        country = d.pop("country", UNSET)

        language = d.pop("language", UNSET)

        incorporated_on = d.pop("incorporated_on", UNSET)

        company_type = d.pop("company_type", UNSET)

        size_band = d.pop("size_band", UNSET)

        legal_form = d.pop("legal_form", UNSET)

        niches = cast(list[str], d.pop("niches", UNSET))

        technologies = cast(list[str], d.pop("technologies", UNSET))

        tags = cast(list[str], d.pop("tags", UNSET))

        source = d.pop("source", UNSET)

        sources = cast(list[str], d.pop("sources", UNSET))

        source_url = d.pop("source_url", UNSET)

        acquired_at = d.pop("acquired_at", UNSET)

        changed_at = d.pop("changed_at", UNSET)

        grade = d.pop("grade", UNSET)

        not_before = d.pop("not_before", UNSET)

        get_lead_store_share_feed_response_200_records_item = cls(
            id=id,
            address=address,
            address_sha256=address_sha256,
            website=website,
            name=name,
            person_name=person_name,
            title=title,
            country=country,
            language=language,
            incorporated_on=incorporated_on,
            company_type=company_type,
            size_band=size_band,
            legal_form=legal_form,
            niches=niches,
            technologies=technologies,
            tags=tags,
            source=source,
            sources=sources,
            source_url=source_url,
            acquired_at=acquired_at,
            changed_at=changed_at,
            grade=grade,
            not_before=not_before,
        )

        get_lead_store_share_feed_response_200_records_item.additional_properties = d
        return get_lead_store_share_feed_response_200_records_item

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
