from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

from ..types import UNSET, Unset

T = TypeVar("T", bound="AgencyInvoicingProfileUpdate")


@_attrs_define
class AgencyInvoicingProfileUpdate:
    """⛔ `next_number` is deliberately absent — see the read schema.

    Attributes:
        business_name (str | Unset):
        address (str | Unset):
        email (str | Unset):
        phone (str | Unset):
        website (str | Unset):
        tax_number_label (str | Unset):
        tax_number (str | Unset):
        payment_instructions (str | Unset):
        logo_sha256 (str | Unset):
        accent_colour (str | Unset):
        default_currency (str | Unset):
        default_payment_terms_days (int | Unset):
        default_footer (str | Unset):
        default_notes (str | Unset):
        number_prefix (str | Unset):
        number_padding (int | Unset):
    """

    business_name: str | Unset = UNSET
    address: str | Unset = UNSET
    email: str | Unset = UNSET
    phone: str | Unset = UNSET
    website: str | Unset = UNSET
    tax_number_label: str | Unset = UNSET
    tax_number: str | Unset = UNSET
    payment_instructions: str | Unset = UNSET
    logo_sha256: str | Unset = UNSET
    accent_colour: str | Unset = UNSET
    default_currency: str | Unset = UNSET
    default_payment_terms_days: int | Unset = UNSET
    default_footer: str | Unset = UNSET
    default_notes: str | Unset = UNSET
    number_prefix: str | Unset = UNSET
    number_padding: int | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        business_name = self.business_name

        address = self.address

        email = self.email

        phone = self.phone

        website = self.website

        tax_number_label = self.tax_number_label

        tax_number = self.tax_number

        payment_instructions = self.payment_instructions

        logo_sha256 = self.logo_sha256

        accent_colour = self.accent_colour

        default_currency = self.default_currency

        default_payment_terms_days = self.default_payment_terms_days

        default_footer = self.default_footer

        default_notes = self.default_notes

        number_prefix = self.number_prefix

        number_padding = self.number_padding

        field_dict: dict[str, Any] = {}

        field_dict.update({})
        if business_name is not UNSET:
            field_dict["business_name"] = business_name
        if address is not UNSET:
            field_dict["address"] = address
        if email is not UNSET:
            field_dict["email"] = email
        if phone is not UNSET:
            field_dict["phone"] = phone
        if website is not UNSET:
            field_dict["website"] = website
        if tax_number_label is not UNSET:
            field_dict["tax_number_label"] = tax_number_label
        if tax_number is not UNSET:
            field_dict["tax_number"] = tax_number
        if payment_instructions is not UNSET:
            field_dict["payment_instructions"] = payment_instructions
        if logo_sha256 is not UNSET:
            field_dict["logo_sha256"] = logo_sha256
        if accent_colour is not UNSET:
            field_dict["accent_colour"] = accent_colour
        if default_currency is not UNSET:
            field_dict["default_currency"] = default_currency
        if default_payment_terms_days is not UNSET:
            field_dict["default_payment_terms_days"] = default_payment_terms_days
        if default_footer is not UNSET:
            field_dict["default_footer"] = default_footer
        if default_notes is not UNSET:
            field_dict["default_notes"] = default_notes
        if number_prefix is not UNSET:
            field_dict["number_prefix"] = number_prefix
        if number_padding is not UNSET:
            field_dict["number_padding"] = number_padding

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        business_name = d.pop("business_name", UNSET)

        address = d.pop("address", UNSET)

        email = d.pop("email", UNSET)

        phone = d.pop("phone", UNSET)

        website = d.pop("website", UNSET)

        tax_number_label = d.pop("tax_number_label", UNSET)

        tax_number = d.pop("tax_number", UNSET)

        payment_instructions = d.pop("payment_instructions", UNSET)

        logo_sha256 = d.pop("logo_sha256", UNSET)

        accent_colour = d.pop("accent_colour", UNSET)

        default_currency = d.pop("default_currency", UNSET)

        default_payment_terms_days = d.pop("default_payment_terms_days", UNSET)

        default_footer = d.pop("default_footer", UNSET)

        default_notes = d.pop("default_notes", UNSET)

        number_prefix = d.pop("number_prefix", UNSET)

        number_padding = d.pop("number_padding", UNSET)

        agency_invoicing_profile_update = cls(
            business_name=business_name,
            address=address,
            email=email,
            phone=phone,
            website=website,
            tax_number_label=tax_number_label,
            tax_number=tax_number,
            payment_instructions=payment_instructions,
            logo_sha256=logo_sha256,
            accent_colour=accent_colour,
            default_currency=default_currency,
            default_payment_terms_days=default_payment_terms_days,
            default_footer=default_footer,
            default_notes=default_notes,
            number_prefix=number_prefix,
            number_padding=number_padding,
        )

        return agency_invoicing_profile_update
