from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="AgencyClient")


@_attrs_define
class AgencyClient:
    """A client an agency invoices. ⛔ A contact record the agency typed, NOT a platform organization — the client may have
    no account here at all.

        Attributes:
            id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
                0190f1a2-3b4c-7d8e-9f01-234567890abc.
            name (str):
            currency (str):
            contact_name (str | Unset):
            email (str | Unset):
            phone (str | Unset):
            address (str | Unset):
            tax_number_label (str | Unset):
            tax_number (str | Unset):
            country (None | str | Unset): ISO-3166-1 alpha-2, optional. Required only to bill this client on Zinn®'s own
                checkout (the platform organisation, docs/670 §3), where the country decides the VAT on the bill and is never
                guessed.
            locale (str | Unset): Which language this client's invoices and payment page render in. An agency in Berlin
                invoicing a French client sends a French invoice.
            notes (str | Unset):
            archived (bool | Unset):
            created_at (datetime.datetime | Unset):
    """

    id: UUID
    name: str
    currency: str
    contact_name: str | Unset = UNSET
    email: str | Unset = UNSET
    phone: str | Unset = UNSET
    address: str | Unset = UNSET
    tax_number_label: str | Unset = UNSET
    tax_number: str | Unset = UNSET
    country: None | str | Unset = UNSET
    locale: str | Unset = UNSET
    notes: str | Unset = UNSET
    archived: bool | Unset = UNSET
    created_at: datetime.datetime | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        name = self.name

        currency = self.currency

        contact_name = self.contact_name

        email = self.email

        phone = self.phone

        address = self.address

        tax_number_label = self.tax_number_label

        tax_number = self.tax_number

        country: None | str | Unset
        if isinstance(self.country, Unset):
            country = UNSET
        else:
            country = self.country

        locale = self.locale

        notes = self.notes

        archived = self.archived

        created_at: str | Unset = UNSET
        if not isinstance(self.created_at, Unset):
            created_at = self.created_at.isoformat()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "name": name,
                "currency": currency,
            }
        )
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
        if country is not UNSET:
            field_dict["country"] = country
        if locale is not UNSET:
            field_dict["locale"] = locale
        if notes is not UNSET:
            field_dict["notes"] = notes
        if archived is not UNSET:
            field_dict["archived"] = archived
        if created_at is not UNSET:
            field_dict["created_at"] = created_at

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        name = d.pop("name")

        currency = d.pop("currency")

        contact_name = d.pop("contact_name", UNSET)

        email = d.pop("email", UNSET)

        phone = d.pop("phone", UNSET)

        address = d.pop("address", UNSET)

        tax_number_label = d.pop("tax_number_label", UNSET)

        tax_number = d.pop("tax_number", UNSET)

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

        _created_at = d.pop("created_at", UNSET)
        created_at: datetime.datetime | Unset
        if isinstance(_created_at, Unset):
            created_at = UNSET
        else:
            created_at = datetime.datetime.fromisoformat(_created_at)

        agency_client = cls(
            id=id,
            name=name,
            currency=currency,
            contact_name=contact_name,
            email=email,
            phone=phone,
            address=address,
            tax_number_label=tax_number_label,
            tax_number=tax_number,
            country=country,
            locale=locale,
            notes=notes,
            archived=archived,
            created_at=created_at,
        )

        agency_client.additional_properties = d
        return agency_client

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
