from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.launch_founder import LaunchFounder


T = TypeVar("T", bound="LaunchFacts")


@_attrs_define
class LaunchFacts:
    """
    Attributes:
        name (str):
        tagline (str):
        short_description (str):
        description (str):
        category (str):
        logo (str): An https address or empty.
        country (str): Two capital letters or empty.
        founded_year (str):
        features (list[str]):
        pricing_summary (str):
        screenshots (list[str]):
        founders (list[LaunchFounder]):
    """

    name: str
    tagline: str
    short_description: str
    description: str
    category: str
    logo: str
    country: str
    founded_year: str
    features: list[str]
    pricing_summary: str
    screenshots: list[str]
    founders: list[LaunchFounder]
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

        features = self.features

        pricing_summary = self.pricing_summary

        screenshots = self.screenshots

        founders = []
        for founders_item_data in self.founders:
            founders_item = founders_item_data.to_dict()
            founders.append(founders_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "name": name,
                "tagline": tagline,
                "short_description": short_description,
                "description": description,
                "category": category,
                "logo": logo,
                "country": country,
                "founded_year": founded_year,
                "features": features,
                "pricing_summary": pricing_summary,
                "screenshots": screenshots,
                "founders": founders,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.launch_founder import LaunchFounder  # noqa: PLC0415

        d = dict(src_dict)
        name = d.pop("name")

        tagline = d.pop("tagline")

        short_description = d.pop("short_description")

        description = d.pop("description")

        category = d.pop("category")

        logo = d.pop("logo")

        country = d.pop("country")

        founded_year = d.pop("founded_year")

        features = cast(list[str], d.pop("features"))

        pricing_summary = d.pop("pricing_summary")

        screenshots = cast(list[str], d.pop("screenshots"))

        founders = []
        _founders = d.pop("founders")
        for founders_item_data in _founders:
            founders_item = LaunchFounder.from_dict(founders_item_data)

            founders.append(founders_item)

        launch_facts = cls(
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

        launch_facts.additional_properties = d
        return launch_facts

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
