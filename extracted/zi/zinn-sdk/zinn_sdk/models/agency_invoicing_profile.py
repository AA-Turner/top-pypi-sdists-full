from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="AgencyInvoicingProfile")


@_attrs_define
class AgencyInvoicingProfile:
    """An agency's invoicing identity — what its invoices say they are FROM (docs/589). ⛔ Not the same thing as its panel
    branding: an invoice needs a legal entity, and an agency may bill under a different one from the one on its
    dashboard.

        Attributes:
            default_currency (str):
            number_prefix (str):
            next_number (int): The next sequence number. ⛔ Read-only. Rewinding it would mint a duplicate number for a
                document already in a client's hands.
            business_name (str | Unset):
            address (str | Unset): The registered address, one line per newline. Free-form because address shape is a
                property of a country, not of our schema.
            email (str | Unset):
            phone (str | Unset):
            website (str | Unset):
            tax_number_label (str | Unset): What the agency calls its tax registration — "VAT number", "ABN", "GSTIN",
                "EIN". ⛔ Printed only when the number is set too: a label with no number is an empty row, and a number with no
                label is an unexplained identifier on a legal document.
            tax_number (str | Unset):
            payment_instructions (str | Unset): Bank details or a "PayPal me at …" line, printed on the document verbatim
                and shown on the payment page. ⭐ Never translated — translating a payment instruction is not a safe act.
            logo_sha256 (str | Unset): A digest into the content-addressed logo store, never a URL. That is what lets the
                PDF inline the mark with no network call at render time.
            accent_colour (str | Unset):
            default_payment_terms_days (int | Unset):
            default_footer (str | Unset):
            default_notes (str | Unset):
            number_padding (int | Unset):
            next_number_preview (str | Unset): What the next invoice will be called, e.g. `INV-0042`.
    """

    default_currency: str
    number_prefix: str
    next_number: int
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
    default_payment_terms_days: int | Unset = UNSET
    default_footer: str | Unset = UNSET
    default_notes: str | Unset = UNSET
    number_padding: int | Unset = UNSET
    next_number_preview: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        default_currency = self.default_currency

        number_prefix = self.number_prefix

        next_number = self.next_number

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

        default_payment_terms_days = self.default_payment_terms_days

        default_footer = self.default_footer

        default_notes = self.default_notes

        number_padding = self.number_padding

        next_number_preview = self.next_number_preview

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "default_currency": default_currency,
                "number_prefix": number_prefix,
                "next_number": next_number,
            }
        )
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
        if default_payment_terms_days is not UNSET:
            field_dict["default_payment_terms_days"] = default_payment_terms_days
        if default_footer is not UNSET:
            field_dict["default_footer"] = default_footer
        if default_notes is not UNSET:
            field_dict["default_notes"] = default_notes
        if number_padding is not UNSET:
            field_dict["number_padding"] = number_padding
        if next_number_preview is not UNSET:
            field_dict["next_number_preview"] = next_number_preview

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        default_currency = d.pop("default_currency")

        number_prefix = d.pop("number_prefix")

        next_number = d.pop("next_number")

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

        default_payment_terms_days = d.pop("default_payment_terms_days", UNSET)

        default_footer = d.pop("default_footer", UNSET)

        default_notes = d.pop("default_notes", UNSET)

        number_padding = d.pop("number_padding", UNSET)

        next_number_preview = d.pop("next_number_preview", UNSET)

        agency_invoicing_profile = cls(
            default_currency=default_currency,
            number_prefix=number_prefix,
            next_number=next_number,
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
            default_payment_terms_days=default_payment_terms_days,
            default_footer=default_footer,
            default_notes=default_notes,
            number_padding=number_padding,
            next_number_preview=next_number_preview,
        )

        agency_invoicing_profile.additional_properties = d
        return agency_invoicing_profile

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
