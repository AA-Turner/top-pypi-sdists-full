from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define

from ..types import UNSET, Unset

T = TypeVar("T", bound="AgencyClientWrite")


@_attrs_define
class AgencyClientWrite:
    """
    Attributes:
        name (str | Unset):
        contact_name (str | Unset):
        email (str | Unset):
        phone (str | Unset):
        address (str | Unset):
        tax_number_label (str | Unset):
        tax_number (str | Unset):
        currency (str | Unset):
        country (None | str | Unset): Two-letter ISO code, or empty or null to clear. Anything else is refused.
        locale (str | Unset):
        notes (str | Unset):
        archived (bool | Unset):
    """

    name: str | Unset = UNSET
    contact_name: str | Unset = UNSET
    email: str | Unset = UNSET
    phone: str | Unset = UNSET
    address: str | Unset = UNSET
    tax_number_label: str | Unset = UNSET
    tax_number: str | Unset = UNSET
    currency: str | Unset = UNSET
    country: None | str | Unset = UNSET
    locale: str | Unset = UNSET
    notes: str | Unset = UNSET
    archived: bool | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        name = self.name

        contact_name = self.contact_name

        email = self.email

        phone = self.phone

        address = self.address

        tax_number_label = self.tax_number_label

        tax_number = self.tax_number

        currency = self.currency

        country: None | str | Unset
        if isinstance(self.country, Unset):
            country = UNSET
        else:
            country = self.country

        locale = self.locale

        notes = self.notes

        archived = self.archived

        field_dict: dict[str, Any] = {}

        field_dict.update({})
        if name is not UNSET:
            field_dict["name"] = name
        if contact_name is not UNSET:
            field_dict["contact_name"] = contact_name
        if email is not UNSET:
            field_dict["email"] = email
        if phone is not UNSET:
            field_dict["phone"] = phone
        if address is not UNSET:
            field_dict["address"] = address
        if tax_number_label is not UNSET:
            field_dict["tax_number_label"] = tax_number_label
        if tax_number is not UNSET:
            field_dict["tax_number"] = tax_number
        if currency is not UNSET:
            field_dict["currency"] = currency
        if country is not UNSET:
            field_dict["country"] = country
        if locale is not UNSET:
            field_dict["locale"] = locale
        if notes is not UNSET:
            field_dict["notes"] = notes
        if archived is not UNSET:
            field_dict["archived"] = archived

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        name = d.pop("name", UNSET)

        contact_name = d.pop("contact_name", UNSET)

        email = d.pop("email", UNSET)

        phone = d.pop("phone", UNSET)

        address = d.pop("address", UNSET)

        tax_number_label = d.pop("tax_number_label", UNSET)

        tax_number = d.pop("tax_number", UNSET)

        currency = d.pop("currency", UNSET)

        def _parse_country(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        country = _parse_country(d.pop("country", UNSET))

        locale = d.pop("locale", UNSET)

        notes = d.pop("notes", UNSET)

        archived = d.pop("archived", UNSET)

        agency_client_write = cls(
            name=name,
            contact_name=contact_name,
            email=email,
            phone=phone,
            address=address,
            tax_number_label=tax_number_label,
            tax_number=tax_number,
            currency=currency,
            country=country,
            locale=locale,
            notes=notes,
            archived=archived,
        )

        return agency_client_write
