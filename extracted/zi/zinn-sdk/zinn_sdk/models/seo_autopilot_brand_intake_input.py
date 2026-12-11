from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define

from ..models.seo_autopilot_brand_intake_input_company_type import SeoAutopilotBrandIntakeInputCompanyType
from ..models.seo_autopilot_brand_intake_input_team_size import SeoAutopilotBrandIntakeInputTeamSize
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.seo_autopilot_brand_intake_input_socials import SeoAutopilotBrandIntakeInputSocials


T = TypeVar("T", bound="SeoAutopilotBrandIntakeInput")


@_attrs_define
class SeoAutopilotBrandIntakeInput:
    """DAY-1160. Any subset; an empty value clears the field.

    Attributes:
        contact_first_name (str | Unset):
        contact_last_name (str | Unset):
        company_type (SeoAutopilotBrandIntakeInputCompanyType | Unset):
        logo_url (str | Unset): An https URL of the logo image.
        founded_year (int | None | Unset):
        team_size (SeoAutopilotBrandIntakeInputTeamSize | Unset):
        description_long (str | Unset):
        client_references (list[str] | Unset): Names of up to 3 client companies the review sites may ask about.
        socials (SeoAutopilotBrandIntakeInputSocials | Unset): https links, keyed by network.
        highlights (list[str] | Unset):
    """

    contact_first_name: str | Unset = UNSET
    contact_last_name: str | Unset = UNSET
    company_type: SeoAutopilotBrandIntakeInputCompanyType | Unset = UNSET
    logo_url: str | Unset = UNSET
    founded_year: int | None | Unset = UNSET
    team_size: SeoAutopilotBrandIntakeInputTeamSize | Unset = UNSET
    description_long: str | Unset = UNSET
    client_references: list[str] | Unset = UNSET
    socials: SeoAutopilotBrandIntakeInputSocials | Unset = UNSET
    highlights: list[str] | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        contact_first_name = self.contact_first_name

        contact_last_name = self.contact_last_name

        company_type: str | Unset = UNSET
        if not isinstance(self.company_type, Unset):
            company_type = self.company_type.value

        logo_url = self.logo_url

        founded_year: int | None | Unset
        if isinstance(self.founded_year, Unset):
            founded_year = UNSET
        else:
            founded_year = self.founded_year

        team_size: str | Unset = UNSET
        if not isinstance(self.team_size, Unset):
            team_size = self.team_size.value

        description_long = self.description_long

        client_references: list[str] | Unset = UNSET
        if not isinstance(self.client_references, Unset):
            client_references = self.client_references

        socials: dict[str, Any] | Unset = UNSET
        if not isinstance(self.socials, Unset):
            socials = self.socials.to_dict()

        highlights: list[str] | Unset = UNSET
        if not isinstance(self.highlights, Unset):
            highlights = self.highlights

        field_dict: dict[str, Any] = {}

        field_dict.update({})
        if contact_first_name is not UNSET:
            field_dict["contact_first_name"] = contact_first_name
        if contact_last_name is not UNSET:
            field_dict["contact_last_name"] = contact_last_name
        if company_type is not UNSET:
            field_dict["company_type"] = company_type
        if logo_url is not UNSET:
            field_dict["logo_url"] = logo_url
        if founded_year is not UNSET:
            field_dict["founded_year"] = founded_year
        if team_size is not UNSET:
            field_dict["team_size"] = team_size
        if description_long is not UNSET:
            field_dict["description_long"] = description_long
        if client_references is not UNSET:
            field_dict["client_references"] = client_references
        if socials is not UNSET:
            field_dict["socials"] = socials
        if highlights is not UNSET:
            field_dict["highlights"] = highlights

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.seo_autopilot_brand_intake_input_socials import SeoAutopilotBrandIntakeInputSocials  # noqa: PLC0415

        d = dict(src_dict)
        contact_first_name = d.pop("contact_first_name", UNSET)

        contact_last_name = d.pop("contact_last_name", UNSET)

        _company_type = d.pop("company_type", UNSET)
        company_type: SeoAutopilotBrandIntakeInputCompanyType | Unset
        if isinstance(_company_type, Unset):
            company_type = UNSET
        else:
            company_type = SeoAutopilotBrandIntakeInputCompanyType(_company_type)

        logo_url = d.pop("logo_url", UNSET)

        def _parse_founded_year(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        founded_year = _parse_founded_year(d.pop("founded_year", UNSET))

        _team_size = d.pop("team_size", UNSET)
        team_size: SeoAutopilotBrandIntakeInputTeamSize | Unset
        if isinstance(_team_size, Unset):
            team_size = UNSET
        else:
            team_size = SeoAutopilotBrandIntakeInputTeamSize(_team_size)

        description_long = d.pop("description_long", UNSET)

        client_references = cast(list[str], d.pop("client_references", UNSET))

        _socials = d.pop("socials", UNSET)
        socials: SeoAutopilotBrandIntakeInputSocials | Unset
        if isinstance(_socials, Unset):
            socials = UNSET
        else:
            socials = SeoAutopilotBrandIntakeInputSocials.from_dict(_socials)

        highlights = cast(list[str], d.pop("highlights", UNSET))

        seo_autopilot_brand_intake_input = cls(
            contact_first_name=contact_first_name,
            contact_last_name=contact_last_name,
            company_type=company_type,
            logo_url=logo_url,
            founded_year=founded_year,
            team_size=team_size,
            description_long=description_long,
            client_references=client_references,
            socials=socials,
            highlights=highlights,
        )

        return seo_autopilot_brand_intake_input
