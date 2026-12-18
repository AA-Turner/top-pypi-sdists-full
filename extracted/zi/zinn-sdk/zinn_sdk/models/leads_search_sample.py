from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="LeadsSearchSample")


@_attrs_define
class LeadsSearchSample:
    """
    Attributes:
        id (UUID): The row to tick for a hand-picked purchase (`lead_ids`).
        company (str):
        domain (str):
        country (str):
        niches (list[str]):
        is_role (bool):
        address_masked (str):
        grade (str):
        title (str):
        name_masked (str): Each word's first letter only, or empty.
        company_type (str):
        size_band (str):
        verified (bool):
        audiences (list[str]):
        hiring_titles (list[str] | Unset): The job titles the business advertises (Zinn Hub® jobs import, `job_titles`),
            lower case, at most 20; empty for any other lead.
    """

    id: UUID
    company: str
    domain: str
    country: str
    niches: list[str]
    is_role: bool
    address_masked: str
    grade: str
    title: str
    name_masked: str
    company_type: str
    size_band: str
    verified: bool
    audiences: list[str]
    hiring_titles: list[str] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        company = self.company

        domain = self.domain

        country = self.country

        niches = self.niches

        is_role = self.is_role

        address_masked = self.address_masked

        grade = self.grade

        title = self.title

        name_masked = self.name_masked

        company_type = self.company_type

        size_band = self.size_band

        verified = self.verified

        audiences = self.audiences

        hiring_titles: list[str] | Unset = UNSET
        if not isinstance(self.hiring_titles, Unset):
            hiring_titles = self.hiring_titles

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "company": company,
                "domain": domain,
                "country": country,
                "niches": niches,
                "is_role": is_role,
                "address_masked": address_masked,
                "grade": grade,
                "title": title,
                "name_masked": name_masked,
                "company_type": company_type,
                "size_band": size_band,
                "verified": verified,
                "audiences": audiences,
            }
        )
        if hiring_titles is not UNSET:
            field_dict["hiring_titles"] = hiring_titles

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        company = d.pop("company")

        domain = d.pop("domain")

        country = d.pop("country")

        niches = cast(list[str], d.pop("niches"))

        is_role = d.pop("is_role")

        address_masked = d.pop("address_masked")

        grade = d.pop("grade")

        title = d.pop("title")

        name_masked = d.pop("name_masked")

        company_type = d.pop("company_type")

        size_band = d.pop("size_band")

        verified = d.pop("verified")

        audiences = cast(list[str], d.pop("audiences"))

        hiring_titles = cast(list[str], d.pop("hiring_titles", UNSET))

        leads_search_sample = cls(
            id=id,
            company=company,
            domain=domain,
            country=country,
            niches=niches,
            is_role=is_role,
            address_masked=address_masked,
            grade=grade,
            title=title,
            name_masked=name_masked,
            company_type=company_type,
            size_band=size_band,
            verified=verified,
            audiences=audiences,
            hiring_titles=hiring_titles,
        )

        leads_search_sample.additional_properties = d
        return leads_search_sample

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
