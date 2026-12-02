from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.save_own_freelancer_profile_body_project_types_item import SaveOwnFreelancerProfileBodyProjectTypesItem
from ..models.save_own_freelancer_profile_body_rate_unit import SaveOwnFreelancerProfileBodyRateUnit
from ..types import UNSET, Unset

T = TypeVar("T", bound="SaveOwnFreelancerProfileBody")


@_attrs_define
class SaveOwnFreelancerProfileBody:
    """
    Attributes:
        headline (str | Unset):
        bio (str | Unset):
        skills (list[str] | Unset):
        project_types (list[SaveOwnFreelancerProfileBodyProjectTypesItem] | Unset):
        languages (list[str] | Unset):
        rate_minor (int | None | Unset):
        rate_currency (str | Unset):
        rate_unit (SaveOwnFreelancerProfileBodyRateUnit | Unset):
        published (bool | Unset):
    """

    headline: str | Unset = UNSET
    bio: str | Unset = UNSET
    skills: list[str] | Unset = UNSET
    project_types: list[SaveOwnFreelancerProfileBodyProjectTypesItem] | Unset = UNSET
    languages: list[str] | Unset = UNSET
    rate_minor: int | None | Unset = UNSET
    rate_currency: str | Unset = UNSET
    rate_unit: SaveOwnFreelancerProfileBodyRateUnit | Unset = UNSET
    published: bool | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        headline = self.headline

        bio = self.bio

        skills: list[str] | Unset = UNSET
        if not isinstance(self.skills, Unset):
            skills = self.skills

        project_types: list[str] | Unset = UNSET
        if not isinstance(self.project_types, Unset):
            project_types = []
            for project_types_item_data in self.project_types:
                project_types_item = project_types_item_data.value
                project_types.append(project_types_item)

        languages: list[str] | Unset = UNSET
        if not isinstance(self.languages, Unset):
            languages = self.languages

        rate_minor: int | None | Unset
        if isinstance(self.rate_minor, Unset):
            rate_minor = UNSET
        else:
            rate_minor = self.rate_minor

        rate_currency = self.rate_currency

        rate_unit: str | Unset = UNSET
        if not isinstance(self.rate_unit, Unset):
            rate_unit = self.rate_unit.value

        published = self.published

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if headline is not UNSET:
            field_dict["headline"] = headline
        if bio is not UNSET:
            field_dict["bio"] = bio
        if skills is not UNSET:
            field_dict["skills"] = skills
        if project_types is not UNSET:
            field_dict["project_types"] = project_types
        if languages is not UNSET:
            field_dict["languages"] = languages
        if rate_minor is not UNSET:
            field_dict["rate_minor"] = rate_minor
        if rate_currency is not UNSET:
            field_dict["rate_currency"] = rate_currency
        if rate_unit is not UNSET:
            field_dict["rate_unit"] = rate_unit
        if published is not UNSET:
            field_dict["published"] = published

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        headline = d.pop("headline", UNSET)

        bio = d.pop("bio", UNSET)

        skills = cast(list[str], d.pop("skills", UNSET))

        _project_types = d.pop("project_types", UNSET)
        project_types: list[SaveOwnFreelancerProfileBodyProjectTypesItem] | Unset = UNSET
        if _project_types is not UNSET:
            project_types = []
            for project_types_item_data in _project_types:
                project_types_item = SaveOwnFreelancerProfileBodyProjectTypesItem(project_types_item_data)

                project_types.append(project_types_item)

        languages = cast(list[str], d.pop("languages", UNSET))

        def _parse_rate_minor(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        rate_minor = _parse_rate_minor(d.pop("rate_minor", UNSET))

        rate_currency = d.pop("rate_currency", UNSET)

        _rate_unit = d.pop("rate_unit", UNSET)
        rate_unit: SaveOwnFreelancerProfileBodyRateUnit | Unset
        if isinstance(_rate_unit, Unset):
            rate_unit = UNSET
        else:
            rate_unit = SaveOwnFreelancerProfileBodyRateUnit(_rate_unit)

        published = d.pop("published", UNSET)

        save_own_freelancer_profile_body = cls(
            headline=headline,
            bio=bio,
            skills=skills,
            project_types=project_types,
            languages=languages,
            rate_minor=rate_minor,
            rate_currency=rate_currency,
            rate_unit=rate_unit,
            published=published,
        )

        save_own_freelancer_profile_body.additional_properties = d
        return save_own_freelancer_profile_body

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
