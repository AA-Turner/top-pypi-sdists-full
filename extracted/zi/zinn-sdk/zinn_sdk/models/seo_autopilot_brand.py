from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.seo_autopilot_address import SeoAutopilotAddress


T = TypeVar("T", bound="SeoAutopilotBrand")


@_attrs_define
class SeoAutopilotBrand:
    """
    Attributes:
        id (UUID):
        name (str):
        website (str):
        phone (str):
        address (SeoAutopilotAddress):
        category (str):
        description_short (str):
        description_long (str):
        countries (list[str]):
        languages (list[str]):
        niches (list[str]):
        listings_email (str): The brand's own listings mailbox; empty until made.
        updated_at (datetime.datetime | None):
    """

    id: UUID
    name: str
    website: str
    phone: str
    address: SeoAutopilotAddress
    category: str
    description_short: str
    description_long: str
    countries: list[str]
    languages: list[str]
    niches: list[str]
    listings_email: str
    updated_at: datetime.datetime | None
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        name = self.name

        website = self.website

        phone = self.phone

        address = self.address.to_dict()

        category = self.category

        description_short = self.description_short

        description_long = self.description_long

        countries = self.countries

        languages = self.languages

        niches = self.niches

        listings_email = self.listings_email

        updated_at: None | str
        if isinstance(self.updated_at, datetime.datetime):
            updated_at = self.updated_at.isoformat()
        else:
            updated_at = self.updated_at

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "name": name,
                "website": website,
                "phone": phone,
                "address": address,
                "category": category,
                "description_short": description_short,
                "description_long": description_long,
                "countries": countries,
                "languages": languages,
                "niches": niches,
                "listings_email": listings_email,
                "updated_at": updated_at,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.seo_autopilot_address import SeoAutopilotAddress  # noqa: PLC0415

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        name = d.pop("name")

        website = d.pop("website")

        phone = d.pop("phone")

        address = SeoAutopilotAddress.from_dict(d.pop("address"))

        category = d.pop("category")

        description_short = d.pop("description_short")

        description_long = d.pop("description_long")

        countries = cast(list[str], d.pop("countries"))

        languages = cast(list[str], d.pop("languages"))

        niches = cast(list[str], d.pop("niches"))

        listings_email = d.pop("listings_email")

        def _parse_updated_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                updated_at_type_0 = datetime.datetime.fromisoformat(data)

                return updated_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        updated_at = _parse_updated_at(d.pop("updated_at"))

        seo_autopilot_brand = cls(
            id=id,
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
            listings_email=listings_email,
            updated_at=updated_at,
        )

        seo_autopilot_brand.additional_properties = d
        return seo_autopilot_brand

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
