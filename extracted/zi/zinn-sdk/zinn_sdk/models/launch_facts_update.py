from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.launch_founder import LaunchFounder


T = TypeVar("T", bound="LaunchFactsUpdate")


@_attrs_define
class LaunchFactsUpdate:
    """
    Attributes:
        name (str | Unset):
        tagline (str | Unset):
        short_description (str | Unset):
        description (str | Unset):
        category (str | Unset):
        logo (str | Unset): An https address or empty.
        country (str | Unset): Two capital letters or empty.
        founded_year (str | Unset):
        features (list[str] | Unset):
        pricing_summary (str | Unset):
        screenshots (list[str] | Unset):
        founders (list[LaunchFounder] | Unset):
    """

    name: str | Unset = UNSET
    tagline: str | Unset = UNSET
    short_description: str | Unset = UNSET
    description: str | Unset = UNSET
    category: str | Unset = UNSET
    logo: str | Unset = UNSET
    country: str | Unset = UNSET
    founded_year: str | Unset = UNSET
    features: list[str] | Unset = UNSET
    pricing_summary: str | Unset = UNSET
    screenshots: list[str] | Unset = UNSET
    founders: list[LaunchFounder] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        name = self.name

        tagline = self.tagline

        short_description = self.short_description

        description = self.description

        category = self.category

        logo = self.logo

        country = self.country

        founded_year = self.founded_year

        features: list[str] | Unset = UNSET
        if not isinstance(self.features, Unset):
            features = self.features

        pricing_summary = self.pricing_summary

        screenshots: list[str] | Unset = UNSET
        if not isinstance(self.screenshots, Unset):
            screenshots = self.screenshots

        founders: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.founders, Unset):
            founders = []
            for founders_item_data in self.founders:
                founders_item = founders_item_data.to_dict()
                founders.append(founders_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if name is not UNSET:
            field_dict["name"] = name
        if tagline is not UNSET:
            field_dict["tagline"] = tagline
        if short_description is not UNSET:
            field_dict["short_description"] = short_description
        if description is not UNSET:
            field_dict["description"] = description
        if category is not UNSET:
            field_dict["category"] = category
        if logo is not UNSET:
            field_dict["logo"] = logo
        if country is not UNSET:
            field_dict["country"] = country
        if founded_year is not UNSET:
            field_dict["founded_year"] = founded_year
        if features is not UNSET:
            field_dict["features"] = features
        if pricing_summary is not UNSET:
            field_dict["pricing_summary"] = pricing_summary
        if screenshots is not UNSET:
            field_dict["screenshots"] = screenshots
        if founders is not UNSET:
            field_dict["founders"] = founders

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.launch_founder import LaunchFounder  # noqa: PLC0415

        d = dict(src_dict)
        name = d.pop("name", UNSET)

        tagline = d.pop("tagline", UNSET)

        short_description = d.pop("short_description", UNSET)

        description = d.pop("description", UNSET)

        category = d.pop("category", UNSET)

        logo = d.pop("logo", UNSET)

        country = d.pop("country", UNSET)

        founded_year = d.pop("founded_year", UNSET)

        features = cast(list[str], d.pop("features", UNSET))

        pricing_summary = d.pop("pricing_summary", UNSET)

        screenshots = cast(list[str], d.pop("screenshots", UNSET))

        _founders = d.pop("founders", UNSET)
        founders: list[LaunchFounder] | Unset = UNSET
        if _founders is not UNSET:
            founders = []
            for founders_item_data in _founders:
                founders_item = LaunchFounder.from_dict(founders_item_data)

                founders.append(founders_item)

        launch_facts_update = cls(
            name=name,
            tagline=tagline,
            short_description=short_description,
            description=description,
            category=category,
            logo=logo,
            country=country,
            founded_year=founded_year,
            features=features,
            pricing_summary=pricing_summary,
            screenshots=screenshots,
            founders=founders,
        )

        launch_facts_update.additional_properties = d
        return launch_facts_update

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
