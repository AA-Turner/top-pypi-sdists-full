from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define

from ..types import UNSET, Unset

T = TypeVar("T", bound="ResellerLegalEntity")


@_attrs_define
class ResellerLegalEntity:
    """The reseller's own issuing company. ⛔ There is deliberately no field for "is this the platform default" or "whose
    entity is this" — both are set by the engine, and a reseller row that claimed to be the platform default would stop
    every Zinn® invoice.

        Attributes:
            name (str):
            country (str): ISO 3166-1 alpha-2. Stored uppercase.
            number_prefix (str): The prefix in every invoice number you issue (`AG-INV-2026-000123`). Globally unique across
                all companies on the platform, and frozen once you have issued an invoice.
            id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
                0190f1a2-3b4c-7d8e-9f01-234567890abc.
            company_number (str | Unset):
            address_line1 (str | Unset):
            address_line2 (str | Unset):
            city (str | Unset):
            region (str | Unset):
            postcode (str | Unset):
            vat_number (str | Unset):
            footer_text (str | Unset):
            number_prefix_locked (bool | Unset): True once an invoice has been issued under this company.
            created_at (datetime.datetime | Unset):
            updated_at (datetime.datetime | Unset):
    """

    name: str
    country: str
    number_prefix: str
    id: UUID | Unset = UNSET
    company_number: str | Unset = UNSET
    address_line1: str | Unset = UNSET
    address_line2: str | Unset = UNSET
    city: str | Unset = UNSET
    region: str | Unset = UNSET
    postcode: str | Unset = UNSET
    vat_number: str | Unset = UNSET
    footer_text: str | Unset = UNSET
    number_prefix_locked: bool | Unset = UNSET
    created_at: datetime.datetime | Unset = UNSET
    updated_at: datetime.datetime | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        name = self.name

        country = self.country

        number_prefix = self.number_prefix

        id: str | Unset = UNSET
        if not isinstance(self.id, Unset):
            id = str(self.id)

        company_number = self.company_number

        address_line1 = self.address_line1

        address_line2 = self.address_line2

        city = self.city

        region = self.region

        postcode = self.postcode

        vat_number = self.vat_number

        footer_text = self.footer_text

        number_prefix_locked = self.number_prefix_locked

        created_at: str | Unset = UNSET
        if not isinstance(self.created_at, Unset):
            created_at = self.created_at.isoformat()

        updated_at: str | Unset = UNSET
        if not isinstance(self.updated_at, Unset):
            updated_at = self.updated_at.isoformat()

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "name": name,
                "country": country,
                "number_prefix": number_prefix,
            }
        )
        if id is not UNSET:
            field_dict["id"] = id
        if company_number is not UNSET:
            field_dict["company_number"] = company_number
        if address_line1 is not UNSET:
            field_dict["address_line1"] = address_line1
        if address_line2 is not UNSET:
            field_dict["address_line2"] = address_line2
        if city is not UNSET:
            field_dict["city"] = city
        if region is not UNSET:
            field_dict["region"] = region
        if postcode is not UNSET:
            field_dict["postcode"] = postcode
        if vat_number is not UNSET:
            field_dict["vat_number"] = vat_number
        if footer_text is not UNSET:
            field_dict["footer_text"] = footer_text
        if number_prefix_locked is not UNSET:
            field_dict["number_prefix_locked"] = number_prefix_locked
        if created_at is not UNSET:
            field_dict["created_at"] = created_at
        if updated_at is not UNSET:
            field_dict["updated_at"] = updated_at

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        name = d.pop("name")

        country = d.pop("country")

        number_prefix = d.pop("number_prefix")

        _id = d.pop("id", UNSET)
        id: UUID | Unset
        if isinstance(_id, Unset):
            id = UNSET
        else:
            id = UUID(_id)

        company_number = d.pop("company_number", UNSET)

        address_line1 = d.pop("address_line1", UNSET)

        address_line2 = d.pop("address_line2", UNSET)

        city = d.pop("city", UNSET)

        region = d.pop("region", UNSET)

        postcode = d.pop("postcode", UNSET)

        vat_number = d.pop("vat_number", UNSET)

        footer_text = d.pop("footer_text", UNSET)

        number_prefix_locked = d.pop("number_prefix_locked", UNSET)

        _created_at = d.pop("created_at", UNSET)
        created_at: datetime.datetime | Unset
        if isinstance(_created_at, Unset):
            created_at = UNSET
        else:
            created_at = datetime.datetime.fromisoformat(_created_at)

        _updated_at = d.pop("updated_at", UNSET)
        updated_at: datetime.datetime | Unset
        if isinstance(_updated_at, Unset):
            updated_at = UNSET
        else:
            updated_at = datetime.datetime.fromisoformat(_updated_at)

        reseller_legal_entity = cls(
            name=name,
            country=country,
            number_prefix=number_prefix,
            id=id,
            company_number=company_number,
            address_line1=address_line1,
            address_line2=address_line2,
            city=city,
            region=region,
            postcode=postcode,
            vat_number=vat_number,
            footer_text=footer_text,
            number_prefix_locked=number_prefix_locked,
            created_at=created_at,
            updated_at=updated_at,
        )

        return reseller_legal_entity
