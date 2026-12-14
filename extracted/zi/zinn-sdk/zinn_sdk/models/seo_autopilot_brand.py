from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.seo_autopilot_address import SeoAutopilotAddress
    from ..models.seo_autopilot_business_line import SeoAutopilotBusinessLine
    from ..models.seo_autopilot_starting_audit import SeoAutopilotStartingAudit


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
        business_line (None | SeoAutopilotBusinessLine): The business line rented for the brand, or null while it has
            none. Rented when the brand is created or its plan starts, in the UK, US, Canada, the Netherlands and Australia;
            calls to it ring `forwards_to` and the texts directories send it are read for their codes.
        starting_audit (None | SeoAutopilotStartingAudit): The starting on-page audit the SEO Autopilot pack includes
            (G1), or null before it has run. Started once per brand website when the brand is added or a pack is bound,
            never charged; read the findings at `/v1/visibility/audits/{id}`.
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
    business_line: None | SeoAutopilotBusinessLine
    starting_audit: None | SeoAutopilotStartingAudit
    updated_at: datetime.datetime | None
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.seo_autopilot_business_line import SeoAutopilotBusinessLine  # noqa: PLC0415
        from ..models.seo_autopilot_starting_audit import SeoAutopilotStartingAudit  # noqa: PLC0415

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

        business_line: dict[str, Any] | None
        if isinstance(self.business_line, SeoAutopilotBusinessLine):
            business_line = self.business_line.to_dict()
        else:
            business_line = self.business_line

        starting_audit: dict[str, Any] | None
        if isinstance(self.starting_audit, SeoAutopilotStartingAudit):
            starting_audit = self.starting_audit.to_dict()
        else:
            starting_audit = self.starting_audit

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
                "business_line": business_line,
                "starting_audit": starting_audit,
                "updated_at": updated_at,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.seo_autopilot_address import SeoAutopilotAddress  # noqa: PLC0415
        from ..models.seo_autopilot_business_line import SeoAutopilotBusinessLine  # noqa: PLC0415
        from ..models.seo_autopilot_starting_audit import SeoAutopilotStartingAudit  # noqa: PLC0415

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

        def _parse_business_line(data: object) -> None | SeoAutopilotBusinessLine:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                business_line_type_1 = SeoAutopilotBusinessLine.from_dict(data)

                return business_line_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | SeoAutopilotBusinessLine, data)

        business_line = _parse_business_line(d.pop("business_line"))

        def _parse_starting_audit(data: object) -> None | SeoAutopilotStartingAudit:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                starting_audit_type_1 = SeoAutopilotStartingAudit.from_dict(data)

                return starting_audit_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | SeoAutopilotStartingAudit, data)

        starting_audit = _parse_starting_audit(d.pop("starting_audit"))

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
            business_line=business_line,
            starting_audit=starting_audit,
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
