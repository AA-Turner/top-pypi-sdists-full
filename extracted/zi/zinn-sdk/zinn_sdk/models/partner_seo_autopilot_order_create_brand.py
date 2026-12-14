from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="PartnerSeoAutopilotOrderCreateBrand")


@_attrs_define
class PartnerSeoAutopilotOrderCreateBrand:
    """
    Attributes:
        name (str):
        website (str):
        languages (list[str] | Unset):
        countries (list[str] | Unset):
    """

    name: str
    website: str
    languages: list[str] | Unset = UNSET
    countries: list[str] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        name = self.name

        website = self.website

        languages: list[str] | Unset = UNSET
        if not isinstance(self.languages, Unset):
            languages = self.languages

        countries: list[str] | Unset = UNSET
        if not isinstance(self.countries, Unset):
            countries = self.countries

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "name": name,
                "website": website,
            }
        )
        if languages is not UNSET:
            field_dict["languages"] = languages
        if countries is not UNSET:
            field_dict["countries"] = countries

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        name = d.pop("name")

        website = d.pop("website")

        languages = cast(list[str], d.pop("languages", UNSET))

        countries = cast(list[str], d.pop("countries", UNSET))

        partner_seo_autopilot_order_create_brand = cls(
            name=name,
            website=website,
            languages=languages,
            countries=countries,
        )

        partner_seo_autopilot_order_create_brand.additional_properties = d
        return partner_seo_autopilot_order_create_brand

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
