from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.seo_autopilot_address import SeoAutopilotAddress


T = TypeVar("T", bound="SeoAutopilotBrandInput")


@_attrs_define
class SeoAutopilotBrandInput:
    """
    Attributes:
        name (str):
        website (str):
        phone (str | Unset):
        address (SeoAutopilotAddress | Unset):
        category (str | Unset):
        description_short (str | Unset):
        description_long (str | Unset):
        countries (list[str] | Unset):
        languages (list[str] | Unset):
        niches (list[str] | Unset):
    """

    name: str
    website: str
    phone: str | Unset = UNSET
    address: SeoAutopilotAddress | Unset = UNSET
    category: str | Unset = UNSET
    description_short: str | Unset = UNSET
    description_long: str | Unset = UNSET
    countries: list[str] | Unset = UNSET
    languages: list[str] | Unset = UNSET
    niches: list[str] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        name = self.name

        website = self.website

        phone = self.phone

        address: dict[str, Any] | Unset = UNSET
        if not isinstance(self.address, Unset):
            address = self.address.to_dict()

        category = self.category

        description_short = self.description_short

        description_long = self.description_long

        countries: list[str] | Unset = UNSET
        if not isinstance(self.countries, Unset):
            countries = self.countries

        languages: list[str] | Unset = UNSET
        if not isinstance(self.languages, Unset):
            languages = self.languages

        niches: list[str] | Unset = UNSET
        if not isinstance(self.niches, Unset):
            niches = self.niches

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "name": name,
                "website": website,
            }
        )
        if phone is not UNSET:
            field_dict["phone"] = phone
        if address is not UNSET:
            field_dict["address"] = address
        if category is not UNSET:
            field_dict["category"] = category
        if description_short is not UNSET:
            field_dict["description_short"] = description_short
        if description_long is not UNSET:
            field_dict["description_long"] = description_long
        if countries is not UNSET:
            field_dict["countries"] = countries
        if languages is not UNSET:
            field_dict["languages"] = languages
        if niches is not UNSET:
            field_dict["niches"] = niches

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.seo_autopilot_address import SeoAutopilotAddress  # noqa: PLC0415

        d = dict(src_dict)
        name = d.pop("name")

        website = d.pop("website")

        phone = d.pop("phone", UNSET)

        _address = d.pop("address", UNSET)
        address: SeoAutopilotAddress | Unset
        if isinstance(_address, Unset):
            address = UNSET
        else:
            address = SeoAutopilotAddress.from_dict(_address)

        category = d.pop("category", UNSET)

        description_short = d.pop("description_short", UNSET)

        description_long = d.pop("description_long", UNSET)

        countries = cast(list[str], d.pop("countries", UNSET))

        languages = cast(list[str], d.pop("languages", UNSET))

        niches = cast(list[str], d.pop("niches", UNSET))

        seo_autopilot_brand_input = cls(
            name=name,
            website=website,
            phone=phone,
            address=address,
            category=category,
            description_short=description_short,
            description_long=description_long,
            countries=countries,
            languages=languages,
            niches=niches,
        )

        seo_autopilot_brand_input.additional_properties = d
        return seo_autopilot_brand_input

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
