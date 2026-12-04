from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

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
    """

    countries: list[str] | Unset = UNSET
    niches: list[str] | Unset = UNSET
    technologies: list[str] | Unset = UNSET
    size_bands: list[str] | Unset = UNSET
    role_only: bool | Unset = UNSET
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

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        countries = cast(list[str], d.pop("countries", UNSET))

        niches = cast(list[str], d.pop("niches", UNSET))

        technologies = cast(list[str], d.pop("technologies", UNSET))

        size_bands = cast(list[str], d.pop("size_bands", UNSET))

        role_only = d.pop("role_only", UNSET)

        leads_filters = cls(
            countries=countries,
            niches=niches,
            technologies=technologies,
            size_bands=size_bands,
            role_only=role_only,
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
