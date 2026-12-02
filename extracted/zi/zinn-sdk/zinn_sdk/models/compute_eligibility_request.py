from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

from ..types import UNSET, Unset

T = TypeVar("T", bound="ComputeEligibilityRequest")


@_attrs_define
class ComputeEligibilityRequest:
    """
    Attributes:
        legal_name (str):
        country (str):
        abuse_contact_email (str):
        company_number (str | Unset):  Default: ''.
        intended_use (str | Unset):  Default: ''.
    """

    legal_name: str
    country: str
    abuse_contact_email: str
    company_number: str | Unset = ""
    intended_use: str | Unset = ""

    def to_dict(self) -> dict[str, Any]:
        legal_name = self.legal_name

        country = self.country

        abuse_contact_email = self.abuse_contact_email

        company_number = self.company_number

        intended_use = self.intended_use

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "legal_name": legal_name,
                "country": country,
                "abuse_contact_email": abuse_contact_email,
            }
        )
        if company_number is not UNSET:
            field_dict["company_number"] = company_number
        if intended_use is not UNSET:
            field_dict["intended_use"] = intended_use

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        legal_name = d.pop("legal_name")

        country = d.pop("country")

        abuse_contact_email = d.pop("abuse_contact_email")

        company_number = d.pop("company_number", UNSET)

        intended_use = d.pop("intended_use", UNSET)

        compute_eligibility_request = cls(
            legal_name=legal_name,
            country=country,
            abuse_contact_email=abuse_contact_email,
            company_number=company_number,
            intended_use=intended_use,
        )

        return compute_eligibility_request
