from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="LeadsSearchSample")


@_attrs_define
class LeadsSearchSample:
    """
    Attributes:
        company (str):
        domain (str):
        country (str):
        niches (list[str]):
        is_role (bool):
        address_masked (str):
        grade (str):
    """

    company: str
    domain: str
    country: str
    niches: list[str]
    is_role: bool
    address_masked: str
    grade: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        company = self.company

        domain = self.domain

        country = self.country

        niches = self.niches

        is_role = self.is_role

        address_masked = self.address_masked

        grade = self.grade

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "company": company,
                "domain": domain,
                "country": country,
                "niches": niches,
                "is_role": is_role,
                "address_masked": address_masked,
                "grade": grade,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        company = d.pop("company")

        domain = d.pop("domain")

        country = d.pop("country")

        niches = cast(list[str], d.pop("niches"))

        is_role = d.pop("is_role")

        address_masked = d.pop("address_masked")

        grade = d.pop("grade")

        leads_search_sample = cls(
            company=company,
            domain=domain,
            country=country,
            niches=niches,
            is_role=is_role,
            address_masked=address_masked,
            grade=grade,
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
